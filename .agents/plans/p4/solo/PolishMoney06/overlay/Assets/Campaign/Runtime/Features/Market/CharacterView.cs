using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int CharacterRows = 5;
        static readonly string[] CharacterTabs = { "装备栏", "战斗效果", "属性来源" };
        GameProfile characterOwner, characterView;
        BuildPreview characterActual, characterShown;
        EquipmentPreset characterPreset;
        int characterTab, characterCursor, characterPage;
        GUIStyle characterText, characterHint, characterHeading, characterName;
        readonly List<(string name, string detail)> characterSources = new List<(string,string)>();
        readonly List<string> characterItems = new List<string>();

        void CloseCharacter()
        {
            characterOwner = characterView = null;
            characterActual = characterShown = null;
            characterPreset = null;
            characterSources.Clear();
            characterItems.Clear();
            characterTab = characterCursor = characterPage = 0;
        }

        // 角色事务以新对象提交。预览只在切换预设时克隆一次，切页或换角丢弃。
        void CharacterRefresh()
        {
            if (characterOwner == game.P) return;
            CloseCharacter();
            characterOwner = game.P;
            characterActual = new CombatBuildFactory(game.Service.Catalog).Preview(characterOwner);
            CharacterInspect(characterOwner.activePresetId);
        }

        int CharacterPages => (characterSources.Count + CharacterRows - 1) / CharacterRows;

        void CharacterNext()
        {
            var list = characterView.presets;
            CharacterInspect(list[(list.IndexOf(characterPreset) + 1) % list.Count].id);
        }

        void CharacterSelect(int next)
        {
            characterTab = (next + CharacterTabs.Length) % CharacterTabs.Length;
            characterCursor = characterPage = 0;
        }

        void CharacterDigits()
        {
            SetAtlas(AtlasPage.HubShop);
            if (atlas == AtlasPage.HubShop) OpenDigitShop(true);
        }

        void CharacterKeys()
        {
            if (keys.IsPressed(BasicAttack)) { CharacterDigits(); return; }
            CharacterRefresh();
            int h = keys.IsPressed(MoveLeft) ? -1 : keys.IsPressed(MoveRight) ? 1 : 0;
            if (h != 0) { CharacterSelect(characterTab + h); return; }
            int v = keys.IsPressed(MoveUp) ? -1 : keys.IsPressed(MoveDown) ? 1 : 0;
            if (characterTab == 2) characterPage = (characterPage + v + CharacterPages) % CharacterPages;
            if (characterTab == 0)
            {
                int n = characterItems.Count + 1;
                characterCursor = (characterCursor + v + n) % n;
            }
            if (!keys.IsPressed(Interact)) return;
            if (characterCursor == 0) CharacterNext();
            else HubOpenItem(characterItems[characterCursor - 1]);
        }

        void DrawCharacter(Rect area)
        {
            CharacterRefresh();
            if (characterText == null)
            {
                characterText = Style(17, Ivory);
                characterHint = Style(17, Jade);
                characterHeading = Style(18, Gold);
                characterName = Style(22, Gold);
            }
            var p = characterOwner;
            var level = game.Service.Catalog.Level(p.level);
            int xp = level.expToNext;
            Panel(0, 0, area.width, 76);
            Label(14, 5, 288, RosterName, characterName, 34);
            Label(14, 39, 288, $"{CharacterClassCatalog.Name(p.classId)}    Lv.{p.level} / {ProgressionCatalog.MaxLevel}", characterText, 30);
            Label(314, 4, 292, xp == 0 ? "经验   已满级" : $"经验   {p.experience} / {xp}", characterHint, 30);
            ForgeFill(new Rect(317, 35, 268, 6), new Color32(70, 70, 88, 255));
            if (xp == 0 || p.experience > 0) ForgeFill(new Rect(317, 35, xp == 0 ? 268 : 268f * p.experience / xp, 6), Jade);
            Label(314, 43, 292, xp == 0 ? "已达到等级上限" : $"再获 {xp - p.experience} 经验升至 Lv.{p.level + 1}", characterText, 28);
            GUI.DrawTexture(new Rect(625, 12, 20, 20), TownGlyphs.Get("coin"));
            TownFrames.Text(new Rect(649, 6, 244, 32), GoldText.Format(p.gold), font, 18, Gold, dark:true);
            Label(625, 39, 111, $"首胜  {p.encounterCounter}/{game.RoomCount}", characterText, 30);
            if (TownFrames.Button(new Rect(738, 35, 153, 36), $"{Key(BasicAttack)}  伤害数字", font, size: 17))
            { CharacterDigits(); return; }
            Panel(0, 84, 323, 366);
            Panel(331, 84, 569, 366);
            CharacterStats(level);
            if (p.presets.Count > 1 && Button(11, 349, 301, (characterCursor == 0 ? "›  " : "") + "查看下一套预设", characterCursor == 0))
            { CharacterNext(); return; }
            for (int i = 0; i < CharacterTabs.Length; ++i)
            {
                bool active = i == characterTab;
                if (Button(342 + 185*i, 93, 178, (active ? "›  " : "") + CharacterTabs[i], active))
                { CharacterSelect(i); return; }
            }
            if (characterTab == 0) CharacterGear();
            else if (characterTab == 1) CharacterEffects();
            else CharacterDetails();
        }

        void CharacterStats(CharacterLevelData level)
        {
            bool preview = characterShown != characterActual;
            var a = characterActual.Build;
            var b = characterShown.Build;
            float unit = Math.Max(1, game.Service.Catalog.Level(1).baseAttack);
            Label(11, 92, 306, "出战   " + CombatBuildFactory.ActivePreset(characterOwner).name, characterHeading, 27);
            Label(11, 120, 306, preview ? "仅预览   " + characterPreset.name : "当前实装   ·   章节战斗", characterHint, 27);
            void Row(int i, string label, string value, string active, string other)
            {
                int y = 148 + i * 28;
                Label(11, y, 86, label, characterText, 28);
                Label(100, y, 66, value, characterText, 28);
                Label(173, y, 68, active, characterHint, 28);
                if (preview) Label(246, y, 73, other, characterHeading, 28);
            }
            Row(0, "属性", "基础", "出战", "预览");
            Row(1, "生命上限", $"{level.baseHp}", $"{a.maxHp:0.##}", $"{b.maxHp:0.##}");
            Row(2, "蓝量上限", $"{level.baseMp}", $"{a.maxMp:0.##}", $"{b.maxMp:0.##}");
            Row(3, "攻击", $"{level.baseAttack}", $"{a.attackScale*unit:0.##}", $"{b.attackScale*unit:0.##}");
            Row(4, "减伤", "0%", $"{a.damageReductionPercent:0.##}%", $"{b.damageReductionPercent:0.##}%");
            Row(5, "额外承伤", "0%", $"{a.damageTakenPercent:0.##}%", $"{b.damageTakenPercent:0.##}%");
            Row(6, "冷却缩短", "0%", $"{100*(1-a.cooldownScale):0.##}%", $"{100*(1-b.cooldownScale):0.##}%");
            Label(11, 403, 308, $"{Key(MoveLeft)} / {Key(MoveRight)} 切页    {Key(Interact)} 确认", characterHint, 39);
        }

        void CharacterGear()
        {
            var catalog = game.Service.Catalog;
            var slots = catalog.Config.equipmentSlots;
            int row = 0;
            for (int i = 0; i < slots.Length; ++i)
            {
                var slot = slots[i];
                int x = 343 + i / 6 * 277, y = 150 + i % 6 * 42;
                var item = CombatBuildFactory.Find(characterView, characterPreset.Get(slot.slot));
                var rect = new Rect(x, y, 270, 38);
                bool selected = item != null && ++row == characterCursor;
                bool hover = item != null && rect.Contains(Event.current.mousePosition);
                ForgeFill(rect, selected ? new Color32(96, 72, 45, 255) : hover ? new Color32(71, 77, 102, 255) :
                    item != null ? new Color32(48, 54, 76, 255) : new Color32(35, 37, 54, 255));
                Label(x+4, y, 89, (selected ? "› " : "") + slot.name, item != null ? characterHeading : characterText, 38);
                if (item == null)
                {
                    Label(x+105, y, 154, GearEmpty(characterView, slot), characterText, 38);
                    continue;
                }
                ForgeTile(item.itemId, x+94, y+3, 32);
                Label(x+129, y, 138, catalog.Item(item.itemId).name + "  #" + (1 + characterView.inventory.IndexOf(item)), characterHint, 38);
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) { HubOpenItem(item.instanceId); return; }
            }
            Label(345, 403, 544, $"装备 {row}/{slots.Length}    {Key(MoveUp)} / {Key(MoveDown)} 选择    点装备查看背包详情", characterHint, 39);
        }

        void CharacterEffects()
        {
            var p = characterView;
            var b = characterShown.Build;
            void Line(int i, string label, string value)
            {
                int y = 147 + i * 32;
                Label(349, y, 220, SummonGrowth.Caption(p, label), characterText, 32);
                Label(574, y, 316, value, characterHint, 32);
            }
            Line(0, "攻击倍率", $"× {b.attackScale:0.###}");
            Line(1, "普攻命中回蓝", $"{8 + b.basicHitMpBonus:0.##}   （基础 8）");
            Line(2, "高血额外回蓝", b.basicHitHighHpBonus > 0 ? $"+{b.basicHitHighHpBonus}   生命 ≥ {b.highHpThresholdPercent}%" : "未激活");
            Line(3, "追斩命中返还冷却", $"{b.chaseHitCooldownRefundMs} 毫秒");
            Line(4, "精挡后下次破势增伤", $"{b.perfectBlockBreakBonusPercent}%");
            Label(349, 309, 535, characterShown.Overflow.Length == 0 ? "各项效果均未溢出" :
                "超出上限，未计入：" + SummonGrowth.Caption(p, characterShown.Overflow), characterHeading, 54);
            Label(349, 363, 535, "已装配技能   ·   各预设共用", characterText, 32);
            for (int i = 0; i < Campaign.Slots.Length; i++)
            {
                var slot = Campaign.Slots[i];
                string id = p.skillLoadout.Resolve(slot, b);
                string name = id == null ? "空位" : game.Service.Catalog.Config.Skill(id).name;
                Label(349 + i * 183, 396, 179, Key(slot) + "  " + name, characterHint, 46);
            }
        }

        void CharacterDetails()
        {
            int first = characterPage * CharacterRows;
            for (int i = first; i < Math.Min(first + CharacterRows, characterSources.Count); ++i)
            {
                var row = characterSources[i];
                int y = 147 + (i - first) * 49;
                Label(346, y, 145, row.name, characterHeading, 49);
                Label(496, y, 395, row.detail, characterText, 49);
            }
            Label(345, 394, 306, $"各项原值 · 第 {characterPage+1}/{CharacterPages} 页", characterHint, 50);
            if (CharacterPages <= 1) return;
            if (Button(666, 394, 110, "上页")) characterPage = (characterPage + CharacterPages - 1) % CharacterPages;
            if (Button(782, 394, 110, "下页")) characterPage = (characterPage + 1) % CharacterPages;
        }

        void CharacterInspect(string id)
        {
            var catalog = game.Service.Catalog;
            characterView = characterOwner;
            characterShown = characterActual;
            if (id != characterOwner.activePresetId)
            {
                characterView = characterOwner.Clone();
                characterView.activePresetId = id;
                characterShown = new CombatBuildFactory(catalog).Preview(characterView);
            }
            characterCursor = characterPage = 0;
            characterItems.Clear();
            characterSources.Clear();
            characterPreset = CombatBuildFactory.ActivePreset(characterView);
            var level = catalog.Level(characterView.level);
            characterSources.Add(($"等级  Lv.{level.level}", $"生命 {level.baseHp}   蓝量 {level.baseMp}   攻击 {level.baseAttack}"));
            var effects = new List<ModifierDefinition>();
            foreach (var slot in catalog.Config.equipmentSlots)
            {
                var item = CombatBuildFactory.Find(characterView, characterPreset.Get(slot.slot));
                if (item == null) continue;
                characterItems.Add(item.instanceId);
                var def = catalog.Item(item.itemId);
                var parts = new List<string>();
                foreach (var stat in def.baseStats ?? Array.Empty<StatModifierData>())
                {
                    string n = GearSigned(stat.value);
                    switch (stat.stat)
                    {
                        case "MaxHp": parts.Add("生命 " + n); break;
                        case "MaxMp": parts.Add("蓝量 " + n); break;
                        case "Attack": parts.Add("攻击 " + n); break;
                        case "Defense": parts.Add("减伤 " + n + "%"); break;
                    }
                }
                effects.Clear();
                bool reverse = CombatBuildFactory.AppendItem(characterView, catalog, def, effects);
                foreach (var m in effects) parts.Add(GearEffect(m).Replace("\n", ""));
                characterSources.Add((def.name + (reverse ? " · 反面" : ""), string.Join("   ", parts)));
                if (item.rank > 0)
                    characterSources.Add((def.name + $" · {item.rank} 阶", "升阶攻击 +" + catalog.AscensionAttack(characterView, item)));
                int forge = game.Service.EnhancementLevel(item);
                if (forge > 0)
                {
                    float bonus = 0;
                    for (int i = 0; i < forge; i++) bonus += catalog.Enhancement(i).attackBonus;
                    characterSources.Add(($"武器炉阶 +{forge}", "强化攻击 " + GearSigned(bonus)));
                }
            }
            effects.Clear();
            Refining.AddEffects(characterView, id, effects);
            foreach (var seal in Refining.Plans)
                if (seal.Equipped(characterPreset) && seal.Crafted(characterView))
                {
                    var effect = effects.First(m => m.id == "seal_" + seal.Node);
                    characterSources.Add((seal.Slot + " · " + seal.Name, GearEffect(effect).Replace("\n", "")));
                }
        }
    }
}
