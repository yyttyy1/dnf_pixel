// Test-only IMGUI port. The real partial draws and handles clicks; only the four HUD helpers are stand-ins.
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
        const int title = 31, small = 20, body = 23;
        int tab = 2, page;
        Campaign game;
        CombatConfig config;
        string action, save;
        readonly List<string> visible = new List<string>();
        readonly List<(int x,int y,int w,int h)> boxes = new List<(int,int,int,int)>();
        static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
        void Panel(int x,int y,int w,int h) { Check(x==48 && y==120 && w==1180 && h==480,"Panel"); }
        void Label(int x,int y,int w,string text,int style=body,int h=42)
        {
            visible.Add(text);
            Check(x>=48 && y>=120 && x+w<=1228 && y+h<=600, "Outside panel: " + text);
            Check(!boxes.Any(b => x<b.x+b.w && b.x<x+w && y<b.y+b.h && b.y<y+h), "Overlap: " + text);
            boxes.Add((x,y,w,h));
            double estimated = text.Sum(ch => ch > 127 ? 1.0 : ch == ' ' ? .32 : .62) * style;
            Check(estimated <= w-6, "Check width: " + text);
        }
        bool Button(int x,int y,int w,string text,bool selected=false)
        {
            Label(x,y,w,text,22,50);
            if (action == null || !text.StartsWith(action,StringComparison.Ordinal)) return false;
            action = null;
            return true;
        }
        void Render(string click=null)
        {
            Check(tab==2, "Outside workshop");
            visible.Clear(); boxes.Clear(); action = click;
            CraftGuide();
            Check(action==null,"Could not click: " + action + " on " + string.Join(" / ",visible));
            if (click != null && tab==2) Render();
        }
        void See(params string[] terms)
        {
            foreach (string term in terms)
                Check(visible.Any(s=>s.Contains(term)),"Missing: " + term + " on " + string.Join(" / ",visible));
        }
        void Fixture(Action<GameProfile> fill)
        {
            bool ok = game.Service.TryCommitAtomic(p=>{fill(p);return null;},out var issue);
            Check(ok,issue);
            Render();
        }
        static void Stock(GameProfile p,string item,int n) =>
            p.materials.Add(new MaterialStack { itemId = item, quantity = n });
        void LockedRetry(string verb)
        {
            var p = game.P;
            string request = craft.Request, before = ProfileCodec.Encode(p);
            byte[] disk = File.ReadAllBytes(save), backup = File.ReadAllBytes(save+".bak");
            using (File.Open(save+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
                Render("确认" + verb);
            See("重试" + verb);
            Check(game.Message.Contains("保存失败") && p == game.P && ProfileCodec.Encode(p) == before &&
                File.ReadAllBytes(save).SequenceEqual(disk) && File.ReadAllBytes(save+".bak").SequenceEqual(backup),"Rollback");
            Render("重试" + verb);
            Check(game.P.processedRequestIds.Count(x=>x==request)==1 && !p.processedRequestIds.Contains(request),"Same request");
            Check(ProfileCodec.Encode(new Campaign(config,save).P)==ProfileCodec.Encode(game.P),"Reload");
        }

        public static void Probe(string folder,string data)
        {
            var ui = new M4Game {
                save = Path.Combine(folder,"private-craft.json"),
                config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(data),new JsonSerializerOptions{IncludeFields=true})
            };
            ui.game = new Campaign(ui.config,ui.save);
            ui.Sources();
            ui.Make();
            ui.Ascend();
        }

        void Sources()
        {
            Render();
            See("暮铁矿石   0/2   还差 2", "灰纹木料   0/1   还差 1", "剩余首通保底 12", "首通保底 ×6", "Lv.3 图纸 · 未解锁");
            Render("灰纹木料");
            See("剩余首通保底 10", "C1-02", "C2-04");
            Render("断门锋");
            See("剩余首通保底 2 · 随机另计", "首通随机 ×1", "未抽选 · 非必得");
            Render("回响佩饰");
            See("C1-04 首通图纸 · 未领", "旧塔蜡印   0/1");
            Render("下一页"); Render("下一页"); Render("守晷耳坠");
            See("3/3", "C4-04", "C4-03 首通图纸 · 未领");
            Render("上一页"); Render("锻钢肩甲");
            See("轨铜   0/3", "Lv.30 图纸", "C2-03");
            Render("升阶"); See("请先制作 锻钢肩甲", "裂谷潮盐   0/4", "剩余首通保底 6");
            Render("分光"); See("先完成「截潮」", "月庭镜晶   0/4", "剩余首通保底 9");
            foreach (int i in Enumerable.Range(0,config.recipes.Length + config.ascensions.Length))
            {
                CraftOpen(i);
                foreach (var cost in craft.Costs)
                {
                    Check(cost.Sources.Any(),cost.Caption);
                    Render(cost.Caption);
                }
            }
            Fixture(p=>{
                foreach (var row in config.firstClears.Where(w=>w.nodeId.StartsWith("C1-")))
                {
                    p.claimedRewards.Add(row.rewardId);
                    if (row.nodeId=="C1-01" || row.nodeId=="C1-04") p.world.worldFlags.Add("clear:" + row.nodeId);
                }
            });
            Render("灰纹木料"); See("经验已领 · 补打可得", "已领 · 不再可得", "剩余首通保底 5");
            Render("断门锋"); See("机会已用 · 非必得", "剩余首通保底 1");
            Render("回响佩饰"); See("C1-04 首通图纸 · 已领", "已无可得来源");
            Console.WriteLine("PASS 14 recipes / 2 steps: all material sources, random vs guaranteed, backfill and exhaustion");
        }

        void Make()
        {
            Fixture(p=>{
                game.Service.AddExperience(p,int.MaxValue);
                Stock(p,"iron_ore",3); Stock(p,"ash_wood",2);
                p.inventory.Add(new ItemInstance{itemId="ashguard_mail",instanceId="fixture-mail"});
            });
            Render("灰铸胸甲"); See("可用0/3", "预留 3", "材料不足");
            Render("暮铁长剑");
            string before = ProfileCodec.Encode(game.P);
            Render("核对制作"); See("确认制作", "暮铁矿石 ×2", "灰纹木料 ×1");
            Render("取消"); Render("核对制作");
            page=0; Render(); // Same reset as Escape followed by re-entry.
            See("核对制作");
            Check(before==ProfileCodec.Encode(game.P) && craft.Request==null,"Canceled crafting");
            Render("核对制作"); LockedRetry("制作");
            See("此图纸仅能制作一次");
            Check(game.Service.MaterialCount("iron_ore")==1 && game.Service.MaterialCount("ash_wood")==1 &&
                game.P.inventory.Count(i=>i.itemId=="tempered_blade")==1,"Craft spend");
            Console.WriteLine("PASS reserved resources, cancellation, Escape, locked craft rollback + retry, one-time mark and reload");
        }

        void Ascend()
        {
            Fixture(p=>{
                Stock(p,"rift_salt",4); Stock(p,"moon_quartz",4);
                foreach (var node in new[]{"C3-03","C4-03"})
                {
                    p.world.worldFlags.Add("clear:" + node);
                    p.claimedRewards.Add(config.firstClears.Single(w=>w.nodeId==node).rewardId);
                }
                for (int i=1;i<=5;i++) p.inventory.Add(new ItemInstance {
                    itemId="rail_shoulders",instanceId="shoulder-"+i,enhancement=i==5 ? 2 : 0
                });
                p.presets[0].shoulder="shoulder-5"; p.presets[2].shoulder="shoulder-5";
                while (p.inventory.Count<p.inventoryCapacity) p.inventory.Add(new ItemInstance {
                    itemId="worn_sword",instanceId="fixture-"+p.inventory.Count
                });
            });
            Render("逐风战靴"); // Stock is short one wood, even before checking capacity.
            See("还差 1", "C1-02");
            Fixture(p=>p.materials.Single(m=>m.itemId=="ash_wood").quantity++);
            Render("逐风战靴"); See("背包已满");
            Render("升阶"); See("可选 5 件"); Render("选择装备");
            See("选择 #4", "当前未装备");
            string before = ProfileCodec.Encode(game.P);
            Render("选择 #4"); Render("取消"); Render("下一页");
            See("选择 #8", "当前已装备", "预设 C");
            Render("选择 #8"); See("确认升阶   #8", "强化 +2", "裂谷潮盐 ×4");
            Check(before==ProfileCodec.Encode(game.P),"Target selection changed profile");
            Check(game.Service.SwitchPreset("build_b").Ok,"Switch"); Render();
            Check(craft.Request==null && game.Service.MaterialCount("rift_salt")==4,"Stale target");
            Check(game.Service.SwitchPreset("build_a").Ok,"Switch back"); Render();
            Render("升阶"); Render("选择装备"); Render("下一页"); Render("选择 #8");
            LockedRetry("升阶");
            Check(game.P.inventory[7].rank==1 && game.Service.MaterialCount("rift_salt")==0,"First step");
            Render("分光"); Render("选择装备"); Render("选择 #8"); Render("确认升阶");
            var p = game.P;
            Check(p.inventory[7].rank==2 && p.inventory[7].enhancement==2 && p.inventory[7].instanceId=="shoulder-5" &&
                p.inventory.Count==p.inventoryCapacity && p.inventory.Count(i=>i.rank!=0)==1 &&
                p.presets.Count(t=>t.shoulder=="shoulder-5")==2 && game.Service.MaterialCount("moon_quartz")==0,"Final target");
            See("已升过此阶");
            Render("返回"); Check(tab==0 && page==0,"Return");
            Console.WriteLine("PASS full bag, 5 duplicate targets, #8 on page 2 shared A/C, stale review, locked rank rollback + retry, ranks 1/2");
        }
    }
}
