using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    // No engine boot: execute the staged menu with its real Campaign, InputRouter, WorldDriver and masks.
    internal sealed partial class RecordedJournal
    {
        enum AtlasPage { Bounty }
        const int title = 31, body = 23, small = 20;
        int tab, page, bountyRegion;
        readonly Campaign game;
        readonly WorldDriver world;
        readonly InputRouter keys;
        readonly ActionInputBuffer pressed;
        readonly List<string> text = new List<string>();
        string click;
        string GateAdvice() => "";
        double Now => 1;
        bool atlas;
        string Key(InputActionId action) => keys.KeyLabel(action);
        void SyncPanel() => tab = world.Panel;
        void SetAtlas(AtlasPage target) { atlas = target == AtlasPage.Bounty; }
        static void Panel(int x,int y,int w,int h)
        {
            if (x<0 || y<0 || x+w>1280 || y+h>720) throw new Exception("outside canvas");
        }
        void Label(int x,int y,int w,string value,int style,int h=42)
        {
            Panel(x,y,w,h);
            text.Add(value);
            double width = value.Sum(c => c>127 ? 1 : .6) * style;
            if (Math.Ceiling(width/(w-8)) * style > h) throw new Exception("label bounds: " + value);
        }
        bool Button(int x,int y,int w,string value,bool selected=false)
        {
            Panel(x,y,w,50);
            if (value.Sum(c => c>127 ? 1 : .6) * 22 > w-12) throw new Exception("button bounds: " + value);
            text.Add(value);
            if (click != value) return false;
            click = null;
            return true;
        }

        internal RecordedJournal(Campaign source)
        {
            game = source;
            keys = new InputRouter(new InputSettingsStore(Path.GetFullPath("手记改键.json")));
            pressed = (ActionInputBuffer)typeof(InputRouter).GetField("pressed", BindingFlags.NonPublic|BindingFlags.Instance).GetValue(keys);
            world = new CampaignControls(game, keys).OpenWorld(File.ReadAllBytes("Assets/Resources/TownV02/broken.bytes"),
                File.ReadAllBytes("Assets/Resources/TownV02/repaired.bytes"));
        }
        void Press(InputActionId action)
        {
            pressed.Press(action);
            world.JournalInput();
            keys.ClearUnconsumed();
        }
        bool Draw(string button = null, bool street = false)
        {
            click = button; text.Clear();
            if (street) JournalStreet(621); else ShowJournal();
            return click == null;
        }
        internal void Cases(Action<bool,string> need)
        {
            keys.Assign(Interact,InputKey.K,BindingConflictResolution.Swap);
            need(Draw(street:true) && text.Any(s=>s.Contains("公告栏") && s.Contains("按 K 互动")),"remapped street prompt");
            world.Shortcut(4); OpenJournal();
            need(Draw() && text.Contains("K  追踪此项"),"remapped journal prompt");
            Press(MoveRight);
            need(journalGroup==JournalGroup.Commission,"chapter keys");
            Press(MoveDown);
            need(journalRows[journalIndex].Site=="atlas", "medal selection");
            Press(Interact);
            need(tab==0 && game.HasJournalPin && Draw("打开冒险册 · 委托册领章",true) && atlas && bountyRegion==0,"bounty deep link");
            need(Draw("取消追踪",true) && !game.HasJournalPin && game.JournalLead.Site=="notice_board", "cancel button");
            game.OpenSite("notice_board"); game.PickSiteRow(0); OpenJournal();
            need(Draw("K  追踪此项") && game.Walking && game.HasJournalPin && !game.SiteMenu && tab==0,"board shortcut");
            game.StopTracking();
            keys.Assign(BasicAttack,InputKey.K,BindingConflictResolution.Overwrite);
            need(Draw(street:true) && text.Any(s=>s.Contains("点击互动提示")),"unbound interact");
            Console.WriteLine("PASS recorded J26 journal: remap, unbound, selection, board, medal menu, cancel");
        }

        internal void Pages(Action<bool,string> need)
        {
            world.Shortcut(4); OpenJournal();
            need(Draw("已完成") && journalRows.Length>30,"archive");
            need(Draw("下一页") && journalIndex==5,"page forward");
            need(Draw("上一页") && journalIndex==0,"page back");
            int count=journalRows.Length;
            for (int i=0;i<count;i++)
            {
                need(Draw() && !text.Any(t=>t.Contains("追踪此项")),"finished task got a button");
                Press(MoveDown);
            }
            need(journalIndex==0,"wrap");
            Console.WriteLine($"PASS {count} archive details, page wrap and conservative label budgets");
        }
    }
}
