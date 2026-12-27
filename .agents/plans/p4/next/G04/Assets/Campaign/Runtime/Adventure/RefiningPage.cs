using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        GameProfile refiningOwner;
        readonly string[] refiningPreview = new string[Refining.Plans.Count];
        string refiningNote;
        bool refiningError;

        void OpenRefining()
        {
            refiningOwner = game.P;
            refiningNote = null;
            refiningError = false;
            for (int i = 0; i < Refining.Plans.Count; i++)
                refiningPreview[i] = Refining.Plans[i].Preview(game.Service);
        }

        bool DrawRefining()
        {
            if (refiningOwner != game.P || forgeTicket != null)
            {
                refiningOwner = null;
                return false;
            }
            var preset = forgeBook.Preset;
            ForgeLabel(new Rect(18,6,640,35),"炉印精炼   /   " + preset.name,21,Gold);
            if (ForgeButton(new Rect(746,6,136,35),"返回工坊")) { refiningOwner = null; return true; }
            ForgeLabel(new Rect(18,40,868,28),"首胜各得一印，精炼必成。前刻、后刻各选一片或留空。换片免费，仅改当前预设。",17,Ivory);
            for (int i = 0; i < Refining.Plans.Count; i++)
            {
                var plan = Refining.Plans[i];
                int y = 78 + i*80;
                bool owned = plan.Crafted(game.P), active = plan.Equipped(preset);
                bool ready = plan.Earned(game.P);
                bool open = plan.Open(game.P) || plan.Seal == plan.Opener;
                string status = active ? "已装配" : owned ? "已精炼" : ready ? "炉印 ×1" : "待首胜";
                ForgeFill(new Rect(14,y,872,74),active ? new Color32(35,65,65,255) : new Color32(35,44,63,255));
                ForgeLabel(new Rect(25,y+3,685,31),$"{plan.Slot}  ·  {plan.Name}    {plan.Node}   /   {status}",18,
                    active ? Jade : ready ? Gold : ForgeMuted);
                ForgeLabel(new Rect(25,y+35,685,33),refiningPreview[i],16,Ivory);
                string action = owned ? active ? "卸下" : "装入" : !ready ? "缺少炉印" : !open ? "先开" + plan.Slot : "精炼 ×1";
                if (!ForgeButton(new Rect(727,y+15,146,44),action,!active,ready && open)) continue;
                if (game.Pending || game.InRoom || game.P != refiningOwner) return true;
                var result = owned ? game.Service.SetSeal(refiningOwner,plan,!active) : game.Service.Refine(refiningOwner,plan);
                game.ResultSound(result.Ok,owned ? "Loadout" : "CraftSuccess",null);
                if (result.Ok) { ForgeReload(); OpenRefining(); }
                refiningError = !result.Ok;
                game.Message = refiningNote = result.Code == ProgressionCode.SaveFailed ? "保存失败，炉印和装配未改变，可重试。" : result.Message;
                return true;
            }
            ForgeLabel(new Rect(18,399,864,42),refiningNote ?? "先炼守门开前刻，先炼司闸开后刻。实增与空位比较；同位换片会替换原效果。",
                16,refiningError ? ForgeRose : refiningNote != null ? Jade : ForgeMuted);
            return true;
        }
    }
}
