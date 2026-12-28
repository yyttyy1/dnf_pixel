using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;
using Order = DnfPixel.Adventure.FamiliarTrial.Order;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly InputActionId[] SummonActions = { Chase, Break, Guard, BasicAttack, Interact, Retry, Updraft, Traverse, Jump };
        readonly FamiliarTrial summonTrial = new FamiliarTrial();
        SummonHud summonHud;

        void TickSummon(float dt)
        {
            var t = summonTrial;
            if (t.Sound == null) t.Sound = id => game.Sound(id);
            int axis = keys.Axis(MoveLeft, MoveRight);
            for (int i = 0; i < SummonActions.Length; i++)
                if (UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(SummonActions[i]))) t.Issue((Order)i,axis);
            t.Advance(dt, axis);
        }

        void DrawSummon(Rect area)
        {
            if (summonHud == null) summonHud = new SummonHud(font);
            summonHud.Draw(summonTrial, keys);
        }

        sealed class SummonHud
        {
            readonly Texture2D dojo = Resources.Load<Texture2D>("P4/summon/dojo");
            readonly Texture2D keeper = Resources.Load<Texture2D>("P4/summon/keeper");
            readonly Texture2D mobility = Resources.Load<Texture2D>("P4/mobility/mage");
            readonly Texture2D effects = Resources.Load<Texture2D>("P4/mobility/wind");
            readonly Texture2D[] mage = {
                Resources.Load<Texture2D>("P4/mageart/hero"), Resources.Load<Texture2D>("P4/mageart/walk"),
                Resources.Load<Texture2D>("P4/mageart/cast"), Resources.Load<Texture2D>("P4/mageart/hurt")
            };
            readonly Texture2D[] allies = {
                Resources.Load<Texture2D>("P4/familiar/ember"), Resources.Load<Texture2D>("P4/familiar/mist"),
                Resources.Load<Texture2D>("P4/familiar/stone")
            };
            readonly GUIStyle label;
            static readonly Color Dark = new Color32(23, 23, 43, 255), Soft = new Color32(52, 51, 79, 255),
                Red = new Color32(252, 122, 111, 255), Sky = new Color32(137, 210, 255, 255),
                Shade = new Color32(32, 22, 48, 120), Dim = new Color32(183, 178, 206, 255);
            static readonly Color[] Tones = { new Color32(255, 158, 94, 255), Sky, Jade, Gold, Sky, Dim, Jade, new Color32(231,177,255,255), Ivory };
            static readonly int[] CardOrder = { 0, 1, 2, 3, 4, 6, 8, 7, 5 };
            static readonly string[] Roles = { "强攻", "远射", "减伤" };
            static readonly int[] MageCols = { 4, 6, 6, 3 };

            internal SummonHud(Font font)
            {
                label = new GUIStyle(GUI.skin.label) { font = font, wordWrap = false, alignment = TextAnchor.MiddleCenter,
                    padding = new RectOffset(), clipping = TextClipping.Clip };
            }
            void Text(int x, int y, int w, int h, string value, int size, Color tint)
            {
                label.normal.textColor = tint;
                label.fontSize = size;
                GUI.Label(new Rect(x,y,w,h), value, label);
            }
            static void Fill(int x, int y, int w, int h, Color tint)
            {
                if (w <= 0) return;
                GUI.color = tint;
                GUI.DrawTexture(new Rect(x,y,w,h), Texture2D.whiteTexture);
                GUI.color = Color.white;
            }
            static void Sheet(Texture2D tex, Rect bounds, int col, int cols, int row = 0, int rows = 1)
            {
                if (!tex) return;
                GUI.DrawTextureWithTexCoords(bounds, tex, new Rect((float)col / cols, (float)(rows-1-row) / rows,
                    1f / cols, 1f / rows));
            }
            static void Spark(int x, int y, int size, Color tone)
            {
                Fill(x-size,y-2,size*2,4,tone); Fill(x-2,y-size,4,size*2,tone); Fill(x-3,y-3,6,6,Color.white);
            }
            void Bar(int x, int width, string name, int n, int max, Color tint)
            {
                Text(x,5,width,30,name+"  "+n,19,tint);
                Fill(x,39,width,7,Soft); Fill(x,39,width*n/max,7,tint);
            }

            internal void Draw(FamiliarTrial t, InputRouter keys)
            {
                Color saved = GUI.color;
                Fill(0,0,900,450,Dark);
                Bar(12,131,"生命",t.Hp,100,Jade);
                Bar(155,131,"魔力",t.Mana,100,Sky);
                Bar(298,131,"共鸣",t.Bond,100,Gold);
                Text(435,5,101,42,((FamiliarTrial.Limit-t.Tick+119)/120)+" 秒",24,Ivory);
                Bar(542,346,t.Angry ? "守钟铸像 · 狂怒" : "守钟铸像",t.Boss,FamiliarTrial.KeeperLife,Red);
                DrawArena(t);
                if (t.Finished) Result(t);
                string tip = t.State == FamiliarTrial.Stage.Ready ?
                    "先召唤伙伴。"+keys.KeyLabel(MoveLeft)+" / "+keys.KeyLabel(MoveRight)+" 移动，方向 + "+keys.KeyLabel(Traverse)+" 瞬移，"+keys.KeyLabel(Updraft)+" 借风后按 "+keys.KeyLabel(Jump)+" 高跳越震波。" :
                    t.Finished ? "可随时重试，试炼不消耗角色道具。" : t.Tip;
                Text(4,320,892,40,tip,19,t.Warning > 0 ? Gold : Ivory);
                for (int slot=0; slot<CardOrder.Length; slot++)
                {
                    int i = CardOrder[slot];
                    DrawCard(t,i,SummonActions[i] == Interact ? null : keys.KeyLabel(SummonActions[i]),slot,keys.Axis(MoveLeft, MoveRight));
                }
                GUI.color = saved;
            }

            void DrawCard(FamiliarTrial t, int i, string key, int slot, int axis)
            {
                int x = 2 + slot*100;
                int meter = 0;
                bool active = !t.Finished;
                string name, status;
                if (i < 3)
                {
                    var p = t.Team[i];
                    name = p.Name;
                    active &= p.Life <= 360 && t.Mana >= p.Cost;
                    meter = 96*p.Life/FamiliarTrial.Pact;
                    status = (p.Life > 360) ? Roles[i]+" "+((p.Life+119)/120)+"s" :
                        (p.Active ? "续约" : Roles[i])+" "+p.Cost+"蓝";
                }
                else if (i == 3)
                {
                    name = "合击"; active &= t.Bond == 100 && t.Active > 0;
                    meter = 96*t.Bond/100;
                    status = active ? "伤害 "+(t.Active*45) : "共鸣 "+t.Bond+"%";
                }
                else if (i == 4)
                {
                    name = "护阵"; active &= t.WardCD == 0 && t.State == FamiliarTrial.Stage.Fighting;
                    meter = 96*(FamiliarTrial.WardRest-t.WardCD)/FamiliarTrial.WardRest;
                    status = t.Shield ? "守护中" : t.WardCD > 0 ? "冷却 "+(t.WardCD/120f).ToString("0.0") : "无敌 0.9 秒";
                }
                else if (i == 6)
                {
                    name = "借风印"; active &= t.State == FamiliarTrial.Stage.Fighting && t.WindCD == 0 && t.Hurt == 0;
                    meter = t.WindTicks > 0 ? 96*t.WindTicks/FamiliarTrial.WindLife : 96-96*t.WindCD/FamiliarTrial.WindRest;
                    status = t.WindTicks > 0 ? $"高跳 {t.WindTicks/120f:0.0}s" : t.WindCD > 0 ? $"冷却 {t.WindCD/120f:0.0}" : "高跳 8 秒";
                }
                else if (i == 7)
                {
                    name = "星隙移"; active &= t.State == FamiliarTrial.Stage.Fighting && t.BlinkCD == 0 && t.Hurt == 0;
                    meter = 96-96*t.BlinkCD/FamiliarTrial.BlinkRest;
                    status = t.BlinkCD > 0 ? $"冷却 {t.BlinkCD/120f:0.0}" : "左右瞬移";
                }
                else if (i == 8)
                {
                    name = "跳跃"; active &= t.State == FamiliarTrial.Stage.Fighting && t.Air == 0 && t.Blink == 0 && t.Hurt == 0;
                    meter = t.Lift * 96/86;
                    status = t.OverWave ? "已越金线" : t.WindTicks > 0 ? "借风高跳" : "普通跳跃";
                }
                else
                {
                    name = "重开"; status = "重置试炼"; active = true;
                }
                var rect = new Rect(x,363,96,82);
                bool over = active && rect.Contains(Event.current.mousePosition);
                Fill(x,363,96,82,over ? (Color)new Color32(88,79,110,255) : active ? Soft : (Color)new Color32(34,34,56,255));
                Fill(x,363,96,3,Tones[i]); Fill(x,440,meter,5,Tones[i]);
                if (key != null) Text(x,366,96,20,key,14,Tones[i]);
                Text(x,key == null ? 375 : 385,96,27,name,18,active ? Tones[i] : Ivory);
                Text(x,412,96,24,status,15,active ? Ivory : Dim);
                bool enabled = GUI.enabled;
                GUI.enabled = enabled && active;
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) t.Issue((Order)i,axis);
                GUI.enabled = enabled;
            }

            void DrawArena(FamiliarTrial t)
            {
                if (dojo) GUI.DrawTexture(new Rect(0,56,900,264),dojo,ScaleMode.StretchToFill);
                Fill(0,56,900,264,new Color32(39,24,64,40));
                if (t.Warning > 0 || t.Impact > 66)
                {
                    bool wide = t.Warning > 0 ? t.Wave : t.WaveImpact;
                    int x = wide ? 0 : Mathf.Max(0,t.LockX-FamiliarTrial.Radius);
                    int width = wide ? 900 : t.LockX+FamiliarTrial.Radius-x+1;
                    Fill(x,234,width,80,new Color32(244,49,48,112));
                    Fill(x,234,width,4,Red); Fill(x,310,width,4,Red);
                    if (t.Warning > 0)
                    {
                        Fill(x,305,width*(FamiliarTrial.Tell-t.Warning)/FamiliarTrial.Tell,5,Gold);
                        if (wide) for (int j=0; j<520; j+=18) Fill(j,242,12,3,t.OverWave ? Jade : Gold);
                        Fill(489,60,399,36,Dark);
                        Text(489,60,399,36,(wide ? t.OverWave ? "震波 · 已越金线" : "震波 · 高跳或护阵" : "落锤 · 瞬移离开红区")+"   "+(t.Warning/120f).ToString("0.0")+" 秒",19,wide && t.OverWave ? Jade : Red);
                    }
                    else for (int j=x+8; j<x+width; j+=24) Fill(j,261,5,42,Gold);
                }
                int row = t.Angry ? 3 : 0;
                int col = t.Tick/16%6;
                if (t.Warning > 0) { row++; col=7*(FamiliarTrial.Tell-t.Warning)/FamiliarTrial.Tell; }
                else if (t.Impact > 0) { row+=2; col=8*(90-t.Impact)/90; }
                Fill(675,260,157,12,Shade);
                Sheet(keeper,new Rect(624,56,256,224),col,8,row,6);
                DrawPet(t,1,419,204);
                DrawPet(t,2,t.Position+88,268);
                DrawPet(t,0,608,282);
                int px = t.Position;
                Fill(px-34,287,68,10,Shade);
                int state = t.Hurt > 0 ? 3 : t.Cast > 0 ? 2 : t.Movement != 0 ? 1 : 0;
                int frame = state==3 ? (30-t.Hurt)/10 : state==2 ? (60-t.Cast)/10 : state==1 ? t.Tick/12%6 : t.Tick/24%4;
                int py = 172 - t.Lift;
                if (t.WindTicks > 0 || t.High) Sheet(effects,new Rect(px-80,159,160,160),t.Tick/6%8,8,0,5);
                if (t.Blink > 0)
                {
                    int step = (FamiliarTrial.BlinkSpan-t.Blink)*8/FamiliarTrial.BlinkSpan;
                    Sheet(effects,new Rect(t.From-80,py-12,160,160),step,8,1,5);
                    Sheet(effects,new Rect(t.To-80,py-12,160,160),step,8,2,5);
                    if (t.Phased) Fill(Mathf.Min(t.From,t.To),py+65,Mathf.Abs(t.From-t.To),2,Sky);
                    Sheet(mobility,new Rect(px-64,py,128,128),step,8,1,2);
                }
                else if (t.Air > 0 && t.Hurt == 0)
                    Sheet(mobility,new Rect(px-64,py,128,128),(t.JumpTime-t.Air)*8/t.JumpTime,8,0,2);
                else Sheet(mage[state], new Rect(px-64,py,128,128), frame, MageCols[state]);
                if (t.Shield)
                {
                    for (int j=0; j<16; j++)
                    {
                        float angle = j*Mathf.PI/8+t.Tick*.02f;
                        Spark(px+(int)(61*Mathf.Cos(angle)),242-t.Lift+(int)(60*Mathf.Sin(angle)),5,Sky);
                    }
                }
                if (t.Hurt>0) Text(px-44,143+t.Hurt,88,32,"−"+t.LastDamage,24,Red);
                if (t.Burst>0)
                {
                    for (int j=0; j<6; j++)
                        Spark(732+(int)(74*Mathf.Cos(j*1.047f)),194+(int)(58*Mathf.Sin(j*1.047f)),t.Burst/3+3,Gold);
                }
            }
            void DrawPet(FamiliarTrial t,int i,int x,int y)
            {
                var pet = t.Team[i];
                if (!pet.Active) return;
                int age = FamiliarTrial.Pact-pet.Life;
                bool windup = pet.UntilHit<=30;
                bool attack = windup || pet.LastHit>0;
                int frame = windup ? (30-pet.UntilHit)*4/30 : attack ? 4+(30-pet.LastHit)*4/30 : age/15%8;
                if (i==0 && attack) x+=windup ? (30-pet.UntilHit) : pet.LastHit;
                Fill(x-26,y-4,52,8,Shade);
                Sheet(allies[i],new Rect(x-48,y-84,96,96),frame,8,attack?1:0,2);
                if (age<28) Spark(x,y-38,28-age,Tones[i]);
                if (windup && i!=0)
                {
                    int at = 30-pet.UntilHit;
                    Spark(x+(686-x)*at/30,y-35+(238-y)*at/30,10,Tones[i]);
                }
                if (pet.LastHit>0)
                {
                    Spark(690,226-i*28,pet.LastHit/2+2,Tones[i]);
                    Text(684+i*38,80+pet.LastHit,66,29,"−"+pet.Damage,20,Tones[i]);
                }
            }

            void Result(FamiliarTrial t)
            {
                Fill(0,56,900,264,Shade);
                Fill(193,100,514,166,Dark); Fill(193,100,514,4,Gold);
                bool won = t.State == FamiliarTrial.Stage.Won;
                Text(193,118,514,43,won ? "契约达成 · 守钟铸像已破" : t.Hp == 0 ? "契约中断 · 生命耗尽" : "契约中断 · 时限已到",27,won ? Gold : Red);
                Text(193,165,514,38,(t.Tick/120f).ToString("0.0")+" 秒    合击 "+t.Rallies+"    闪避 "+t.Dodges+"    护阵 "+t.Blocks,20,Ivory);
                Text(193,207,514,35,"火狐 "+t.Team[0].Dealt+"    铃鸮 "+t.Team[1].Dealt+"    矿甲犰 "+t.Team[2].Dealt,18,Jade);
            }
        }
    }
}
