// Headless capture for the production page methods, independent of Unity's font renderer.
using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedBook
    {
        readonly Campaign game;
        readonly InputRouter keys;
        int tab, page;
        const int title=31, body=23, small=20, guideTip=17, Gold=1;
        readonly List<string> text = new List<string>();
        readonly List<object> draw = new List<object>();
        readonly List<(int left,int top,int right,int bottom)> boxes = new List<(int,int,int,int)>();
        int left, top, right, bottom;
        string click;
        internal RecordedBook(Campaign owner, InputRouter input) { game=owner; keys=input; }
        string Key(InputActionId a) => keys.KeyLabel(a);
        void Panel(int x,int y,int w,int h) { left=x; top=y; right=x+w; bottom=y+h; }

        void Box(int x,int y,int w,int h,string label,int size=0,bool button=false,bool selected=false)
        {
            if (x<left || x+w>right || y<top || y+h>bottom || w<=0 || h<=0 ||
                boxes.Exists(r=>x<r.right && x+w>r.left && y<r.bottom && y+h>r.top))
                throw new Exception($"HUD rectangle outside panel or overlapping: {label} {x},{y} {w}x{h}");
            boxes.Add((x,y,x+w,y+h));
            text.Add(label);
            draw.Add(new{x,y,w,h,label,size,button,selected});
        }

        void Label(int x,int y,int w,string label,int style=body,int h=42) => Box(x,y,w,h,label,style);
        void TrialLine(int x,int y,int w,int h,int color) => Box(x,y,w,h,"");
        bool Button(int x,int y,int w,string label,bool selected=false) => GuideButton(x,y,w,label,selected,50);
        bool GuideButton(int x,int y,int w,string label,bool selected,int h)
        {
            Box(x,y,w,h,label,h==50?22:18,true,selected);
            if (click==null || !label.EndsWith(click,StringComparison.Ordinal)) return false;
            click=null;
            return true;
        }

        internal string Draw(string button=null,bool guide=false)
        {
            click=button; boxes.Clear(); text.Clear(); draw.Clear();
            if (guide)
            {
                Panel(6,52,436,394);
                GuideSkills(new JourneyTips(game.P.classId,keys.Profile));
            }
            else Skills();
            if (click!=null) throw new Exception("Missing HUD click: "+click);
            return string.Join("\n",text);
        }

        internal void Capture()
        {
            Draw();
            File.AppendAllText("panels.jsonl",JsonSerializer.Serialize(draw)+"\n");
        }
    }
}
