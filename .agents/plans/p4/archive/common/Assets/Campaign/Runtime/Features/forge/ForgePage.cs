using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        ForgeBook forgeBook;
        ForgeBook.Entry forgeRow;
        int forgeCopy, forgeMaterial = -1;
        string forgeTicket, forgeNote;
        bool forgeFailed;
        Texture2D forgeTiles, staffTiles;
        bool staffTilesRequested;
        GUIStyle forgeText;
        string[] forgeGains, forgeLosses;
        static readonly Color ForgeMuted = new Color32(181,191,216,255), ForgeRose = new Color32(255,152,133,255);

        void ForgeSelect(ForgeBook.Entry row, int index = 0)
        {
            forgeRow = row;
            forgeCopy = index;
            forgeTicket = forgeNote = null;
            forgeMaterial = -1;
            var changes = forgeBook.Compare(row,row.Bag.ElementAtOrDefault(index));
            forgeGains = changes.Where(c => c.good).Select(c => c.caption).ToArray();
            forgeLosses = changes.Where(c => !c.good).Select(c => c.caption).ToArray();
        }

        void ForgeReload(ItemInstance chosen = null)
        {
            forgeBook = new ForgeBook(game.Service);
            var next = chosen == null ? forgeBook.Rows.OrderByDescending(r => r.Priority).First() :
                forgeBook.Rows.First(r => r.Def.id == chosen.itemId);
            ForgeSelect(next,chosen == null ? 0 : Math.Max(0,Array.FindIndex(next.Bag,i => i.instanceId == chosen.instanceId)));
        }

        void ForgeFinish(ProgressionResult result, string sound, ItemInstance selected = null)
        {
            if (!result.Ok || result.Code != ProgressionCode.DuplicateRequest)
                game.ResultSound(result.Ok && result.Code == ProgressionCode.Ok,sound,forgeTicket);
            if (result.Ok) ForgeReload(result.Item ?? selected);
            else if (result.Code != ProgressionCode.SaveFailed) forgeTicket = null;
            forgeFailed = !result.Ok;
            game.Message = forgeNote = result.Code == ProgressionCode.SaveFailed
                ? "保存失败，操作未提交，可重试。" : result.Message;
        }

        void ForgeFill(Rect rect, Color shade)
        {
            var old = GUI.color;
            GUI.color = shade;
            GUI.DrawTexture(rect,Texture2D.whiteTexture);
            GUI.color = old;
        }

        void ForgeLabel(Rect rect, string caption, int size, Color color, bool center = false)
        {
            forgeText.fontSize = size;
            forgeText.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            forgeText.normal.textColor = color;
            GUI.Label(rect,caption,forgeText);
        }

        bool ForgeButton(Rect rect, string caption, bool lit = false, bool enabled = true)
        {
            bool hover = enabled && rect.Contains(Event.current.mousePosition);
            ForgeFill(rect, !enabled ? new Color32(39,42,60,255) : hover ? new Color32(78,85,106,255) :
                lit ? new Color32(46,85,86,255) : new Color32(54,60,84,255));
            ForgeLabel(rect,caption,16,!enabled ? ForgeMuted : lit ? Jade : Ivory,true);
            return enabled && GUI.Button(rect,GUIContent.none,GUIStyle.none);
        }

        void ForgeTile(string id, int x, int y, int size)
        {
            // G08 projects the weapon item, not the recipe ID. A missing staff has no sword fallback.
            int key = id switch {
                "worn_staff" => 0, "watchman_staff" => 1,
                "tempered_staff" => 2, "gatebreaker_staff" => 3,
                _ => -1
            };
            if (key >= 0)
            {
                if (!staffTilesRequested)
                {
                    staffTiles = Resources.Load<Texture2D>("P4/forge/staves");
                    staffTilesRequested = true;
                }
                if (staffTiles && staffTiles.width == 96 && staffTiles.height == 24)
                    GUI.DrawTextureWithTexCoords(new Rect(x,y,size,size),staffTiles,new Rect(key/4f,0,1f/4f,1));
                return;
            }
            int i = ItemIcons.Tile(id);
            if (i < 0) return;
            if (!forgeTiles) forgeTiles = Resources.Load<Texture2D>("P4/forge/items");
            if (!forgeTiles || forgeTiles.width != 192 || forgeTiles.height != 96) return;
            GUI.DrawTextureWithTexCoords(new Rect(x,y,size,size),forgeTiles,new Rect(i%8/8f,1-(i/8+1)/4f,1f/8f,1f/4f));
        }

        void DrawForge(Rect area)
        {
            if (game.InRoom || game.Pending || craft?.Request != null) {
                GUI.Label(area,"请先完成当前结算或关闭工坊确认页。",body);
                return;
            }
            if (forgeText == null)
            {
                forgeText = Style(16,Ivory);
                forgeText.wordWrap = false;
                forgeText.clipping = TextClipping.Clip;
            }
            if (forgeBook == null || game.P != forgeBook.Profile) ForgeReload();
            ForgeFill(area,new Color32(24,28,44,255));
            if (forgeTicket == null && DrawTrail(false)) return;
            if (DrawRefining()) return;
            if (DrawWeaponForge()) return;
            var preset = forgeBook.Preset;
            ForgeLabel(new Rect(9,4,126,34),$"{preset.name.Split('·')[0].Trim()} · Lv.{game.P.level}",15,Gold);
            var presets = game.P.presets;
            var other = presets.Count > 1 ? presets[(presets.IndexOf(preset)+1) % presets.Count] : null;
            if (other != null && ForgeButton(new Rect(224,4,117,34),"切换预设",false,forgeTicket == null))
            {
                ForgeFinish(game.Service.SwitchPreset(other.id),"Loadout");
                return;
            }
            for (int n = 0; n < forgeBook.Rows.Length; n++)
            {
                var entry = forgeBook.Rows[n];
                int x = 5+n%4*85, y = 44+n/4*80;
                var box = new Rect(x,y,81,76);
                bool current = entry == forgeRow;
                bool hover = box.Contains(Event.current.mousePosition) && forgeTicket == null;
                bool worn = entry.Worn?.itemId == entry.Def.id;
                ForgeFill(box,current ? new Color32(101,77,48,255) : hover ? new Color32(67,76,96,255) :
                    entry.Bag.Length == 0 ? new Color32(33,37,55,255) : new Color32(42,51,73,255));
                if (current) ForgeFill(new Rect(x,y,81,2),Gold);
                ForgeTile(entry.Def.id,x+17,y+3,48);
                if (worn || entry.Priority > 0)
                    ForgeLabel(new Rect(x+57,y,23,22),worn ? "穿" : entry.Bag.Length > 0 ? "荐" : "造",14,worn ? Jade : Gold,true);
                ForgeLabel(new Rect(x,y+50,81,24),entry.Def.name,15,current ? Gold : entry.Bag.Length == 0 ? ForgeMuted : Ivory,true);
                if (forgeTicket == null && GUI.Button(box,GUIContent.none,GUIStyle.none)) { ForgeSelect(entry); return; }
            }
            if (forgeTicket == null) ForgeDetails();
            else ForgeReview();
        }

        void ForgeDetails()
        {
            var row = forgeRow;
            var def = row.Def;
            var bag = row.Bag;
            var chosen = bag.ElementAtOrDefault(forgeCopy);
            var worn = row.Worn;
            bool same = chosen != null && worn == chosen;
            ForgeTile(def.id,355,6,72);
            ForgeLabel(new Rect(434,4,344,31),$"{def.name}  ·  {row.Slot.name}  Lv.{def.requiredLevel}",20,Gold);
            ForgeLabel(new Rect(434,37,444,30),chosen == null ? "未持有  ·  以下为基础款预览" :
                $"背包 {CraftNumber(chosen)}    {chosen.rank} 阶  +{game.Service.EnhancementLevel(chosen)}    {(same ? "穿戴中" : row.Advice)}",16,Jade);
            if (bag.Length > 1 && ForgeButton(new Rect(771,5,120,31),$"换件 {forgeCopy+1}/{bag.Length}"))
            { ForgeSelect(row,(forgeCopy+1)%bag.Length); return; }
            string current = worn == null ? GearEmpty(game.P,row.Slot) : game.Service.Catalog.Item(worn.itemId).name +
                $"  {CraftNumber(worn)}  {worn.rank} 阶  +{game.Service.EnhancementLevel(worn)}";
            ForgeLabel(new Rect(355,76,365,30),"当前  ·  " + current,16,Ivory);
            if (ForgeButton(new Rect(719,71,172,37),same ? "卸下" : chosen == null ? "尚未持有" :
                row.Blocked != "" ? row.Blocked : "装备到当前预设",!same,chosen != null && row.Blocked == ""))
            {
                ForgeFinish(same ? game.Service.Unequip(row.Slot.slot) : game.Service.Equip(chosen.instanceId,row.Slot.slot),"Loadout",chosen);
                return;
            }
            string stats = string.Join("   ",def.baseStats.Select(s => (s.stat == "Attack" ? "攻击" : s.stat == "MaxHp" ? "生命" :
                s.stat == "MaxMp" ? "蓝量" : "减伤") + GearSigned(s.value) + (s.stat == "Defense" ? "%" : "")));
            string effects = string.Join("   ",def.effectIds.Select(e => GearEffect(game.Service.Catalog.Modifier(e)).Replace('\n',' ')));
            ForgeLabel(new Rect(355,110,540,24),"基础  ·  " + stats,16,Ivory);
            ForgeLabel(new Rect(355,134,540,24),effects == "" ? "无附加效果" : effects,16,ForgeMuted);
            ForgeFill(new Rect(351,162,542,54),new Color32(35,44,63,255));
            string gain = forgeGains.Length > 0 ? string.Join("    ",forgeGains) : "无属性提升";
            ForgeLabel(new Rect(358,163,528,26),row.Blocked != "" ? row.Blocked : same ? "本件已生效" : "换上后    " + gain,16,Jade);
            ForgeLabel(new Rect(358,188,528,26),forgeLosses.Length > 0 ? "取舍    " + string.Join("    ",forgeLosses) :
                "穿 · 正穿戴     荐 · 无损提升     造 · 材料已齐",15,forgeLosses.Length > 0 ? ForgeRose : ForgeMuted);
            var step = ForgeStep();
            var recipe = row.Recipe;
            var sources = forgeBook.Sources(def.id);
            if (recipe != null || step != null)
            {
                string blocked = forgeBook.Gate(row,chosen,step);
                string plan = step == null ? "制作" : $"{step.name} 升阶 +{step.attackDelta} 攻";
                ForgeLabel(new Rect(355,219,355,34),plan+"  ·  "+CraftBlueprint(step?.unlockFlag ?? recipe.unlockFlag),15,Gold);
                if (ForgeButton(new Rect(719,219,172,33),blocked ?? (step == null ? "制作预览" : "升阶预览"),true,blocked == null))
                { forgeTicket = Guid.NewGuid().ToString("N"); forgeNote = null; return; }
                var costs = step?.materialCosts ?? recipe.materialCosts;
                bool surplus = step == null && (recipe.repeatable || row.Bag.Length > 0);
                int x = 355;
                if (sources.Length > 0)
                {
                    if (ForgeButton(new Rect(x,258,86,37),"成品掉落",forgeMaterial < 0)) forgeMaterial = -1;
                    x += 91;
                }
                else if (forgeMaterial < 0) forgeMaterial = 0;
                int width = (895-x)/costs.Length;
                for (int i = 0; i < costs.Length; i++)
                {
                    var cost = costs[i];
                    var info = CraftMaterial(cost,surplus,step == null ? ForgeTrail.Quote(game.Service,recipe) : null);
                    if (ForgeButton(new Rect(x,258,width-4,37),"      "+info.Caption.Replace("   "," "),forgeMaterial==i)) forgeMaterial = i;
                    ForgeTile(cost.itemId,x+5,264,24);
                    x += width;
                }
                if (forgeMaterial >= 0) sources = forgeBook.Sources(costs[forgeMaterial].itemId);
            }
            else ForgeLabel(new Rect(355,221,500,34),"获得途径   ·   仅限首通奖励或初始携带",16,Gold);
            int top = recipe == null && step == null ? 263 : 301;
            foreach (string line in sources) { ForgeLabel(new Rect(355,top,540,25),line,15,Ivory); top += 25; }
            if (ForgeButton(new Rect(692,410,84,34),"精炼",true)) { OpenRefining(); return; }
            if (ForgeButton(new Rect(596,410,91,34),"回响追件")) { OpenEchoHunt(); return; }
            if (ForgeButton(new Rect(781,410,110,34),"留料与来源")) { TrailOpen(false); return; }
            forgeText.wordWrap = true;
            ForgeLabel(new Rect(355,407,236,41),forgeNote ?? $"背包 {game.P.inventory.Count}/{game.P.inventoryCapacity}  ·  点材料查来源",
                forgeNote == null ? 16 : 14,forgeNote == null ? ForgeMuted : forgeFailed ? ForgeRose : Jade);
            forgeText.wordWrap = false;
        }

        AscensionDefinition ForgeStep() => forgeRow.Bag.Length == 0 ? null : Array.Find(config.ascensions,
            a => a.item == forgeRow.Def.id && a.fromRank == forgeRow.Bag[forgeCopy].rank);

        void ForgeReview()
        {
            var step = ForgeStep();
            var recipe = forgeRow.Recipe;
            var chosen = forgeRow.Bag.ElementAtOrDefault(forgeCopy);
            var costs = step?.materialCosts ?? recipe.materialCosts;
            ForgeTile(forgeRow.Def.id,373,24,72);
            ForgeLabel(new Rect(462,27,410,40),"核对消耗  ·  " + forgeRow.Def.name,21,Gold);
            ForgeLabel(new Rect(462,68,410,30),step == null ? "成品占用一格背包，制作后单独装备。" :
                $"{CraftNumber(chosen)}   {step.fromRank} → {step.toRank} 阶  ·  所有共用预设生效",16,Ivory);
            var payable = step == null ? ForgeTrail.Quote(game.Service,recipe) : costs;
            if (payable == null) { forgeTicket = null; forgeNote = "材料不足或预留，请重新核对。"; return; }
            int y = 124;
            foreach (var cost in costs)
            {
                int stock = game.Service.MaterialCount(cost.itemId);
                ForgeTile(cost.itemId,384,y,48);
                int pay = Array.Find(payable,c => c.itemId == cost.itemId)?.quantity ?? 0;
                string credit = pay < cost.quantity ? $" · 旧炉抵 {cost.quantity-pay}" : "";
                ForgeLabel(new Rect(452,y,427,48),$"{game.Service.Catalog.Item(cost.itemId).name} 实付 ×{pay}{credit}    {stock} → {stock-pay}",17,Ivory);
                y += 56;
            }
            ForgeLabel(new Rect(380,244,500,37),step == null ? $"金币 ×{recipe.goldCost}    " + (recipe.repeatable ? "可重复制作" : "该图纸仅能使用一次") :
                $"升阶后保留强化，额外攻击 +{step.attackDelta}",17,Jade);
            if (forgeNote != null) ForgeLabel(new Rect(380,282,500,42),forgeNote,16,ForgeRose);
            if (ForgeButton(new Rect(380,343,223,49),"取消")) { forgeTicket = forgeNote = null; return; }
            if (ForgeButton(new Rect(619,343,248,49),step == null ? "确认制作" : "确认升阶",true))
            {
                if (game.P != forgeBook.Profile || game.Pending || game.InRoom) { ForgeReload(); return; }
                var result = step == null ? game.Service.Craft(recipe.id,forgeTicket) : game.Service.Ascend(chosen.instanceId,step.id,forgeTicket);
                ForgeFinish(result,step == null ? "CraftSuccess" : "Ascended");
            }
        }
    }
}
