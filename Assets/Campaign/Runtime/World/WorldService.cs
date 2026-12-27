using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.World
{
    public enum WorldCode
    {
        Ok,
        DuplicateRequest,
        NotFound,
        AlreadyResolved,
        ChoiceLocked,
        MaterialsInsufficient,
        RouteLocked,
        SaveFailed
    }

    public sealed class WorldResult
    {
        public bool Ok;
        public WorldCode Code;
        public string Message;
    }

    public sealed class RepairPreview
    {
        public bool CanConfirm;
        public string Title, Cost, Consequence, Reason;
    }

    // 世界规则只依赖物品/标记/路线，不依赖 Unity 场景对象。
    public sealed class WorldService
    {
        public const string KeyMaterial = "bell_cord";
        public const string HiddenEventId = "hidden.lamplighter";
        private readonly ProgressionService progression;

        public WorldService(ProgressionService progression)
        {
            this.progression = progression ?? throw new ArgumentNullException(nameof(progression));
        }

        internal ProgressionService Progression => progression;
        public GameProfile Profile => progression.Profile;
        public WorldState State => progression.Profile.world;
        public WorldAreaDefinition[] Areas => progression.Catalog.Config.worldAreas ??
                                              Array.Empty<WorldAreaDefinition>();
        public WorldInteractableDefinition[] Interactables =>
            progression.Catalog.Config.worldInteractables ?? Array.Empty<WorldInteractableDefinition>();
        public WorldRouteDefinition[] Routes => progression.Catalog.Config.worldRoutes ??
                                                Array.Empty<WorldRouteDefinition>();

        public WorldAreaDefinition Area(string id)
        {
            foreach (var row in Areas) if (row.id == id) return row;
            throw new ArgumentException("Unknown world area: " + id);
        }

        public WorldInteractableDefinition Interactable(string id)
        {
            foreach (var row in Interactables) if (row.id == id) return row;
            throw new ArgumentException("Unknown world interactable: " + id);
        }

        public WorldRouteDefinition Route(string id)
        {
            foreach (var row in Routes) if (row.id == id) return row;
            throw new ArgumentException("Unknown world route: " + id);
        }

        public int MaterialCount(string itemId) => progression.MaterialCount(itemId);

        public string Facility(string id)
        {
            foreach (var row in State.facilities) if (row.id == id) return row.state;
            return "";
        }

        public bool HasFlag(string flag) =>
            !string.IsNullOrEmpty(flag) && State.worldFlags.Contains(flag);

        public bool HasEvent(string id) => State.discoveredEvents.Contains(id);

        public string RequirementText(WorldInteractableDefinition row)
        {
            if (row.requirementKind == "item")
            {
                int have = MaterialCount(row.requirementValue);
                string name = ItemName(row.requirementValue);
                return $"{name} {have}/{row.requirementAmount}";
            }
            if (row.requirementKind == "level") return $"需要 Lv.{row.requirementAmount}";
            if (row.requirementKind == "flag")
                return HasFlag(row.requirementFlag) ? "条件已满足" : "条件尚未满足";
            return "";
        }

        public bool CanUse(WorldInteractableDefinition row, out string reason)
        {
            if (row.requirementKind == "none") { reason = ""; return true; }
            if (row.requirementKind == "item")
            {
                if (MaterialCount(row.requirementValue) >= row.requirementAmount)
                {
                    reason = "";
                    return true;
                }
                reason = $"材料不足：需要{ItemName(row.requirementValue)}×{row.requirementAmount}";
                return false;
            }
            if (row.requirementKind == "level")
            {
                if (Profile.level >= row.requirementAmount) { reason = ""; return true; }
                reason = $"需要 Lv.{row.requirementAmount}";
                return false;
            }
            if (row.requirementKind == "flag")
            {
                if (HasFlag(row.requirementFlag)) { reason = ""; return true; }
                reason = "尚未满足使用条件";
                return false;
            }
            reason = "未知需求";
            return false;
        }

        public RepairPreview PreviewRepair(string interactableId)
        {
            WorldInteractableDefinition row;
            try { row = Interactable(interactableId); }
            catch { return new RepairPreview { CanConfirm = false, Reason = "地标不存在" }; }
            if (row.kind != "repair")
                return new RepairPreview { CanConfirm = false, Reason = "这不是可修复地标" };
            string reason = "";
            bool can = State.landmarkChoice == "unselected" && CanUse(row, out reason);
            if (State.landmarkChoice != "unselected")
            {
                reason = State.landmarkChoice == row.outcomeValue
                    ? "已经修通" : "本局关键材料已经用于另一处，无法再修这里";
            }
            return new RepairPreview {
                CanConfirm = can,
                Title = row.name,
                Cost = $"消耗：{ItemName(row.requirementValue)}×{row.requirementAmount}",
                Consequence = row.description,
                Reason = reason ?? "",
            };
        }

        public WorldResult Repair(string interactableId, string requestId)
        {
            if (string.IsNullOrEmpty(requestId))
                return Result(WorldCode.NotFound, "修复请求缺少请求号");
            WorldInteractableDefinition row;
            try { row = Interactable(interactableId); }
            catch { return Result(WorldCode.NotFound, "修复地标不存在"); }
            if (row.kind != "repair") return Result(WorldCode.NotFound, "这不是可修复地标");
            if (Processed(requestId)) return Result(WorldCode.DuplicateRequest, "重复修复请求已忽略");
            if (State.landmarkChoice != "unselected")
                return Result(WorldCode.ChoiceLocked, "本局已经选择另一条修复路线");
            if (MaterialCount(row.requirementValue) < row.requirementAmount)
                return Result(WorldCode.MaterialsInsufficient, "关键材料不足，未扣除任何资源");

            string failure = null;
            bool saved = progression.TryCommitAtomic(candidate => {
                var world = candidate.world;
                if (Processed(candidate, requestId)) { failure = "duplicate"; return "duplicate"; }
                if (world.landmarkChoice != "unselected") { failure = "choice"; return "choice"; }
                if (Count(candidate, row.requirementValue) < row.requirementAmount)
                { failure = "materials"; return "materials"; }
                Consume(candidate, row.requirementValue, row.requirementAmount);
                world.landmarkChoice = row.outcomeValue;
                AddUnique(world.worldFlags, row.outcomeFlag);
                world.questStage = "route." + row.outcomeValue;
                foreach (var route in Routes)
                {
                    if (route.requiredChoice != row.outcomeValue) continue;
                    AddUnique(world.openedRoutes, route.id);
                    AddUnique(world.teleports, "teleport." + route.area);
                    SetFacility(world, "route." + route.id, "open");
                }
                SetFacility(world, "town.bridge", row.outcomeValue == "bridge" ? "repaired" : "broken");
                SetFacility(world, "town.clock", row.outcomeValue == "clock" ? "ringing" : "stopped");
                AddRequest(candidate, requestId);
                return null;
            }, out string message);
            if (!saved)
            {
                if (failure == "duplicate")
                    return Result(WorldCode.DuplicateRequest, "重复修复请求已忽略");
                if (failure == "choice")
                    return Result(WorldCode.ChoiceLocked, "本局已经选择另一条修复路线");
                if (failure == "materials")
                    return Result(WorldCode.MaterialsInsufficient, "关键材料不足，未扣除任何资源");
                return Result(WorldCode.SaveFailed, message);
            }
            return Result(WorldCode.Ok, row.successText);
        }

        public WorldResult RestAtInn(string requestId)
        {
            if (string.IsNullOrEmpty(requestId)) return Result(WorldCode.NotFound, "休整请求缺少请求号");
            if (Processed(requestId)) return Result(WorldCode.DuplicateRequest, "重复休整请求已忽略");
            string failure = null;
            bool saved = progression.TryCommitAtomic(candidate => {
                if (Processed(candidate, requestId)) { failure = "duplicate"; return "duplicate"; }
                SetFacility(candidate.world, "town.inn", "open");
                AddUnique(candidate.world.worldFlags, "town.rested.full");
                candidate.world.questStage = "rested";
                AddRequest(candidate, requestId);
                return null;
            }, out string message);
            if (!saved)
                return Result(failure == "duplicate" ? WorldCode.DuplicateRequest : WorldCode.SaveFailed,
                    failure == "duplicate" ? "重复休整请求已忽略" : message);
            return Result(WorldCode.Ok, "旅店药炉重新营业：生命与 MP 已恢复到满值；下一次战斗从安全状态开始。");
        }

        public WorldResult DiscoverHiddenEvent(string requestId)
        {
            lock (progression)
                return progression.ChapterActive ? Result(WorldCode.RouteLocked, "救援须由章节战斗确认") :
                    DiscoverLegacyEvent(requestId);
        }

        private WorldResult DiscoverLegacyEvent(string requestId)
        {
            if (string.IsNullOrEmpty(requestId)) return Result(WorldCode.NotFound, "事件请求缺少请求号");
            if (State.landmarkChoice == "unselected")
                return Result(WorldCode.RouteLocked, "尚未进入可发现该事件的守门人路线");
            if (HasEvent(HiddenEventId)) return Result(WorldCode.AlreadyResolved, "点灯人已经被救出");
            if (Processed(requestId)) return Result(WorldCode.DuplicateRequest, "重复事件请求已忽略");
            string failure = null;
            bool saved = progression.TryCommitAtomic(candidate => {
                if (candidate.world.discoveredEvents.Contains(HiddenEventId))
                { failure = "resolved"; return "resolved"; }
                if (Processed(candidate, requestId)) { failure = "duplicate"; return "duplicate"; }
                AddUnique(candidate.world.discoveredEvents, HiddenEventId);
                AddUnique(candidate.world.claimedWorldRewards, "event:" + HiddenEventId);
                AddUnique(candidate.world.worldFlags, "event.lamplighter.rescued");
                SetFacility(candidate.world, "town.lamp", "all_lit");
                SetFacility(candidate.world, "town.lamplighter", "rescued");
                candidate.world.questStage = "hidden.lamplighter";
                AddRequest(candidate, requestId);
                return null;
            }, out string message);
            if (!saved)
            {
                if (failure == "resolved")
                    return Result(WorldCode.AlreadyResolved, "点灯人已经被救出");
                return Result(failure == "duplicate" ? WorldCode.DuplicateRequest : WorldCode.SaveFailed,
                    failure == "duplicate" ? "重复事件请求已忽略" : message);
            }
            return Result(WorldCode.Ok, "裂墙后传来应答：守门人撞开缺口，点灯人获救；暮铃镇整条街的灯都亮了。");
        }

        public WorldResult CompleteRoute(string routeId, string requestId, bool rescued)
        {
            lock (progression)
                return progression.ChapterActive ? Result(WorldCode.RouteLocked, "路线须由章节战斗确认") :
                    CompleteLegacyRoute(routeId, requestId, rescued);
        }

        private WorldResult CompleteLegacyRoute(string routeId, string requestId, bool rescued)
        {
            if (string.IsNullOrEmpty(requestId)) return Result(WorldCode.NotFound, "路线结算缺少请求号");
            if (Processed(requestId)) return Result(WorldCode.DuplicateRequest, "重复路线结算已忽略");
            string claim = "route:" + routeId;
            if (State.claimedWorldRewards.Contains(claim))
                return Result(WorldCode.AlreadyResolved, "这条路线已经完成");
            WorldRouteDefinition route;
            try { route = Route(routeId); }
            catch { return Result(WorldCode.NotFound, "路线不存在"); }
            string routeReason;
            if (!CanUseRoute(route, out routeReason))
                return Result(WorldCode.RouteLocked, routeReason);
            string failure = null;
            bool saved = progression.TryCommitAtomic(candidate => {
                if (Processed(candidate, requestId)) { failure = "duplicate"; return "duplicate"; }
                if (candidate.world.claimedWorldRewards.Contains(claim))
                { failure = "resolved"; return "resolved"; }
                AddUnique(candidate.world.claimedWorldRewards, claim);
                AddUnique(candidate.world.worldFlags, "route." + routeId + ".cleared");
                AddUnique(candidate.world.teleports, "teleport." + route.area);
                if (rescued || candidate.world.discoveredEvents.Contains(HiddenEventId))
                {
                    SetFacility(candidate.world, "town.lamp", "all_lit");
                    SetFacility(candidate.world, "town.lamplighter", "rescued");
                }
                else SetFacility(candidate.world, "town.lamp.gate", "lit");
                candidate.world.questStage = rescued ? "hidden.lamplighter" : "route.cleared";
                AddRequest(candidate, requestId);
                return null;
            }, out string message);
            if (!saved)
            {
                if (failure == "resolved")
                    return Result(WorldCode.AlreadyResolved, "这条路线已经完成");
                return Result(failure == "duplicate" ? WorldCode.DuplicateRequest : WorldCode.SaveFailed,
                    failure == "duplicate" ? "重复路线结算已忽略" : message);
            }
            return Result(WorldCode.Ok, route.successText);
        }

        public bool CanUseRoute(WorldRouteDefinition route, out string reason)
        {
            if (!string.IsNullOrEmpty(route.requiredChoice) &&
                State.landmarkChoice != route.requiredChoice)
            {
                reason = route.requiredChoice == "bridge" ? "需要先修通断桥" : "需要先修通钟楼";
                return false;
            }
            if (!string.IsNullOrEmpty(route.requiredFlag) && !HasFlag(route.requiredFlag))
            {
                reason = "路线尚未开放";
                return false;
            }
            if (!string.IsNullOrEmpty(route.entryFlag) && !HasFlag(route.entryFlag))
            {
                reason = "尚未走到这条路线";
                return false;
            }
            if (route.mode == "standard")
            {
                if (!progression.CanEnterLayer(route.layer, out reason)) return false;
            }
            reason = "";
            return true;
        }

        public List<WorldRouteDefinition> AvailableRoutes()
        {
            var result = new List<WorldRouteDefinition>();
            foreach (var route in Routes)
            {
                string ignored;
                if (CanUseRoute(route, out ignored)) result.Add(route);
            }
            return result;
        }

        public string ItemName(string id)
        {
            try { return progression.Catalog.Item(id).name; }
            catch { return id; }
        }

        private static WorldResult Result(WorldCode code, string message) =>
            new WorldResult { Ok = code == WorldCode.Ok, Code = code, Message = message };

        private bool Processed(string requestId) =>
            !string.IsNullOrEmpty(requestId) && ProcessedCurrent(requestId);

        private bool ProcessedCurrent(string requestId)
        {
            foreach (var value in progression.Profile.processedRequestIds)
                if (value == requestId) return true;
            return false;
        }

        private static bool Processed(GameProfile profile, string requestId) =>
            !string.IsNullOrEmpty(requestId) && profile.processedRequestIds.Contains(requestId);

        private static void AddRequest(GameProfile profile, string requestId)
        {
            profile.processedRequestIds.Add(requestId);
            while (profile.processedRequestIds.Count > 128) profile.processedRequestIds.RemoveAt(0);
        }

        private static int Count(GameProfile profile, string itemId)
        {
            foreach (var stack in profile.materials) if (stack.itemId == itemId) return stack.quantity;
            return 0;
        }

        private static void Consume(GameProfile profile, string itemId, int amount)
        {
            foreach (var stack in profile.materials)
            {
                if (stack.itemId != itemId) continue;
                stack.quantity -= amount;
                if (stack.quantity <= 0) profile.materials.Remove(stack);
                return;
            }
            throw new InvalidOperationException("Material stack is missing");
        }

        private static void AddUnique(List<string> values, string value)
        {
            if (!string.IsNullOrEmpty(value) && !values.Contains(value)) values.Add(value);
        }

        private static void SetFacility(WorldState world, string id, string state)
        {
            foreach (var row in world.facilities)
                if (row.id == id) { row.state = state; return; }
            world.facilities.Add(new FacilityState { id = id, state = state });
        }
    }

    public sealed class TownObstacle
    {
        public float minX, maxX, minY, maxY;
    }

    public sealed class TownWalkController
    {
        private readonly List<TownObstacle> obstacles = new List<TownObstacle>();
        public float X { get; private set; }
        public float Y { get; private set; }
        public int Facing { get; private set; } = 1;

        public TownWalkController(WorldAreaDefinition area)
        {
            X = area.entryX;
            Y = area.entryY;
        }

        public void Reset(WorldAreaDefinition area)
        {
            X = area.entryX;
            Y = area.entryY;
            Facing = 1;
        }

        public void Place(float x, float y)
        {
            X = x;
            Y = y;
        }

        public void Tick(int horizontal, int depth, float deltaMs, bool inputBlocked)
        {
            if (inputBlocked) return;
            if (horizontal != 0) Facing = horizontal;
            // 单帧位移封顶，切回窗口或卡顿不会让脚底一步穿过桥口、墙或建筑边界。
            float distance = Math.Max(0, Math.Min(deltaMs, 50f)) / 1000f * 112f;
            float nextX = Math.Max(28, Math.Min(612, X + horizontal * distance));
            float nextY = Math.Max(34, Math.Min(326, Y + depth * distance * .68f));
            if (!Blocked(nextX, Y)) X = nextX;
            if (!Blocked(X, nextY)) Y = nextY;
        }

        public void SetObstacles(IEnumerable<TownObstacle> items)
        {
            obstacles.Clear();
            if (items != null) obstacles.AddRange(items);
        }

        private bool Blocked(float x, float y)
        {
            const float radius = 7f;
            foreach (var row in obstacles)
                if (x + radius > row.minX && x - radius < row.maxX &&
                    y + radius > row.minY && y - radius < row.maxY) return true;
            return false;
        }
    }
}
