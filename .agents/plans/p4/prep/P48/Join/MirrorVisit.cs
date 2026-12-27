using System;
using DnfPixel.Combat;
using DnfPixel.MirrorHall;
using DnfPixel.SideAdventures;
using UnityEngine;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.MirrorHall.MirrorHallMap;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        partial void BindMirrorStore(ref ISideKeepsakes store);
        partial void OnMirrorTick(string runId, MirrorFrame frame);
        partial void RegisterMirror() => world.Ferries.Register(FerryBoard.Mirror, trip => {
            if (!FerryBoard.CanBoard(trip,false,false) || trip.MapId!=Site) return null;
            ISideKeepsakes store=null;
            BindMirrorStore(ref store);
            if (store?.Pending==true || (trip.Mode==FerryMode.Full && store==null)) return null;
            var mode=trip.Mode==FerryMode.Full ? MirrorMode.Full : (MirrorMode)(1+trip.PracticePart);
            return new MirrorVisit(this,mode,store);
        });

        // The pair adapter is presentation-only. The host publishes frames; neither display ticks a run.
        internal sealed class MirrorPairPanel : IDisposable
        {
            readonly MirrorVisit screen;
            MirrorFrame? previous;
            readonly int[] hurtUntil=new int[2];
            readonly bool[] moving=new bool[2];
            internal MirrorPairPanel(M4Game hud) { screen=new MirrorVisit(hud); }
            internal void Draw(MirrorFrame? frame,int localSeat,WornAppearance first,WornAppearance second)
            {
                if (!frame.HasValue || (uint)localSeat>1) return;
                var f=frame.Value;
                if (!previous.HasValue || previous.Value.Attempt!=f.Attempt || f.Tick<previous.Value.Tick)
                {
                    Array.Clear(hurtUntil,0,2); Array.Clear(moving,0,2);
                }
                else if (f.Tick!=previous.Value.Tick)
                {
                    for (int i=0;i<2;i++)
                    {
                        var old=previous.Value.Pawn(i); var p=f.Pawn(i);
                        if (old.Hp>p.Hp) hurtUntil[i]=f.Tick+p.Recovery;
                        moving[i]=p.CanMove && (old.X!=p.X || old.Y!=p.Y);
                    }
                }
                previous=f;
                screen.DrawPair(f,localSeat,first,second,moving,hurtUntil);
            }
            public void Dispose() { previous=null; screen.Dispose(); }
        }

        sealed class MirrorVisit : IFerryVisit
        {
            readonly M4Game hud;
            readonly ISideKeepsakes store;
            readonly CombatFrameClock clock=new CombatFrameClock();
            readonly WornBook[] actors={new WornBook(),new WornBook()};
            readonly MirrorRun run;
            readonly Texture2D hall, pieces, artisan;
            readonly string id=Guid.NewGuid().ToString("N");
            bool started, interact, attack, walking;
            int hurtUntil;
            SideResult payment;
            public string MapId => Site;

            static Texture2D Sheet(string name,int w,int h)
            {
                var t=Resources.Load<Texture2D>("P4/mirror/"+name);
                if (!t || t.width!=w || t.height!=h) throw new InvalidOperationException(name);
                t.filterMode=FilterMode.Point;
                return t;
            }

            internal MirrorVisit(M4Game hud)
            {
                this.hud=hud;
                hall=Sheet("MirrorHall",640,360); pieces=Sheet("MirrorLayers",768,192);
                artisan=Sheet("Artisan",640,88);
            }

            internal MirrorVisit(M4Game hud, MirrorMode mode, ISideKeepsakes store) : this(hud)
            {
                this.store=store;
                run=new MirrorRun(1,mode);
            }

            public FerryExit Step(float ms)
            {
                var keys=hud.keys;
                if (payment==SideResult.Retry || store?.Pending==true)
                {
                    if (keys.IsPressed(Interact)) payment=store.Pending ? store.Retry() :
                        store.FinishSolo(SideActivity.MirrorHall,id,true,false);
                    return FerryExit.Stay;
                }
                if (keys.IsPressed(Pause)) return FerryExit.Quay;
                if (keys.IsPressed(Retry))
                {
                    run.Retry(); clock.Clear(); started=interact=attack=walking=false;
                    payment=SideResult.Rejected; hurtUntil=0;
                    return FerryExit.Stay;
                }
                if (run.Frame.Ended) return keys.IsPressed(Interact) ? FerryExit.Town : FerryExit.Stay;
                if (!started)
                {
                    if (keys.IsPressed(Interact)) { started=true; hud.OnMirrorTick(id,run.Frame); }
                    return FerryExit.Stay;
                }
                interact|=keys.IsPressed(Interact); attack|=keys.IsPressed(BasicAttack);
                int x=keys.Axis(MoveLeft,MoveRight), y=keys.Axis(MoveUp,MoveDown);
                int n=clock.AccumulateMs(ms);
                for (int i=0;i<n;i++)
                {
                    var old=run.Frame.First;
                    var f=run.Step(new MirrorInput(x,y,interact,attack || keys.IsHeld(BasicAttack)));
                    interact=attack=false;
                    walking=f.First.CanMove && (f.First.X!=old.X || f.First.Y!=old.Y);
                    if (f.First.Hp<old.Hp) hurtUntil=f.Tick+24;
                    hud.OnMirrorTick(id,f);
                    if (f.Eligible) payment=store.FinishSolo(SideActivity.MirrorHall,id,true,false);
                    if (f.Ended) break;
                }
                return FerryExit.Stay;
            }

            string Prompt(MirrorFrame f)
            {
                string z=hud.Key(Interact), x=hud.Key(BasicAttack), dir=f.Screen<0?"左":"右";
                if (payment==SideResult.Retry || store?.Pending==true) return "纪念待保存，按 "+z+" 重试写入。";
                if (f.Won) return !f.Eligible ? "本段练成 · 不结算" : payment==SideResult.Applied ? "演武完成 · 获得「双影」名牌" :
                    payment==SideResult.AlreadyApplied ? "演武完成 · 已收录「双影」" : "演武完成 · 本次未保存纪念";
                if (f.Stop!=MirrorStop.None) return f.Stop switch {
                    MirrorStop.WrongMark => "印在框外 · 到亮屏外侧脚印中留位。",
                    MirrorStop.WrongDirection => "射向外墙 · 留印前先面朝场心。",
                    MirrorStop.OutOfTime => "破屏时间已过 · 靠近照壁，面向摹影匠反击。",
                    _ => "射线停在"+(f.Stop==MirrorStop.LeftCorner?"左":"右")+"角 · 到角上再拨镜。" };
                if (f.Ended) return "被射线击中 · 离开直线与斜线再迎战。";
                if (f.Phase==MirrorPhase.Mark) return "留位 · 走到"+dir+"框，朝场心。白框锁住再离开。";
                if (f.Phase==MirrorPhase.Break) return "破屏 · 靠近上方摹影匠，面朝他按住 "+x+" 反击。";
                if (!f.Aimed) return "未对准 · 避开射线，下轮重新留印。";
                if (f.Mode==MirrorMode.Mark || f.Operator>=0) return "离开光路 · 向下走出预警线。";
                return "折返 · 到"+(dir=="左"?"右":"左")+"角按 "+z+" 拨镜，再向下避开射线。";
            }

            static void Box(int x,int y,int w,int h,Color c)
            {
                GUI.color=c; GUI.DrawTexture(new Rect(x*2,y*2,w*2,h*2),Texture2D.whiteTexture); GUI.color=Color.white;
            }
            void Tile(int column,int side,int x,int y,float opacity=1)
            {
                GUI.color=new Color(1,1,1,opacity);
                GUI.DrawTextureWithTexCoords(new Rect(2*x-96,2*y-160,192,192),pieces,
                    new Rect(column/8f,side<0?.5f:0,.125f,.5f));
                GUI.color=Color.white;
            }

            static void Warning(MirrorFrame f)
            {
                if (!f.Locked || f.RoundTick<=LockTick || f.RoundTick>RayTick+16) return;
                bool fired=f.RoundTick>=RayTick;
                Color color=fired?Color.white:new Color32(255,128,85,220);
                int end=f.Aimed?f.DialX:(f.Direction>0?608:32);
                int left=Math.Min(f.MarkX,end), length=Math.Abs(f.MarkX-end);
                Box(left,f.MarkY-10,length,21,new Color32(252,60,55,60));
                Box(left,f.MarkY-1,length,3,color);
                for (int j=16;j<length;j+=32)
                {
                    int tip=f.MarkX+f.Direction*j;
                    for (int k=1;k<=4;k++)
                    {
                        Box(tip-k*f.Direction,f.MarkY-k,2,2,color);
                        Box(tip-k*f.Direction,f.MarkY+k,2,2,color);
                    }
                }
                if (f.Operator<0 || !f.Aimed) return;
                for (int u=0;u<=176;u+=4)
                {
                    int y=f.MarkY-u*(f.MarkY-BossY)/176, x=end-u*f.Direction;
                    Box(x-2,y-10,4,21,new Color32(252,60,55,60)); Box(x-2,y-1,4,3,color);
                }
            }

            void Player(MirrorFrame f,int seat,WornAppearance worn,bool moving,bool hurt,bool paired)
            {
                var p=f.Pawn(seat);
                if (p.Hp<=0) return;
                bool summoner=worn.Hand.Class=="summoner";
                string clip="idle"; int slot=0;
                if (p.Recovery>0 && !hurt)
                {
                    clip=summoner?"action":"X";
                    slot=summoner ? Signal.BasicCast.Slot(36-p.Recovery,p.Facing) : Math.Min(34,36-p.Recovery);
                }
                else if (moving)
                {
                    clip=summoner?"motion":"town";
                    slot=summoner ? (f.Tick/6%8)+(p.Facing<0?8:0) : f.Tick/3%24;
                }
                Box(p.X-11,p.Y-2,22,4,Ink);
                if (hurt) GUI.color=new Color32(255,130,130,255);
                bool drawn=actors[seat].Paint(new Rect((p.X-56)*2,(p.Y-79)*2,224,168),worn,clip,slot,p.Facing);
                GUI.color=Color.white;
                if (!drawn && !paired) hud.canvas.DrawWalker(hud.world,p.X*2,p.Y*2);
                Color color=seat==0?Jade:Gold;
                if (!drawn && paired) Box(p.X-5,p.Y-16,10,16,color);
                Box(p.X+6*p.Facing-2,p.Y-1,5,2,color);
                if (paired)
                {
                    int x=p.X+(seat==0?-16:2);
                    Box(x,p.Y-60,14,13,Ink);
                    hud.Label(2*x+1,2*p.Y-121,36,(seat+1).ToString(),seat==0?hud.small:hud.body,26);
                }
            }

            void Room(MirrorFrame f)
            {
                GUI.DrawTexture(new Rect(0,0,1280,720),hall);
                int pose=f.Won?7:f.Phase==MirrorPhase.Break?6:
                    f.RoundTick>=RayTick-30?5:f.Locked?(f.Screen<0?3:4):f.RoundTick>=36?2:f.Tick/24%2;
                GUI.DrawTextureWithTexCoords(new Rect((BossX-40)*2,(BossY-82)*2,160,176),artisan,
                    new Rect(pose/8f,0,.125f,1));
                int screen=f.Phase==MirrorPhase.Break || f.Won?6:f.Operator>=0?5:4;
                Tile(4,-f.Screen,f.Screen<0?RightScreen:LeftScreen,Lane,.4f);
                Tile(screen,f.Screen,f.Screen<0?LeftScreen:RightScreen,Lane);
                if (f.Phase!=MirrorPhase.Break && !f.Won)
                {
                    Tile(0,f.Screen,f.MarkTargetX,Lane,.55f);
                    if (f.Mode!=MirrorMode.Mark) Tile(f.Operator<0?2:3,-f.Screen,f.DialX,Lane);
                    Tile(f.Locked?1:0,f.Screen,f.MarkX,f.MarkY);
                    if (f.Locked) Tile(7,f.Screen,f.MarkX,f.MarkY);
                }
                Warning(f);
            }

            internal void DrawPair(MirrorFrame f,int localSeat,WornAppearance first,WornAppearance second,
                bool[] moving,int[] hurt)
            {
                Room(f);
                void Paint(int i) => Player(f,i,i==0?first:second,moving[i],hurt[i]>f.Tick,true);
                int behind=f.First.Y<=f.Second.Y?0:1;
                Paint(behind); Paint(1-behind);
                string role=localSeat==f.Owner?"留印":"拨镜";
                string dir=f.Screen<0?"右":"左";
                string prompt=f.Ended ? (f.Won?"演武完成":"演武失利") :
                    f.LeavingMask!=0 ? "同伴离队 · 下次留位起单人接手。" :
                    f.Seats==1 || f.Phase==MirrorPhase.Break || f.Stop!=MirrorStop.None ? Prompt(f) :
                    f.Phase==MirrorPhase.Mark ? (f.Owner==localSeat?Prompt(f):"到"+dir+"角准备拨镜，等同伴锁印。") :
                    !f.Aimed || f.Operator>=0 ? Prompt(f) : f.Owner==localSeat ? "留印已定 · 向下避开光路，让同伴拨镜。" : Prompt(f);
                hud.Panel(18,14,1244,90);
                hud.Label(40,19,1180,$"双影馆 · 第 {f.Round} 轮    1 席 {f.First.Hp}/3    2 席 {f.Second.Hp}/3    摹影匠 {f.BossHp}/{f.BossMaxHp}");
                hud.Label(40,54,1190,$"{localSeat+1} 席 · "+(f.Seats==1?"独自演武":role)+"    "+prompt,hud.small);
                int left=f.BreakTicks>0?f.BreakTicks:Math.Max(0,(f.Locked?RayTick:LockTick)-f.RoundTick);
                hud.Panel(18,640,1244,62);
                hud.Label(40,649,1185,(f.Ended?"本局结束":(f.BreakTicks>0?"破屏":f.Locked?"射线":"锁印")+$" {left} 拍")+
                    "      "+hud.Key(Interact)+" 拨镜      "+hud.Key(BasicAttack)+" 普攻",hud.small);
            }

            public void Draw()
            {
                var f=run.Frame;
                Room(f); Player(f,0,hud.canvas.Appearance(),walking,f.Tick<hurtUntil,false);
                hud.Panel(18,14,1244,90);
                hud.Label(40,19,1180,$"双影馆  /  第 {f.Round} 轮    体力 {f.First.Hp}/3    摹影匠 {f.BossHp}/{f.BossMaxHp}    "+
                    (f.Ended?"结束":f.BreakTicks>0?$"破屏 {f.BreakTicks} 拍":f.Locked?$"射线 {Math.Max(0,RayTick-f.RoundTick)} 拍":$"锁印 {LockTick-f.RoundTick} 拍"));
                hud.Label(40,54,1190,Prompt(f),hud.small);
                hud.Panel(18,640,1244,62);
                string begin=f.Ended ? hud.Key(Interact)+" 回镇" : !started ? hud.Key(Interact)+" 开始" :
                    hud.Key(MoveLeft)+hud.Key(MoveUp)+hud.Key(MoveDown)+hud.Key(MoveRight)+" 移动    "+hud.Key(Interact)+" 拨镜    "+hud.Key(BasicAttack)+" 普攻";
                if (payment!=SideResult.Retry && store?.Pending!=true)
                    hud.Label(40,649,1185,begin+"       "+hud.Key(Retry)+" 重练       "+hud.Key(Pause)+" 返埠",hud.small);
            }

            public void Dispose() { clock.Clear(); }
        }
    }
}
