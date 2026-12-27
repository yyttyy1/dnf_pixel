using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SideHunts;
using static DnfPixel.Input.InputActionId;

// P28's verifier supplies ordinary movement/counters and the synthetic chapter
// history. No direct HP, position, level, damage, state or cooldown overrides.
static partial class SideHuntCheck
{
    static void Main()
    {
        foreach (string form in new[]{SwordForms.Lift,SwordForms.Arc})
        {
            var slot = form==SwordForms.Lift ? SkillSlotF : SkillSlotH;
            var source = form==SwordForms.Lift ? HuntHit.StarLift : HuntHit.FarArc;
            string file = form+".json";
            var g = Seed("swordsman",file,false,"clock");
            Need(g.SetSkill(slot,null,form),"sword equip");
            for (int n=1;n<=4;n++)
            {
                g = new Campaign(Config,file);
                string before = ProfileCodec.Encode(g.P);
                Need(g.OpenSite(g.Rumors.Chapter(n).Site) && g.HuntOffer?.Chapter==n,"no offer");
                g.PickSiteRow(1);
                var h = g.Hunt;
                var f = h.Frame;
                Need(!g.SetSkill(slot,form,null),"loadout changed mid-room");
                int cast=0,hit=0,frame=-1;
                float damage=0,mp=0;
                while (g.Running && f.Tick<9000)
                {
                    int t=f.Tick+1;
                    var c = Input(h);
                    if (n!=2 && t<=65) c = new CombatCommand(t<=64 ? 1 : 0);
                    if (n==1 && t>65 && t<141) c = new CombatCommand(f.EnemyX-f.X>78 ? 1 : 0);
                    if (n==3 && t>65 && t<166) c = new CombatCommand(f.EnemyX-f.X>65 ? 1 : 0);
                    bool attack = n==2 ? h.Elite is Elite2 cart && cart.Phase==Elite2.Motion.Open && cart.Age==36 : t==65;
                    if (attack && cast==0)
                    {
                        cast=t;
                        c=g.Command(n==2 ? -1 : 1,0,a=>a==slot);
                        mp=f.Mp;
                    }
                    float x=f.EnemyX, scale=f.DamageScale;
                    g.Tick(c);
                    if(cast==t) Need(f.Mp==mp-Config.Skill(form).mp,"cost");
                    if ((f.HitSource & source)==0) continue;
                    Need(hit==0 && f.HitDamage==scale*(form==SwordForms.Lift ? 12 : 20),"damage");
                    hit=t-cast+1;
                    damage=f.HitDamage;
                    Need(SwordFormPose.TryBattle(h.Battle,out frame) &&
                         (form==SwordForms.Lift ? hit==12 && frame==8 : hit==23 && frame==11),"pose");
                    Need(!f.Interrupted && f.Staggered==(form==SwordForms.Lift && n!=2),"wrong cut");
                    Need(f.EnemyX==x+(form==SwordForms.Arc && n!=2 ? 48 : 0),"wrong displacement");
                }
                Need(hit>0 && h.State==HuntState.Won && g.HasSeal(n),$"{form}/{n} {cast} {hit} {h.State} {f.EnemyHp}");
                var clone=new Campaign(Config,file).P.Clone();
                Need(clone.unlockedFeatures.Remove("cosmetic.side_hunt."+n) && ProfileCodec.Encode(clone)==before,"extra reward");
                Console.WriteLine($"{form} elite={n} hit={hit} slot={frame} damage={damage} win={f.Tick} seals={n}");
            }
        }
        Rail();
    }

    // On frame 276 the bumper is at 200 and the end stop at 166. A push to
    // 152 here would cause the legacy directional motion to run *away* from it.
    static void Rail()
    {
        var ids = new[]{SwordForms.Arc};
        var cart = new Elite2();
        var h = new HuntBattle(cart,false,Config,new CombatBuild(ids),ids);
        bool hit=false;
        for(int t=1;t<=281;t++)
        {
            int y = t<=35 ? -1 : t>=155 && t<=175 ? 1 : 0; // evade at depth 29.75; arc reaches 32
            h.Step(new CombatCommand(t==254?-1:0,y,equippedSkillId:t==254?SwordForms.Arc:null));
            if (h.Frame.HitSource==HuntHit.FarArc)
            {
                hit=true;
                Need(t==276 && h.Frame.EnemyX==190 && h.Frame.HitDamage==10,"rail hit");
            }
        }
        Need(hit && cart.Aligned && cart.Phase==Elite2.Motion.Open && h.Frame.EnemyX==166,"lost bumper");
        Console.WriteLine("rail: armoured 10 damage, x=190 on 276, open at x=166 by 281");
    }
}
