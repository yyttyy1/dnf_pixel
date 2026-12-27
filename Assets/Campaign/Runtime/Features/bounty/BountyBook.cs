using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // The order is the stable medal id. Each room requires defeating every spawn.
    // Only a committed clear is evidence: surveys, practice, deaths and retries never add counts.
    internal sealed class BountyBook
    {
        internal static readonly (string id, int goal, string title, string tip)[] Jobs = {
            ("watcher_guard", 1, "初踏山道", "山道入口  ·  侧身让过突刺，再回头追击。"),
            ("stone_thrower", 2, "碎石飞燕", "碎石坡  ·  两只抛石偶出手有先后，别停步。"),
            ("gatekeeper", 1, "叩钟问路", "旧门  ·  引冲锋撞铃，听到震响再跳。"),
            ("mine_shield", 2, "卸甲行者", "空车轨道、提斗台  ·  绕到盾后出手。"),
            ("mine_slinger", 2, "矿车追风", "提斗台、提升井  ·  越过盾卫，先清后排。"),
            ("mine_overseer", 1, "熄炉铁腕", "铜轨中枢  ·  引锤砸栓，跳过热浪再反击。"),
            ("rift_siphon", 2, "截流客", "潮尺滩、回流堤  ·  先拆桩，再追守堤者。"),
            ("rift_warden", 2, "踏浪无痕", "回流堤、潮眼  ·  重锤落空就是追击时机。"),
            ("rift_lockmaster", 1, "逆潮掌舵", "逆潮闸心  ·  将潮印引向司闸，锁红就走。"),
            ("court_mirror", 2, "镜外之影", "月晷外廊、复写天井  ·  错身绕到镜后。"),
            ("court_scribe", 2, "断章人", "复写天井、连镜回廊  ·  抢在落笔前破势。"),
            ("court_keeper", 1, "守夜人", "晷心深庭  ·  认清封线，等开核集中出手。")
        };

        readonly CombatConfig config;
        readonly string path;
        readonly HashSet<string> cleared = new HashSet<string>();
        readonly int[] kills = new int[Jobs.Length];
        // Low 12 bits: collected medals. Bits 12..15: boss gilt edges. Bits 16..19: equipped index + 1.
        int record, giltPending;
        CombatEnemy[] wave;
        int defeatedBoss = -1;
        internal string Message { get; private set; }
        // A main-save rollback can predate this sidecar. Keep the file intact but only
        // expose awards backed by the current character's clears and a committed record.
        internal int Worn
        {
            get
            {
                int index = (record >> 16) - 1;
                return index >= 0 && Ready(index) ? index : -1;
            }
        }
        internal bool Claimed(int i) => Ready(i) && (record & 1 << i) != 0;
        internal bool Gilt(int chapter) => (record & 1 << (12 + chapter)) != 0 &&
            cleared.Contains("C" + (chapter + 1) + "-04");
        internal int Kills(int i) => kills[i];
        internal bool Ready(int i) => kills[i] >= Jobs[i].goal;
        internal bool NeedsSave => giltPending != 0;

        internal BountyBook(CombatConfig config, string savePath, GameProfile profile)
        {
            this.config = config;
            path = savePath + ".bounties";
            try { record = Load(out _); }
            catch (IOException) { Message = "奖章册暂时无法读取，请关闭占用后重试。"; }
            catch (UnauthorizedAccessException) { Message = "无法打开奖章册，请检查目录权限。"; }
            Reconcile(profile);
        }

        internal void Reconcile(GameProfile profile)
        {
            foreach (var room in config.chapterRooms)
            {
                if (cleared.Contains(room.nodeId) || !profile.world.worldFlags.Contains("clear:" + room.nodeId)) continue;
                cleared.Add(room.nodeId);
                foreach (var spawn in room.spawns)
                {
                    int index = Index(spawn.enemyId);
                    if (index >= 0) kills[index]++;
                }
            }
        }

        static int Index(string enemy)
        {
            for (int i = 0; i < Jobs.Length; i++) if (Jobs[i].id == enemy) return i;
            return -1;
        }

        // RetryRoom rebuilds Enemies even when it keeps the same BattleSimulation instance.
        internal void Observe(CombatEvent e, BattleSimulation battle, GameProfile profile)
        {
            if (wave != battle.Enemies)
            {
                wave = battle.Enemies;
                defeatedBoss = -1;
            }
            if (e.Type == CombatEventType.Defeated) { defeatedBoss = -1; return; }
            if (e.Type == CombatEventType.EnemyDied && e.SourceId == "player")
            {
                foreach (var enemy in wave)
                {
                    if (enemy.IsAlive || enemy.InstanceId != e.TargetId) continue;
                    int index = Index(enemy.Definition.id);
                    if (index >= 0 && index % 3 == 2) defeatedBoss = index / 3;
                }
                return;
            }
            if (e.Type != CombatEventType.RoomCleared || e.Detail != battle.EncounterId ||
                battle.Phase != BattlePhase.RoomCleared) return;
            // If settlement is blocked, defer the optional distinction until the main save confirms.
            if (defeatedBoss >= 0 && e.Detail == "C" + (defeatedBoss + 1) + "-04" &&
                battle.Hp >= battle.MaxHp * .75f && !Gilt(defeatedBoss))
                giltPending |= 1 << (12 + defeatedBoss);
            Reconcile(profile);
            if (NeedsSave && cleared.Contains(e.Detail)) Save(-1);
        }

        // A click collects one medal or toggles its title. -1 retries a pending gold edge only.
        internal bool Save(int index)
        {
            if (index < -1 || index >= Jobs.Length || (index >= 0 && !Ready(index))) return false;
            int confirmed = 0;
            for (int c = 0; c < 4; c++)
                if ((giltPending & (1 << (12 + c))) != 0 && cleared.Contains("C" + (c + 1) + "-04"))
                    confirmed |= 1 << (12 + c);
            if (index < 0 && confirmed == 0) return false;
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                using (var guard = new FileStream(path + ".lock", FileMode.OpenOrCreate, FileAccess.Write,
                    FileShare.None, 1, FileOptions.DeleteOnClose))
                {
                    int current = Load(out bool damaged);
                    if (current != record)
                    {
                        record = current;
                        Message = "已同步另一窗口的奖章，请重新选择。";
                        return false;
                    }
                    int next = current | confirmed;
                    string notice = "首领挑战达成，奖章已镀金。";
                    if (index >= 0)
                    {
                        int worn = Worn == index ? 0 : index + 1;
                        next = (next & 0xffff) | 1 << index | worn << 16;
                        notice = worn == 0 ? "已卸下称号。" : (Claimed(index) ? "已佩戴" : "已领章并佩戴") + "「" + Jobs[index].title + "」。";
                    }
                    Write(next, damaged);
                    record = next;
                    giltPending &= ~confirmed;
                    Message = notice;
                    return true;
                }
            }
            catch (IOException) { Message = "奖章未保存。请检查文件占用或磁盘空间后重试。"; }
            catch (UnauthorizedAccessException) { Message = "奖章未保存。请检查目录权限后重试。"; }
            return false;
        }

        int Load(out bool damaged)
        {
            damaged = false;
            if (File.Exists(path))
            {
                if (Read(path, out int main)) return main;
                damaged = true;
            }
            if (File.Exists(path + ".bak") && Read(path + ".bak", out int backup))
            {
                Message = "已读取上一次可用奖章册。";
                return backup;
            }
            if (damaged) Message = "原奖章册损坏，按通关记录补领时将保留原件。";
            return 0;
        }

        const int Magic = 0x314e5442;
        static bool Read(string file, out int value)
        {
            value = 0;
            using (var reader = new BinaryReader(File.OpenRead(file)))
            {
                if (reader.BaseStream.Length != 12 || reader.ReadInt32() != Magic) return false;
                value = reader.ReadInt32();
                int worn = value >> 16;
                return reader.ReadInt32() == ~value && worn >= 0 && worn <= Jobs.Length &&
                    (worn == 0 || (value & 1 << (worn - 1)) != 0);
            }
        }

        void Write(int next, bool damaged)
        {
            string temp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                using (var stream = File.Open(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                using (var writer = new BinaryWriter(stream))
                {
                    writer.Write(Magic); writer.Write(next); writer.Write(~next);
                    writer.Flush(); stream.Flush(true);
                }
                if (!Read(temp, out int check) || check != next) throw new IOException();
                if (File.Exists(path)) File.Replace(temp, path, damaged ? temp + ".damaged" : path + ".bak");
                else File.Move(temp, path);
            }
            finally { try { File.Delete(temp); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
        }
    }
}
