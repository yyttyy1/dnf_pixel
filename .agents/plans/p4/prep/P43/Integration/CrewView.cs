using UnityEngine;
using DnfPixel.Combat;
using DnfPixel.MistCrossing;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class CombatSliceView
    {
        readonly Sprite[] crewFrames = new Sprite[96];

        internal static Texture2D CrewSheet(bool crab) => Resources.Load<Texture2D>(
            "P4/MistCrossing/" + (crab ? "cable-crab" : "lantern-moth"));

        Sprite CrewFrame(CrewBattle room)
        {
            int p = room.Pose, id = p + (room.Crab ? 0 : 48);
            if (crewFrames[id]) return crewFrames[id];
            var sheet = CrewSheet(room.Crab);
            if (!sheet || sheet.width != 1024 || sheet.height != 768) return enemyFallback;
            return crewFrames[id] = Sprite.Create(sheet, new Rect(128*(p%8),128*(5-p/8),128,128),
                new Vector2(.5f,12f/128),32,0,SpriteMeshType.FullRect);
        }

        void DrawCrewBody(CrewBattle room)
        {
            EnsureEnemies(1);
            for (int i=1; i<enemyViews.Count; ++i) DrawEnemy(enemyViews[i],null,room.Battle.ElapsedMs);
            var v = enemyViews[0];
            var e = room.Foe;
            v.Warning.enabled = v.Edge.enabled = false;
            v.Shadow.enabled = v.Body.enabled = e.IsAlive;
            v.Body.sprite = CrewFrame(room);
            v.Body.transform.position = v.Shadow.transform.position = Position(e.X,e.Y);
            v.Body.sortingOrder = Mathf.RoundToInt(e.Y)*3+1;
            v.Body.flipX = e.Facing>0;
            v.Body.color = Color.Lerp(Color.white,new Color(1,.77f,.53f),Mathf.Clamp01(e.FlashMs/160));
            v.Shadow.transform.localScale = new Vector3(1.4f,1,1);
            chapterFx.Draw(room.Battle);
        }

        void ReleaseCrewArt()
        {
            foreach (var frame in crewFrames) if (frame) Object.Destroy(frame);
        }
    }

    public sealed partial class M4Game
    {
        Texture2D crewProps;
        readonly Texture2D[] crewGuideSheets = new Texture2D[2];

        void CrewGuide(CrewBattle room)
        {
            int i=room.Crab ? 0 : 1;
            if (!crewGuideSheets[i]) crewGuideSheets[i]=CombatSliceView.CrewSheet(room.Crab);
            var sheet=crewGuideSheets[i];
            if (sheet) GUI.DrawTextureWithTexCoords(new Rect(37,19,116,116),sheet,
                new Rect(.5f,.5f,.125f,1f/6));
            Label(1020,82,205,room.Crab ? "缆桥  /  短闪" : "苇滩  /  长照",small);
        }

        internal void DrawCrew(CrewBattle room)
        {
            float fit = Mathf.Min(Screen.width/1280f,Screen.height/720f);
            float scale = Screen.height/(stage.orthographicSize*64f*fit);
            int X(float x) => Mathf.RoundToInt(640+(x-BattleSimulation.Width/2)*scale);
            int Y(float y) => Mathf.RoundToInt(360+(y-BattleSimulation.Height/2)*scale);
            if (!crewProps) crewProps = Resources.Load<Texture2D>("P4/MistCrossing/crew-props");
            void Prop(float x,float y,int i)
            {
                int size = Mathf.RoundToInt(48*scale);
                if (crewProps) GUI.DrawTextureWithTexCoords(new Rect(X(x)-size/2,Y(y)-size+5,size,size),
                    crewProps,new Rect(i/3f,0,1f/3,1));
                else Label(X(x)-16,Y(y)-40,80,i==2 ? "结" : i==1 ? "亮" : "灯",small);
            }
            if (!room.Crab)
            {
                Prop(CrewBattle.West,CrewBattle.Lane,room.Lamp==CrewBattle.West?1:0);
                Prop(CrewBattle.East,CrewBattle.Lane,room.Lamp==CrewBattle.East?1:0);
            }
            if (room.Warning)
            {
                int l=X(Mathf.Max(BattleSimulation.Left,room.AimX-room.HalfWidth));
                int r=X(Mathf.Min(BattleSimulation.Right,room.AimX+room.HalfWidth));
                int t=Y(Mathf.Max(BattleSimulation.Back,room.AimY-room.HalfDepth));
                int b=Y(Mathf.Min(BattleSimulation.Front,room.AimY+room.HalfDepth));
                Color c=room.Locked ? new Color32(255,103,76,255) : Gold;
                TrialLine(l,t,r-l,b-t,new Color(c.r,c.g,c.b,.15f));
                int span=room.Locked?2048:10;
                for (int x=l;x<r;x+=span+6)
                { int w=Mathf.Min(r-x,span); TrialLine(x,t,w,3,c); TrialLine(x,b-3,w,3,c); }
                for (int y=t;y<b;y+=span+6)
                { int h=Mathf.Min(b-y,span); TrialLine(l,y,3,h,c); TrialLine(r-3,y,3,h,c); }
            }
            var e=room.Foe;
            if (room.Knot != null)
            {
                int x0=X(e.X), y0=Y(e.Y)-42, x1=X(room.AimX), y1=Y(room.AimY)-8;
                int n=Mathf.Max(1,Mathf.Max(Mathf.Abs(x1-x0),Mathf.Abs(y1-y0))/4);
                for(int i=0;i<=n;i++) TrialLine(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n,5,5,i%3==0?Gold:Ivory);
                Prop(room.Knot.X,room.Knot.Y,2);
            }
            Panel(22,18,1236,124);
            CrewGuide(room);
            Label(164,22,584,$"{room.Name}  {e.Health:0}/{e.MaxHealth:0}    生命 {room.Battle.Hp:0}   蓝量 {room.Battle.Mp:0}   第 {room.Cycle} 轮",small);
            string cue = room.Exposed ? "破绽！伤害提高一半，趁现在反击。" : room.Locked ?
                (room.Crab ? Key(BasicAttack)+"  攻击绳结，或" : "扑点已定，")+"离开实线框！" :
                room.Beat> CrewBattle.StrikeAt ? "收势中，贴近反击。" :
                (room.Crab ? "" : Key(Interact)+"  ")+room.Guide;
            Label(164,82,834,cue,small);
            ShowMobility(room.Battle);
        }
    }
}
