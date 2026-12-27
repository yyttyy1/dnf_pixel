using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A read-only guide. The chapter inventory is awarded by room, not per kill.
    internal sealed class CodexBook
    {
        internal sealed class Move
        {
            public readonly string Name, Path, DownPath, Tell, Answer;
            public readonly int WarningMs;

            public Move(string root, EnemyAttackDefinition attack, string tell, string answer,
                string suffix = "", string name = null, int warningMs = 0)
            {
                Name = name ?? attack.name;
                Path = root + suffix;
                if (attack.id == "gate_wall_charge") DownPath = root + "_extra";
                Tell = tell;
                Answer = answer;
                WarningMs = warningMs > 0 ? warningMs : (int)attack.warningMs;
            }
        }

        internal sealed class Habitat
        {
            public readonly string Name, Background, ClearFlag, RewardId, Grants, Extras;
            public readonly int Xp;

            public Habitat(CombatConfig config, ChapterRoomDefinition room)
            {
                Name = room.name;
                Background = BattleScenery.PathFor(room.nodeId, false, false);
                ClearFlag = "clear:" + room.nodeId;
                var reward = config.firstClears.First(r => r.nodeId == room.nodeId);
                RewardId = reward.rewardId;
                Xp = CampaignTables.Ledger.First(r => r.RewardId == RewardId).XP;
                string Item(string id) => config.items.First(i => i.id == id).name;
                string Unlock(string flag)
                {
                    var recipe = config.recipes.FirstOrDefault(r => r.unlockFlag == flag);
                    return recipe == null ? "升阶·" + config.ascensions.First(r => r.unlockFlag == flag).name
                        : "图纸·" + Item(recipe.outputItem);
                }
                Grants = string.Join("　", reward.grants.Select(g => Item(g.itemId) + (g.quantity == 1 ? "" : " ×" + g.quantity)));
                Extras = string.Join("　", reward.blueprints.Select(Unlock));
                if (reward.optionalPool != 0)
                {
                    var pool = config.dropTable.Where(d => d.room == reward.optionalPool && !d.guarantee);
                    Extras += (Extras == "" ? "" : "　") + "随机一件：" + string.Join(" / ", pool.Select(d => Item(d.entry)));
                }
            }

            public bool Cleared(GameProfile profile) => profile.world.worldFlags.Contains(ClearFlag);

            public string Status(GameProfile profile)
            {
                if (Cleared(profile)) return "首胜已结算";
                // C1: the shortcut grants the survey XP but does not count as a fought room.
                return profile.claimedRewards.Contains(RewardId) ? "勘察已领经验 · 可补打" : "首胜经验 +" + Xp;
            }
        }

        internal sealed class Entry
        {
            public readonly EnemyDefinition Enemy;
            public readonly string Role;
            public readonly Move[][] Phases;
            public readonly Habitat[] Places;

            public Entry(CombatConfig config, Habitat[] rooms, string id, string role)
            {
                Enemy = config.Enemy(id);
                Role = role;
                Places = rooms.Where((_, i) => config.chapterRooms[i].spawns.Any(s => s.enemyId == id)).ToArray();
                var root = EnemyPose.SheetPath(id);
                Move Skill(int index, string tell, string answer, string suffix = "", string name = null, int ms = 0)
                    => new Move(root, config.EnemyAttack(Enemy.attacks[index]), tell, answer, suffix, name, ms);
                Move[] Sequence(bool late)
                {
                    var phase = late ? "_p2" : "";
                    switch (id)
                    {
                        case "watcher_guard": return new[] {
                            Skill(0, "低头蓄力时锁定横线，起跑后不再转向。", "上下走出冲锋线。等它停稳再贴近，趁收招连打；破势也能截停。") };
                        case "stone_thrower": return new[] {
                            Skill(0, "举石就记下你的脚位。两只同时在场时，留意地上第二个落点。", "先迈出圆圈，再往它身边压。别沿原路折返吃到第二颗石头。") };
                        case "gatekeeper":
                            var rush = Skill(0, "身体前倾，瞄准同一条横线。", "上下错开后从侧面追斩；也可以用破势截住蓄力。", phase);
                            var slam = Skill(1, "抬臂砸向自己脚下，起手比分线冲撞更快。", "拉开身位或正面格挡。砸击有霸体，别把破势交在这里。", phase + "_slam");
                            return late ? new[] {
                                Skill(2, "金铃出现先引它对齐铃线，等冲锋锁定再上下闪。", "撞铃倒地 2.1 秒，追斩刷新，最多回 25 蓝。救点灯人仍需撞墙。", "_p2_wall"),
                                Skill(1, "引铃落空后，脚下出现纵向裂缝，守门人还会砸地。", "横移离开裂缝与锤圈，或在落锤时跳起，别只上下跑。", "_p2_slam", "追震", 960),
                                rush, slam } : new[] { rush, slam };
                        case "mine_shield": return new[] {
                            Skill(0, "车盾正面挡住普通攻击，冲撞期间也不会收盾。", "上下换轨绕背，或用破势正面打断。等它停车再打，盾就挡不住了。") };
                        case "mine_slinger": return new[] {
                            Skill(0, "抬斗时锁定落点。若和督工之间亮起护链，攻击它不会生效。", "走出落点，趁护链消失抢攻。也可引督工把铜栓砸断，一并震晕它。") };
                        case "mine_overseer": return late ? new[] {
                            Skill(0, "半血后每次落锤都紧接泄压，原先的空当消失。", "提前上下换轨，别在锤落后贪刀。破势打断起手可以阻止这一轮泄压。", phase),
                            Skill(0, "第一次泄压锁住你所在的轨道，之后内轨、外轨交替喷发。", "换轨保命；留在热轨起跳或迎面精挡，可反震 8% 生命并开炉 2.22 秒。", phase, "铜轨泄压", 960)
                        } : new[] {
                            Skill(0, "铜栓在高坡上轨或泵房下轨。站到栓旁，让督工的锤圈盖住它。", "锁定后上下闪开，让锤落地。断链震晕运石手，督工自损 6%，开炉 2.5 秒。") };
                        case "rift_siphon": return new[] {
                            Skill(0, "水圈以桩为中心，命中最多抽走 36 蓝，正面格挡无效。", "先出圈，再回头追击；也能趁蓄力用破势打断。"),
                            Skill(1, "潮眼的远桩覆盖更宽，最多抽走 48 蓝。", "东泄口走上岸，西泄口走下岸。干岸能避水，却挡不住守堤者。", "_flood") };
                        case "rift_warden": return new[] {
                            Skill(0, "举槌后沿固定横线突进。干岸不能挡槌。", "横线亮起就上下错位；两座汲能桩同时蓄力时，优先破势截槌。") };
                        case "rift_lockmaster":
                            var tide = Skill(1, "回流覆盖全场。沿拍浪时的朝向绕背，锁定时站在背后黄框。", "诱导反噬能追击 2.35 秒，最多回 24 蓝。赶不上就上干岸或用破势。", phase + "_reflux");
                            return late ? new[] {
                                Skill(0, "青闪改为飞扑，起跳前就选定落点。", "先离开落点，再顺势贴回司闸。下一招可能是追踪潮印。", phase, "锁点飞扑", 680),
                                Skill(1, "潮印跟着脚下走。先让圈盖住司闸，变红锁定后再撤。", "离圈诱发反噬，站在圈里则会挨打。留意随后交替的全场回流。", phase + "_reflux", "追踪潮印"), tide
                            } : new[] { Skill(0, "青闪起手极快，只拍身前一片水面，不吃打断。", "错开水花后保留破势，准备绕到背后迎接真正的回流。"), tide };
                        case "court_mirror": return new[] {
                            Skill(0, "镜面挡住正面伤害，蓄力时另一条线上会多出一道假影。", "看脚下落点，绕到真身背后；来不及时等映月落下，趁收招打正面。") };
                        case "court_scribe": return new[] {
                            Skill(0, "双笔落下立起镜墙，上下缺口交替。追斩也穿不过实体墙。", "破势打断书写，或把脚对准缺口再走。墙已成形时，用攻击打碎挡路的那段。") };
                        case "court_keeper":
                            var arc = Skill(0, "挥刃只扫前方半圆。半血前先挥刃，半血后最后挥刃。", "贴身绕背或完美格挡可破防。三招结束有 1.92 秒开核时间，留好连招。", phase);
                            var drain = Skill(1, "漏斗倒转时锁定脚位，受伤还会被抽蓝。", "用破势打断汲能可露核；也可以离开落点，或面对首领格挡。", phase + "_drain");
                            var seal = late ? Skill(2, "半血顺序反转。封墙起手留下金圈，落墙后 1.2 秒回刻。", "穿过亮口，站到对面青色表盘上逆转破防。来不及就先离开金圈。", "_p2_seal") :
                                Skill(2, "第三招封住两列，缺口以外会挡住移动。", "沿缺口靠近或打碎镜墙，趁三招后的开核时间集中攻击。", "_seal");
                            return late ? new[] { seal, drain, arc } : new[] { arc, drain, seal };
                        default: throw new ArgumentException(id);
                    }
                }
                Phases = Enemy.kind == "boss" ? new[] {Sequence(false), Sequence(true)} : new[] {Sequence(false)};
            }
        }

        public readonly Entry[] Entries;
        public readonly Habitat[][] Chapters;

        public CodexBook(CombatConfig config)
        {
            var rooms = config.chapterRooms.Select(room => new Habitat(config, room)).ToArray();
            Chapters = Enumerable.Range(1, 4).Select(i => rooms.Where(r => r.ClearFlag.StartsWith("clear:C" + i + "-", StringComparison.Ordinal)).ToArray()).ToArray();
            Entry Add(string id, string role) => new Entry(config, rooms, id, role);
            Entries = new[] {
                Add("watcher_guard", "锁线冲锋"), Add("stone_thrower", "定点投掷"), Add("gatekeeper", "首领 · 撞铃"),
                Add("mine_shield", "正面持盾"), Add("mine_slinger", "后排火力"), Add("mine_overseer", "首领 · 泄压"),
                Add("rift_siphon", "范围汲能"), Add("rift_warden", "突进截击"), Add("rift_lockmaster", "首领 · 引潮"),
                Add("court_mirror", "镜面诱敌"), Add("court_scribe", "双列封路"), Add("court_keeper", "首领 · 逆时")
            };
        }
    }
}
