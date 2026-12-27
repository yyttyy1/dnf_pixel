using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    // J17 Matrix supplies the journey and build matrix. J25's keyboard replaces only hardware.
    public sealed partial class Route
    {
        const string Assets = "../Assets/";
        static BinaryReader tape;
        static BinaryWriter recording;
        static StreamWriter fights, trials;
        Campaign game;
        CampaignControls controls;
        CombatConfig config;
        string path;
        string[] operations;
        int rooms, reloads, crafts, firstEnd, rematches, phase, death, startLevel, clears;
        GameProfile P => game.P;
        string Snapshot => ProfileCodec.Encode(P);
        static string Bytes(string p) => File.Exists(p) ? Convert.ToBase64String(File.ReadAllBytes(p)) : "-";
        string Receipt => Snapshot + "|" + Bytes(path) + "|" + Bytes(path+".bak");
        FileStream Block() => new FileStream(path+".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);

        static void Main(string[] args)
        {
            CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
            string folder = Directory.GetCurrentDirectory();
            Init(folder);
            using (tape = args.Single()=="play" ? new BinaryReader(File.OpenRead("../record/keys.bin")) : null)
            using (recording = new BinaryWriter(File.Create("keys.bin")))
            using (fights = new StreamWriter("fights.csv"))
            using (trials = new StreamWriter("trials.csv"))
            using (var inputs = JsonDocument.Parse(File.ReadAllBytes("../plans.json")))
            {
                fights.WriteLine("run,node,branch,level,attackScale,maxHp,ticks,phase2,bossDied,clears,hp");
                trials.WriteLine("run,attempt,step,ticks,hp,mp,boss");
                var plan=inputs.RootElement;
                foreach (var p in plan.GetProperty("builds").EnumerateArray())
                    PlayRoutes(folder, p.GetProperty("template").GetString(), p.GetProperty("preset").GetString(),
                        p.GetProperty("operations").Deserialize<string[]>(),plan.GetProperty("keys").Deserialize<string[]>(),
                        plan.GetProperty("levels").Deserialize<int[]>(), plan.GetProperty("xp").Deserialize<int[]>());
                if(tape!=null && tape.BaseStream.Position!=tape.BaseStream.Length) throw new Exception("unused battle inputs");
            }
        }

        void Check(bool ok, string why)
        {
            if(!ok) throw new Exception($"{id} {why} t={tick} Lv={P.level} claims={P.claimedRewards.Count} {game.Objective} {game.Message}");
        }

        void Load()
        {
            string old = game==null ? null : Receipt;
            game = new Campaign(config,path,"swordsman");
            game.Signal = Signal;
            game.ShowHomecoming = first => { if (first) ++firstEnd; else ++rematches; };
            controls = new CampaignControls(game,new InputRouter(new InputSettingsStore(path+".input")));
            UnityKeyboardAdapter.Set(0,0,InputKey.None);
            Check(!game.Summoner && P.classId=="swordsman" && game.Walking && !game.Pending,"wrong seat");
            if (old==null) Check(P.inventory.Single().itemId=="worn_sword" && XP==0,"not fresh");
            else
            {
                var slot=new ProfileStorage(path).Load();
                Check(slot.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(slot.Profile)==Snapshot && Receipt==old,"reload");
                ++reloads;
            }
        }

        void SelectGate(string expected)
        {
            Check(game.Walking && game.OpenSite("gate") && game.SiteRoutes,"no gate");
            int pos = game.Options.FindIndex(o=>o.name.StartsWith(expected,StringComparison.Ordinal));
            Check(pos>=0,"no route "+expected);
            game.PickSiteRow(pos);
        }

        void Press(InputKey key=InputKey.Z,int x=0)
        {
            if(game.Trail.Active)
            {
                if(key==InputKey.None) game.Trail.Move(x,0); else game.UseTrailStop();
            }
            else if(game.SiteRoutes)
            {
                if(key==InputKey.DownArrow) game.SelectSiteRow(1); else game.PickSiteRow(game.Selected);
            }
            else game.Confirm();
        }

        void Play(CombatCommand c)
        {
            int x=c.Horizontal, y=c.Depth;
            var key=c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
                c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None;
            if(tape!=null) { x=tape.ReadSByte(); y=tape.ReadSByte(); key=(InputKey)tape.ReadInt32(); }
            recording.Write((sbyte)x); recording.Write((sbyte)y); recording.Write((int)key);
            UnityKeyboardAdapter.Set(x,y,key);
            controls.Frame(CombatFrameClock.TickMs);
        }

        void Begin()
        {
            var b=game.Battle;
            Check(b.Hp==b.MaxHp && b.Mp==b.MaxMp && b.ElapsedMs==0 && b.Summon==null,"entry");
            startLevel=P.level;
            clears=phase=death=0;
        }
        partial void TraceSignal(CombatEvent e)
        {
            if(game.Battle==null) return;
            if(e.Type==CombatEventType.RoomCleared) ++clears;
            if(e.Type!=CombatEventType.EnteredPhase && e.Type!=CombatEventType.EnemyDied) return;
            var boss=game.Battle.Enemies.SingleOrDefault(a=>a.Definition.kind=="boss");
            if(boss==null) return;
            if(e.Type==CombatEventType.EnteredPhase && boss.InstanceId==e.SourceId)
            { Check(phase==0 && boss.Phase==2,"bad phase"); phase=tick; }
            if(e.Type==CombatEventType.EnemyDied && boss.InstanceId==e.TargetId)
            { Check(death==0 && e.SourceId=="player","bad boss kill"); death=tick; }
        }
        void End()
        {
            var b=game.Battle;
            Check(clears==1 && b.Hp>0 && !b.Enemies.Any(e=>e.IsAlive),"room not won");
            if(b.EncounterId.EndsWith("-04")) Check(phase>0 && death>phase && tick>=death,"boss signals");
            var branch=b.EncounterId.StartsWith("C1-") ? way : b.EncounterBranch;
            fights.WriteLine($"{id},{b.EncounterId},{branch},{startLevel},{b.AttackScale:0.000},{(int)b.MaxHp},{tick},{phase},{death},{clears},{b.Hp}");
        }

        void Start()
        {
            var pass=game.ReadSummit();
            Check(pass.Ready && pass.Rows.Length==4 && pass.Rows.All(r=>r.done) && game.StartSoloTrial(),"summit");
            Check(game.InTrial && game.Running && game.Trial.PresetId==preset && game.Trial.Elapsed==0 &&
                game.Trial.Hp==100 && game.Trial.Mp==100 && game.Trial.BossHp==100 && game.Trial.Build.attackScale==1,"trial sync");
        }
        void ClearTrial()
        {
            var pilot=new TrialInputs(template);
            int seen=0, ticks=0, start=0;
            var t=game.Trial;
            while(game.Running && ticks<21600)
            {
                int step=t.Step;
                seen |= 1<<step;
                Play(tape==null ? pilot.Next(t) : default);
                ++ticks;
                if(t.Step!=step || game.Cleared)
                {
                    trials.WriteLine($"{id},{trialTicks.Count+1},{step+1},{ticks-start},{t.Hp},{t.Mp},{t.BossHp}");
                    start=ticks;
                }
            }
            Check(game.Cleared && seen==63 && t.BossHp==0 && !game.Pending,"trial "+game.LastSignal);
            trialTicks.Add(ticks);
        }
        void Finish()
        {
            string before=Receipt, original=Snapshot, main=Bytes(path);
            Start();
            for(int i=0;i<25;i++) Play(default);
            Check(game.Running && game.Trial.Elapsed>0,"withdrawal");
            game.Leave();
            Check(game.Walking && !game.Ended && before==Receipt,"withdrawal paid");
            Load(); Start(); ClearTrial();
            var token=game.Trial.PendingEndingId;
            Check(token!=null && !game.Ended && Receipt==before,"unconfirmed ending");
            using(Block())
            {
                game.Confirm(); game.Confirm();
                Check(game.Pending && game.EndingRetry && !game.Ended && game.Trial.PendingEndingId==token &&
                    firstEnd==0 && Receipt==before,"locked ending");
            }
            game.Confirm();
            var copy=P.Clone();
            Check(game.Walking && game.Ended && firstEnd==1 && copy.world.worldFlags.Remove(TrialGate.CompletionFlag) &&
                ProfileCodec.Encode(copy)==original && main==Bytes(path+".bak") && !game.Trial.TryRecordEnding(token,out _),"ending delta");
            string done=Receipt;
            Load();
            Check(game.Ended && game.Rumors.EndingTitle=="留门","ending title");
            Start(); ClearTrial();
            Check(game.Trial.PendingEndingId==null && done==Receipt,"duplicate ending");
            using(Block()) game.Confirm();
            Load();
            Check(firstEnd==1 && rematches==1 && game.Ended && P.level==50 && P.claimedRewards.Count==36 &&
                P.encounterCounter==rooms && Receipt==done,"rematch delta");
        }
    }
}
