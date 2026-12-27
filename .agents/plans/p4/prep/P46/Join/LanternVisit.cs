using System;
using DnfPixel.LanternWalk;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        partial void RegisterLantern() => world.Ferries.Register(FerryBoard.Lantern, trip =>
            trip.MapId == LanternRoute.Map && FerryBoard.CanBoard(trip,false,false) ? new LanternVisit(this,trip) : null);

        // Implemented by the town package and the optional sound package, respectively.
        partial void FinishLantern(LanternEnding ending, string runId, bool practice, ref bool saved, ref string message);
        partial void LanternSound(LanternRoute route, LanternDuel duel, LanternBeat beat);

        sealed partial class LanternVisit : IFerryVisit
        {
            readonly M4Game ui;
            readonly LanternRun run;
            readonly Texture2D street, signs, masks;
            readonly bool practice;
            string message;
            LanternRoute R => run.Route;
            LanternDuel D => run.Duel;
            public string MapId => LanternRoute.Map;

            public LanternVisit(M4Game ui, FerryTrip trip)
            {
                this.ui = ui;
                practice = trip.Mode == FerryMode.Practice;
                run = new LanternRun(trip.KiteFirst ? LanternOrder.KiteFirst : LanternOrder.CopperFirst,
                    ui.game.P.classId == CharacterClassCatalog.Summoner, ui.config);
                run.Commit = Commit;
                run.Cue = (r,d,b) => ui.LanternSound(r,d,b);
                try
                {
                    street = TownCanvas.LoadLantern("street",360);
                    signs = TownCanvas.LoadLantern("signs",240);
                    masks = TownCanvas.LoadLantern("masks",640);
                }
                catch { Dispose(); throw; }
            }

            LanternSave Commit(LanternEnding ending)
            {
                bool saved = false;
                message = null;
                ui.FinishLantern(ending,run.RunId,practice,ref saved,ref message);
                if (saved) return LanternSave.Saved;
                if (message != null) return LanternSave.Retry;
                // Staging builds without a provider have no pending receipt.
                message = "巡灯记录暂不可用，已保留本场。";
                return LanternSave.Unavailable;
            }

            public FerryExit Step(float ms)
            {
                var k = ui.keys;
                run.Frame(ms,k.Axis(MoveLeft,MoveRight),k.Axis(MoveUp,MoveDown),k.IsPressed,k.IsHeld(Interact));
                return R.Stage == LanternStage.Returned ? FerryExit.Town : R.Left ? FerryExit.Quay : FerryExit.Stay;
            }

            public void Dispose()
            {
                if (street) UnityEngine.Object.Destroy(street);
                if (signs) UnityEngine.Object.Destroy(signs);
                if (masks) UnityEngine.Object.Destroy(masks);
                swordArt.Dispose();
            }

            static Rect At(float x,float y,float w,float h) => new Rect(x*2,y*2,w*2,h*2);
            static void Box(Rect rect,Color color)
            {
                var old = GUI.color;
                GUI.color = color;
                GUI.DrawTexture(rect,Texture2D.whiteTexture);
                GUI.color = old;
            }
            static void Cell(Texture2D tex,int n,Rect rect,int size=80,bool flip=false)
            {
                float u = (float)size/tex.width, v = (float)size/tex.height;
                int cols = tex.width/size;
                GUI.DrawTextureWithTexCoords(rect,tex,new Rect((n%cols+(flip ? 1 : 0))*u,
                    1-(n/cols+1)*v,flip ? -u : u,v),true);
            }
            void Sign(int n,int x,int y) => Cell(signs,n,At(x-40,y-76,80,80));
            void Arrow(int x,int y,int dx,int dy)
            {
                int dir = (8 + (int)Math.Round(Math.Atan2(dy,dx)*4/Math.PI))%8;
                Cell(signs,16+dir,At(x-40,y-45,80,80));
            }
            void Warning()
            {
                int x = D.WarningX-D.WarningHalfWidth, y = D.WarningY-D.WarningHalfDepth;
                int w = D.WarningHalfWidth*2, h = D.WarningHalfDepth*2;
                Box(At(x,y,w,h),new Color32(211,40,50,98));
                Color rim = new Color32(255,164,91,255);
                Box(At(x,y,w,2),rim); Box(At(x,y+h-2,w,2),rim);
                Box(At(x,y,2,h),rim); Box(At(x+w-2,y,2,h),rim);
                for (int i=8;i<w-3;i+=12) Box(At(x+i,y+4,5,2),rim);
            }
            void Enemy(int x,int y)
            {
                Cell(masks,D.SpriteIndex,At(x-LanternDuel.AnchorX,y-LanternDuel.AnchorY,80,80),80,D.EnemyFacing<0);
            }

            public void Draw()
            {
                if (Event.current.type != EventType.Repaint) return;
                GUI.DrawTexture(At(0,0,640,360),street);
                Sign((int)R.Copper,LanternRoute.CopperX,LanternRoute.StandY);
                Sign(4+(int)R.Kite,LanternRoute.KiteX,LanternRoute.StandY);
                if (R.Stage == LanternStage.Leading)
                {
                    int cx = R.CartX;
                    Sign(13,R.TargetX,LanternRoute.StandY-10);
                    if (!R.AtCart && !R.Docked) Arrow(run.X,run.Y-78,cx-run.X,LanternRoute.RailY-run.Y);
                    else if (!R.Docked) Arrow(cx,132,R.TargetX-cx,0);
                }
                if (R.InCombat)
                {
                    if (D.Warning) Warning();
                    if (D.SafeSide) Sign(15,D.SafeX,D.SafeY+10);
                    if (R.Aid==LanternAid.SideLight)
                        Cell(signs,12,At(D.EnemyX-76,D.EnemyY-80,152,100));
                    if (D.HasDecoy) Enemy(D.DecoyX,D.DecoyY);
                    if (D.EnemyY <= run.Y) Enemy(D.EnemyX,D.EnemyY);
                }
                Owner();
                if (R.Stage == LanternStage.Leading)
                {
                    // The guide pin rides on the rail. Draw the carriage on its near side
                    // so the owner's feet, the stand and the wheels do not share a silhouette.
                    int pin = LanternRoute.RailY;
                    Box(At(R.CartX-2,pin,4,23),Ink);
                    Box(At(R.CartX-1,pin+1,2,19),Gold);
                    Sign(8+(R.CartX/3)%4,R.CartX,pin+59);
                }
                if (R.InCombat && D.EnemyY>run.Y) Enemy(D.EnemyX,D.EnemyY);
                if (R.InCombat && R.Aid==LanternAid.WindVane)
                {
                    // Anchor at the true silhouette. Even if two angles round to the same
                    // octant, the vane cannot point at the mirrored lane by coincidence.
                    Arrow(D.EnemyX,D.EnemyY-76,D.EnemyX-run.X,D.EnemyY-run.Y);
                }
                if (R.Stage==LanternStage.Raising) Sign(14,run.X+run.Facing*17,run.Y-31);
                Hud();
            }

            static string State(LanternState s) => s switch {
                LanternState.Burning => "燃烧", LanternState.Stolen => "被盗",
                LanternState.Recovered => "追回", _ => "未点"
            };

            void Hud()
            {
                ui.Panel(22,15,429,54);
                ui.Label(36,21,406,$"铜叶 · {State(R.Copper)}　　 纸鸢 · {State(R.Kite)}");
                if (R.InCombat)
                {
                    ui.Panel(502,15,756,54);
                    ui.Label(522,21,720,$"{(R.FirstCopper ? "侧光照影" : "风标引路")}　　体力 {D.Hp}/{D.MaxHp}　魔力 {D.Mp}/{D.MaxMp}　　 {D.Name} {D.EnemyHp}/{D.MaxEnemyHp}");
                }
                ui.Panel(22,614,1236,92);
                ui.Label(43,619,1168,run.Hint(ui.Key));
                string detail = R.InCombat ? ui.Key(BasicAttack)+" 普攻　"+(run.Summoner ?
                    $"{ui.Key(Chase)} 火狐　{ui.Key(Break)} 雾鸮　{ui.Key(Guard)} 石兽　{ui.Key(Interact)} 护盾" :
                    $"{ui.Key(Chase)} 追斩　{ui.Key(Break)} 破势　{ui.Key(Guard)} 回风守") :
                    message ?? (R.FirstCopper ? "铜叶先亮 · 侧光照亮真身" : "纸鸢先亮 · 顺着风标找真身");
                ui.Label(43,658,1012,detail,ui.small);
                ui.Label(1063,658,188,run.Pending ? "待保存 · 暂留" : ui.Key(Pause)+" 返回候钟埠",ui.small);
            }
        }
    }

    internal sealed partial class TownCanvas
    {
        internal static Texture2D LoadLantern(string name,int height) => Load("Lantern/"+name,640,height);
    }
}
