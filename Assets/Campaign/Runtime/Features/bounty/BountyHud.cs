using System;
using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] BountyRegions = { "暮铃山道", "回声铜矿", "逆潮裂谷", "月痕深庭" };
        readonly Texture2D[] bountyArt = new Texture2D[BountyBook.Jobs.Length];
        GUIStyle bountySmall, bountyGold, bountyName, bountyBody, bountyClick;
        BountyBook bounty;
        int bountyRegion;
        BountyBook BookOfMarks => bounty ??= new BountyBook(config, RosterSavePath(), game.P);
        string BountyTitle => game == null || BookOfMarks.Worn < 0 || !bounty.Ready(bounty.Worn)
            ? "" : BountyBook.Jobs[bounty.Worn].title;

        void ObserveBounty(CombatEvent e)
        {
            if (game.Battle == null || game.Practice != null || game.InTrial) return;
            if (e.Type == CombatEventType.EnemyDied || e.Type == CombatEventType.Defeated ||
                e.Type == CombatEventType.RoomCleared)
                BookOfMarks.Observe(e, game.Battle, game.P);
        }

        bool BountyButton(Rect rect, string text, bool marked = false)
        {
            var before = GUI.backgroundColor;
            GUI.backgroundColor = marked ? Gold : new Color(.58f, .70f, .82f);
            bool pressed = GUI.Button(rect, text, bountyClick);
            GUI.backgroundColor = before;
            return pressed;
        }

        void DrawBounty(Rect area)
        {
            if (bountySmall == null)
            {
                bountySmall = Style(17, Jade);
                bountyBody = Style(17, Ivory);
                bountyGold = Style(20, Gold);
                bountyName = Style(22, Ivory);
                bountyClick = new GUIStyle(GUI.skin.button) { font = font, fontSize = 18, wordWrap = false };
            }
            var book = BookOfMarks;
            book.Reconcile(game.P);
            int medals = 0;
            for (int i = 0; i < BountyBook.Jobs.Length; i++) if (book.Claimed(i) && book.Ready(i)) medals++;
            Label(12, 1, 590, RosterName + "   /   " + (BountyTitle == "" ? "未佩戴称号" : "「" + BountyTitle + "」"), bountyGold, 32);
            Label(630, 1, 260, $"暮铃镇委托   ·   奖章 {medals} / 12", bountyName, 32);
            for (int chapter = 0; chapter < 4; chapter++)
            {
                int n = 0;
                for (int i = chapter * 3; i < chapter * 3 + 3; i++) if (book.Ready(i) && !book.Claimed(i)) n++;
                if (BountyButton(new Rect(7 + chapter * 223, 39, 215, 37),
                    BountyRegions[chapter] + (n == 0 ? "" : "  ·  可领 " + n), chapter == bountyRegion))
                { bountyRegion = chapter; game.Sound("UiConfirm"); }
            }
            for (int row = 0; row < 3; row++)
            {
                int index = 3 * bountyRegion + row;
                int y = 83 + row * 96;
                var job = BountyBook.Jobs[index];
                bool ready = book.Ready(index), claimed = ready && book.Claimed(index);
                bool boss = row == 2, worn = claimed && book.Worn == index;
                Panel(8, y, 883, 89);
                if (!bountyArt[index]) bountyArt[index] = Resources.Load<Texture2D>("P4/beast" + (bountyRegion + 1) + "/" + job.id);
                if (bountyArt[index])
                {
                    int frame = (int)(Time.unscaledTime * 7) % 8;
                    GUI.DrawTextureWithTexCoords(new Rect(12, y + 2, boss ? 96 : 84, 84), bountyArt[index],
                        new Rect(frame / 8f, 5f / 6, 1f / 8, 1f / 6));
                }
                string kind = boss ? "首领" : "讨伐";
                Label(111, y + 6, 280, kind + "   /   " + config.Enemy(job.id).name, bountyName, 35);
                Label(394, y + 7, 110, $"{Math.Min(job.goal, book.Kills(index))} / {job.goal}", ready ? bountySmall : bountyBody, 33);
                Label(112, y + 43, 580, job.tip, bountyBody, 35);
                Label(500, y + 6, 204, "「" + job.title + "」", claimed ? bountyGold : bountyBody, 35);
                if (ready)
                {
                    if (BountyButton(new Rect(708, y + 19, 165, 49),
                        worn ? "佩戴中 · 卸下" : claimed ? "佩戴称号" : "领章并佩戴", !claimed || worn))
                    {
                        bool ok = book.Save(index);
                        game.Sound(ok ? "DeliverySuccess" : "UiError");
                        if (ok) game.Message = book.Message;
                    }
                }
                else Label(729, y + 19, 150, boss ? "等待挑战" : "自动追踪中", bountySmall, 49);
            }
            string challenge = book.Gilt(bountyRegion) ? "镀金达成" : "首领战结束时生命不少于 75%，首领章镀金";
            Label(15, 370, 875, "进阶挑战   /   " + challenge + "。所有称号仅作纪念。", bountyGold, 36);
            Label(15, 409, 716, book.Message ?? "通关后统计该房间的击杀，勘察与练习不计入。每枚奖章只可领取一次。", bountySmall, 32);
            if (book.NeedsSave && BountyButton(new Rect(744, 407, 140, 36), "保存镀金")) book.Save(-1);
        }
    }
}
