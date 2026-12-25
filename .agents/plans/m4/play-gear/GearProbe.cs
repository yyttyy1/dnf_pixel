// Harness only. verify.py supplies the installed Workshop() and gear partial, with no Unity dependency.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        CombatConfig config;
        Campaign game;
        int tab = 1, page;
        const int title = 31, small = 20, body = 23;
        public static HashSet<string> Samples = new HashSet<string>();
        readonly List<(int x,int y,int w,int h)> rects = new List<(int,int,int,int)>();
        readonly List<string> text = new List<string>();
        readonly List<string> buttons = new List<string>();
        string click;

        static void Check(bool condition, string why) { if (!condition) throw new Exception(why); }
        void Panel(int x,int y,int w,int h) {}
        void Label(int x,int y,int w,string value,int style = body,int h = 42)
        {
            text.Add(value);
            if (tab != 1) return;
            Check(x >= 48 && y >= 120 && x+w <= 1228 && y+h <= 600,"Bounds: " + value);
            Check(!rects.Any(r => r.x < x+w && x < r.x+r.w && r.y < y+h && y < r.y+r.h),"Overlap: " + value);
            rects.Add((x,y,w,h));
            Samples.Add($"{style}|{w-(style == 22 ? 16 : 8)}|{h}|{value}");
        }
        bool Button(int x,int y,int w,string value,bool selected = false)
        {
            buttons.Add(value);
            Label(x,y,w,value,22,50);
            if (click != value) return false;
            click = null;
            return true;
        }
        void Draw(string target = null)
        {
            click = target;
            buttons.Clear(); text.Clear(); rects.Clear();
            Workshop();
            Check(click == null,"No button: " + target);
            if (target != null && tab != 0) Draw();
        }
        void See(params string[] fragments)
        {
            var view = string.Join(" / ",text);
            foreach (string s in fragments) Check(view.Contains(s),"Missing " + s + ": " + view);
        }
        void Pick(string slot) => Draw(buttons.Single(x => x.StartsWith(slot + "   ")));
        void Unchanged(string file, Action browse)
        {
            string profile = ProfileCodec.Encode(game.P);
            string[] files = Directory.GetFiles(Path.GetDirectoryName(file)).OrderBy(s=>s).ToArray();
            var snapshots = files.Select(f => (f,data:File.ReadAllBytes(f),stamp:File.GetLastWriteTimeUtc(f))).ToArray();
            browse();
            Check(ProfileCodec.Encode(game.P)==profile,"Preview altered the profile");
            Check(Directory.GetFiles(Path.GetDirectoryName(file)).OrderBy(s=>s).SequenceEqual(files),"File set changed");
            foreach (var s in snapshots)
                Check(File.ReadAllBytes(s.f).SequenceEqual(s.data) && File.GetLastWriteTimeUtc(s.f)==s.stamp,"Wrote " + s.f);
        }

        public static void Run(string folder, string json)
        {
            var hud = new M4Game { config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json),
                new JsonSerializerOptions { IncludeFields = true }) };
            hud.Test(Path.Combine(folder,"save.json"));
        }

        void Test(string save)
        {
            Check(!File.Exists(save),"Not a fresh save");
            game = new Campaign(config,save);
            Unchanged(save,() => {
                Draw();
                See("装备  1/12","背包  1/24","武器","防具","首饰","特殊装备","当前  #1  旧制短剑","攻击 +2","暂无同槽装备");
                foreach (var slot in config.equipmentSlots) Pick(slot.name);
                See("耳环   Lv.80 开放","上衣   空位");
                Check(!buttons.Contains("卸下当前") && !buttons.Contains("装备候选"),"Empty actions");
                Draw("返回");
                Check(tab == 0 && page == 0,"Return failed");
            });
            tab = 2; Draw(); See("工坊","制作"); Draw("返回");
            tab = 1;
            Console.WriteLine("PASS fresh profile: 4 groups, 12 slots, empty/locked, return and original workshop");

            // Synthetic inventories, restricted to this test process. Real definitions, validation and storage.
            void Seed(Action<GameProfile> setup)
            {
                Check(game.Service.TryCommitAtomic(p=>{ setup(p); return null; },out string why),why);
            }
            ItemInstance Give(GameProfile p, string id)
            {
                var item = new ItemInstance { itemId = id, instanceId = $"item_{++p.itemSequence:D4}" };
                p.inventory.Add(item);
                return item;
            }
            Seed(p=> {
                foreach (var item in config.items.Where(i=>i.kind == "equipment" && i.id != "worn_sword")) Give(p,item.id);
                Give(p,"rail_shoulders");
            });
            Unchanged(save,()=> {
                Draw(); Pick("头肩"); See("暂不能装备：需要 Lv.10");
                Check(!buttons.Contains("装备候选"),"Allowed level-locked gear");
            });
            Seed(p=> {
                p.level = 90;
                p.experience = 0;
                foreach (var row in config.equipmentSlots)
                    if (!string.IsNullOrEmpty(row.unlock) && row.slot != "belt" && !p.unlockedFeatures.Contains(row.unlock))
                        p.unlockedFeatures.Add(row.unlock);
                p.world.worldFlags.AddRange(new[]{"clear:C3-03","clear:C4-03"});
                p.inventory[0].enhancement = 3;
                p.inventory.Last().rank = 2;
                foreach (var slot in config.equipmentSlots.Where(s=>s.slot != "belt"))
                    p.presets[0].Set(slot.slot,p.inventory.First(i=>game.Service.Catalog.Item(i.itemId).slot == slot.slot).instanceId);
            });
            Unchanged(save,()=> {
                Draw(); Pick("腰带"); See("腰带   未解锁","暂不能装备：腰带槽尚未解锁");
                Check(!buttons.Contains("装备候选"),"Allowed feature-locked gear");
            });
            Seed(p=>p.unlockedFeatures.Add("equipment.belt"));
            Check(File.Exists(save+".bak"),"Expected backup");
            Unchanged(save,()=> {
                Draw(); See("装备  11/12","背包  21/24");
                Draw("预设 A · 基础");
                foreach (var slot in config.equipmentSlots)
                {
                    Pick(slot.name);
                    var items = game.P.inventory.Where(i=>game.Service.Catalog.Item(i.itemId).slot==slot.slot);
                    string current = CombatBuildFactory.ActivePreset(game.P).Get(slot.slot);
                    var candidates = items.Where(i=>i.instanceId != current).ToArray();
                    Check(buttons.Contains("卸下当前") == !string.IsNullOrEmpty(current),"Unequip option");
                    Check(buttons.Contains("装备候选") == (candidates.Length>0),"Equip option");
                    foreach (var item in candidates)
                    {
                        See($"候选  #{game.P.inventory.IndexOf(item)+1}  {game.Service.Catalog.Item(item.itemId).name}");
                        if (candidates.Length>1) Draw("下一件");
                    }
                }
                Pick("武器"); See("强化 +3","攻击 +15","攻击 -12","普攻回蓝 +4");
                Draw("上一件"); See("断门锋","攻击 -3","精挡后破势 +75百分点");
                Draw("上一件"); See("追斩返还 +800ms");
                Pick("鞋"); See("蓝量 -10","生命 -15","受到伤害 +20百分点","技能冷却 -25百分点");
                Pick("项链"); See("生命 ≥ 70% 时","普攻回蓝 +6");
                Pick("头肩"); See("0 阶","攻击 +12");
                Draw("下一件"); See("候选  #21","2 阶","攻击 +62","攻击 +62   减伤 +3");
            });
            Console.WriteLine("PASS 20 definitions + duplicate, rank 2, enhancement +3, level/feature locks; preview unchanged in memory and save/backup bytes + times");
            Unchanged(save,()=> {
                using (new FileStream(save+".writer",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose))
                {
                    foreach (var command in new[]{"装备候选","卸下当前","预设 B · 备用"})
                    {
                        game.Message = "";
                        Draw(command);
                        Check(game.Message.StartsWith("原子结算未提交"),command + ": " + game.Message);
                        See("候选  #21","2 阶","攻击 +62");
                    }
                }
            });
            Draw("装备候选"); See("当前  #21","攻击 -62");
            Draw("卸下当前"); See("头肩   空位","候选  #21","攻击 +62");
            Draw("装备候选"); See("当前  #21");
            Pick("腰带"); Draw("装备候选"); See("装备  12/12");
            Pick("武器"); Draw("上一件"); Draw("装备候选"); See("武器   断门锋");
            Pick("项链"); Draw("下一件");
            // 75% weapon + 10% earring + 50% charm is capped at 100%: only +15 points remain.
            See("精挡后下次破势 +50%","精挡后破势 +15百分点");
            Check(game.Service.CreateBuild().perfectBlockBreakBonusPercent==85,"Before cap");
            Draw("装备候选");
            Check(game.Service.CreateBuild().perfectBlockBreakBonusPercent==100,"After cap");
            Draw("预设 B · 备用"); See("装备  1/12","武器   旧制短剑","项链   空位");
            Pick("武器"); Draw("卸下当前"); See("装备  0/12","候选  #1  旧制短剑");
            Draw("下一件"); Draw("装备候选"); See("武器   巡林人短刃");
            var reloaded = new ProgressionService(config,new ProfileStorage(save));
            Check(ProfileCodec.Encode(reloaded.Profile)==ProfileCodec.Encode(game.P),"Reload mismatch");
            Check(reloaded.Profile.activePresetId == "build_b" && reloaded.Profile.presets[0].shoulder == "item_0021" &&
                reloaded.Profile.presets[1].weapon == "item_0002" && string.IsNullOrEmpty(reloaded.Profile.presets[1].shoulder),"Presets mixed");
            Draw("预设 A · 基础"); See("装备  12/12","武器   断门锋","项链   守势徽记");
            Pick("头肩"); See("当前  #21","2 阶");
            Console.WriteLine("PASS write failures, equip/unequip, net effect cap 85 -> 100, both presets, reload");
        }
    }
}
