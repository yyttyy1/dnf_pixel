using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void DrawEndingReceipt()
        {
            bool retry = game.EndingRetry;
            string heading = retry ? "首胜尚未保存" : game.Ended ? "再战告捷" : "战胜抹平者";
            string note = game.Ended ? "首胜已记入镇志。本次再战不重复发放纪念。" :
                "确认后保存首胜纪念，回南门与青棠交班。镇志尾页可随时重读。";
            bool stale = retry && (game.Message.Contains("其他会话") || game.Message.Contains("已变更"));
            if (retry) note = stale
                ? "进度已变动，无法覆盖。重新载入会放弃这次尚未写入的胜利，以存档为准。"
                : "本场胜利仍在。请解除存档占用或检查剩余空间，留在此页重试，无需重新战斗。";
            string action = retry ? "重试保存" : game.Ended ? "回镇重读尾页" : "确认首胜并回镇";
            Panel(302,165,676,310);
            Label(335,195,607,heading,title);
            Label(335,249,607,note,body,95);
            if (stale && Button(649,376,294,"放弃本场并重新载入")) { ReloadRoster(); return; }
            if (Button(335,376,stale ? 302 : 608,Key(Interact) + "    " + action,true)) Confirm();
        }

        void DrawHomecoming()
        {
            bool summit = visitPage == VisitPage.Summit;
            bool story = visitPage == VisitPage.SouthGate;
            Panel(70,42,1140,636);
            string heading = summit ? "山门   /   单人试炼" : story ? "南门   /   青棠交班" : "镇志   /   四域补遗";
            Label(111,67,524,heading,title);
            Label(695,67,484,$"{RosterName}    Lv.{game.P.level}    {CombatBuildFactory.ActivePreset(game.P).name}",small);
            TrialLine(110,128,1054,1,Gold);
            if (summit) DrawSummitPass();
            else if (story) DrawLastPage();
            else DrawMissingStories();
            for (int i = 0; i < visitChoices.Count; i++)
            {
                var choice = visitChoices[i];
                if (!Button(818,151+58*i,346,(visitIndex == i ? "›  " : "") + choice.text,visitIndex == i)) continue;
                choice.choose();
                return;
            }
            TrialLine(110,568,1054,1,Gold);
            Label(110,574,1054,visitNote,body,47);
            Label(110,621,1054,NavHelp,small,37);
        }

        void DrawSummitPass()
        {
            for (int i = 0; i < visitPass.Rows.Length; i++)
            {
                var row = visitPass.Rows[i];
                int y = 141 + 69*i;
                Label(110,y,640,(row.done ? "已达成    " : "待完成    ") + row.title,row.done ? small : body,35);
                Label(204,y+32,581,row.direction,small,31);
            }
            TrialLine(110,424,650,1,Gold);
            if (game.P.classId == CharacterClassCatalog.Summoner)
            {
                Label(110,437,680,"手击留印，截令破倒流。双镜本人换线，合击攻核。",body);
                Label(110,480,680,"手击、三契、护阵、跳跃、借风与瞬移可用。伙伴不能代站。",small);
                Label(110,516,680,"额外技能槽停用。倒流前留好铃鸮截令，打断需 25 蓝。",small);
                return;
            }
            Label(110,437,680,"起拍、错拍先留印。破势截倒流，折线与返照要换位。",body);
            Label(110,480,680,"留痕时攻核心。只可用普攻、追斩、破势、回风守与跳跃。",small);
            Label(110,516,680,"额外技能槽在试炼中停用，回镇后保留原装配。",small);
        }

        void DrawLastPage()
        {
            var entry = ReadStory().Pages[storyIndex];
            DrawStoryArt(entry.art,new Rect(111,153,640,176));
            Label(110,342,640,entry.title,title);
            if (storyType == null) storyType = Style(20,Ivory);
            Label(110,388,668,entry.text,storyType,107);
            Label(110,504,687,$"归灯 {game.Rumors.Count}/4    " + game.Rumors.MissingHint,small,51);
        }

        void DrawMissingStories()
        {
            var rumors = game.Rumors;
            Label(110,145,657,$"归灯  {rumors.Count} / 4" + (game.Ended ? "    ·    《" + rumors.EndingTitle + "》" : ""),title);
            for (int i = 1; i <= 4; i++)
            {
                var item = rumors.Chapter(i);
                int y = 200 + 87*(i-1);
                Label(110,y,642,(item.Done ? "已完成    " : "待补遗    ") + item.Name,body,39);
                Label(110,y+39,664,item.Directions,small,36);
            }
        }
    }
}
