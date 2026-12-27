using System.Linq;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string echoReview, echoNote;
        int echoRow, echoColumn;
        bool echoBuy;
        readonly Texture2D[] echoPortraits = new Texture2D[4];
        static readonly string[] EchoBossIds = { "gatekeeper", "mine_overseer", "rift_lockmaster", "court_keeper" };

        partial void OpenEchoHunt()
        {
            if (!game.Walking) return;
            echoRow = echoColumn = 0;
            echoReview = null;
            string move = MenuKeys.Rescue(keys) ? "方向键选择，回车确认。" :
                $"{Key(MoveLeft)}{Key(MoveRight)} 换列，{Key(MoveUp)}{Key(MoveDown)} 选择，{Key(Interact)} 确认。";
            echoNote = move + "换面保留基础属性，只改当前预设。";
            SetAtlas(AtlasPage.EchoHunt);
        }

        void EchoAction(int column, int row)
        {
            if (!game.CanEcho || echoReview != null) return;
            echoColumn = column;
            echoRow = row;
            if (column == 0)
            {
                if (world.MarkDoor(row)) { SetAtlas(AtlasPage.Closed); DrawStage(); }
                return;
            }
            string id = EchoPattern.All[row].Item;
            var book = game.P.echo;
            if (book.Owned(id))
            {
                string preset = game.P.activePresetId;
                game.TurnEcho(preset, id, !book.Reversed(preset, id));
            }
            else if (column == 1) game.PinEcho(book.Target == id ? "" : id);
            else
            {
                if (book.Pieces < 2) { echoNote = "攒够两枚回响片即可任选图样。"; return; }
                echoBuy = false;
                echoReview = id;
                Fence();
                return;
            }
            echoNote = game.Message;
        }

        void EchoDecision(bool buy)
        {
            if (buy) { game.BuyEcho(echoReview); echoNote = game.Message; }
            echoReview = null;
            Fence();
        }

        void EchoBoardKeys()
        {
            var key = MenuKeys.Read(keys);
            if (key == Mute) { ToggleSfx(); return; }
            if (echoReview != null)
            {
                if (key == Pause) EchoDecision(false);
                else if (key == MoveLeft || key == MoveRight) echoBuy = !echoBuy;
                else if (key == Interact) EchoDecision(echoBuy);
                return;
            }
            if (key == Pause) { SetAtlas(AtlasPage.Closed); return; }
            if (key == Interact) { EchoAction(echoColumn,echoRow); return; }
            int columns = game.P.echo.Owned(EchoPattern.All[echoRow].Item) ? 2 : 3;
            if (key == MoveLeft) echoColumn = (echoColumn + columns - 1) % columns;
            if (key == MoveRight) echoColumn = (echoColumn + 1) % columns;
            int count = echoColumn == 0 ? 4 : EchoPattern.All.Length;
            int delta = key == MoveUp ? -1 : key == MoveDown ? 1 : 0;
            echoRow = (echoRow + count + delta) % count;
            if (echoColumn == 2 && game.P.echo.Owned(EchoPattern.All[echoRow].Item)) echoColumn = 1;
        }

        void DrawEchoHunt()
        {
            if (forgeText == null)
            {
                forgeText = Style(16,Ivory);
                forgeText.wordWrap = false;
                forgeText.clipping = TextClipping.Clip;
                forgeTiles = Resources.Load<Texture2D>("P4/forge/items");
            }
            var p = game.P;
            var book = p.echo;
            var preset = CombatBuildFactory.ActivePreset(p);
            bool ready = game.CanEcho;
            string target = EchoPattern.Find(book.Target)?.Name ?? "未钉目标";
            Panel(26, 23, 1228, 674);
            Label(53,39,293,"回响追件  /  单人",title);
            Label(356,41,694,$"胜利 {book.Wins}    回响片 {book.Pieces}    图样 {book.Count}/7    最多再赢 {book.Remaining} 场收齐",small);
            if (Button(1062,37,164,"返回街上")) { SetAtlas(AtlasPage.Closed); return; }
            Label(52,99,382,"四处回响  ·  反制只记战术",body);
            Label(459,99,751,$"{preset.name}    反面 {book.Used(preset.id)}/2    定向：{target}",body);
            for (int i = 0; i < 4; ++i)
            {
                int y = 150 + i * 112;
                var row = EchoEncounter.Choices[i];
                bool marked = book.Counters.Contains(EchoLedger.Rooms[i]);
                Panel(50,y,388,104);
                if (!echoPortraits[i]) echoPortraits[i] = Resources.Load<Texture2D>($"P4/beast{i+1}/" + EchoBossIds[i]);
                if (echoPortraits[i]) GUI.DrawTextureWithTexCoords(new Rect(53,y+7,70,60), echoPortraits[i], new Rect(0,5f/6,1f/8,1f/6));
                ForgeLabel(new Rect(129,y+4,198,32),row.title,20,Gold);
                ForgeLabel(new Rect(129,y+33,199,28),"推荐" + row.style + (marked ? " · 反制已录" : ""),16,marked ? Jade : Ivory);
                ForgeLabel(new Rect(65,y+64,364,32),SummonGrowth.Caption(p,row.challenge),17,Ivory);
                if (ForgeButton(new Rect(329,y+12,95,44),"标路",echoColumn == 0 && echoRow == i,ready && echoReview == null))
                { EchoAction(0,i); return; }
            }

            for (int i = 0; i < EchoPattern.All.Length; ++i)
            {
                int y = 150 + i * 64;
                var row = EchoPattern.All[i];
                bool owned = book.Owned(row.Item), pinned = row.Item == book.Target;
                bool reversed = book.Reversed(preset.id, row.Item), equipped = row.Equipped(p);
                string status = !owned ? (pinned ? "定向中" : "未解锁") : reversed ? (equipped ? "反面" : "反面待穿") :
                    equipped ? "原面" : p.inventory.Any(item => item.itemId == row.Item) ? "未穿" : "缺原件";
                Panel(456,y,772,57);
                ForgeTile(row.Item,466,y+12,32);
                ForgeLabel(new Rect(507,y+3,119,26),row.Name,18,Gold);
                ForgeLabel(new Rect(507,y+28,119,24),status,16,reversed || pinned ? Jade : Ivory);
                ForgeLabel(new Rect(626,y+3,379,50),SummonGrowth.Caption(p,row.Trade),17,Ivory);
                if (owned)
                {
                    string action = reversed ? "免费还原" : equipped ? "启用反面" : "需穿原件";
                    if (ForgeButton(new Rect(1018,y+8,194,41),action,echoColumn != 0 && echoRow == i,ready && echoReview == null))
                    { EchoAction(1,i); return; }
                    continue;
                }
                if (ForgeButton(new Rect(1018,y+8,93,41),pinned ? "取消定向" : "钉目标",echoColumn == 1 && echoRow == i,ready && echoReview == null))
                { EchoAction(1,i); return; }
                if (ForgeButton(new Rect(1119,y+8,93,41),"两片兑换",echoColumn == 2 && echoRow == i,ready && echoReview == null))
                { EchoAction(2,i); return; }
            }

            if (echoReview != null)
            {
                Label(54,612,775,$"兑换「{EchoPattern.Find(echoReview).Name}」图样？回响片 {book.Pieces} → {book.Pieces-2}，不附赠装备。",body,58);
                if (Button(859,616,154,"取消",!echoBuy)) { EchoDecision(false); return; }
                if (Button(1028,616,184,"确认兑换",echoBuy)) EchoDecision(true);
                return;
            }
            Label(54,598,1163,!ready ? "达到 50 级，战胜守晷人并交付深庭星图后开放。" : book.Full ?
                "七张图样已集齐。余片留作纪念，再战可补反制记录。" : "击败首领得 1 片。钉住图样另有 10% 机会直接获得，已有片数保留。两片任选一张。",small,38);
            Label(54,635,1163,echoNote,body,46);
        }
    }
}
