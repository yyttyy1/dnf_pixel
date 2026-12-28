        // Included in the disposable M4Game probe only. Keep the normal 02 and 03
        // clear rewards. Repair on the last eligible turn, before the tower report.
        bool clockReady, clockInterrupted;
        int clockPressedAt = -1;

        bool ClockStep()
        {
            if (!gameClockTest) return false;
            if (phase == "ROUTE" && wins == 2 && game.P.world.landmarkChoice == "unselected")
            {
                Require(game.SiteMenu && game.ActiveSite == "gate" && !game.P.claimedRewards.Contains("c1_q03_tower_route"), "missed clock choice");
                int row = Enumerable.Range(0, game.SiteCount).Single(i => game.SiteRow(i).title.Contains("修复钟楼"));
                if (game.SiteIndex != row) { age = 0; Press(DownArrow); return true; }
                Go("CLOCK_REVIEW"); Press(Z); return true;
            }
            if (phase == "CLOCK_REVIEW")
            {
                Require(game.SiteMenu && game.ActiveSite == "clock" && game.SiteIndex == 0 && game.SiteRow(1).title.Contains("确认修复钟楼"), "missing clock confirmation");
                Go("CLOCK_ACCEPT"); Press(DownArrow); return true;
            }
            if (phase == "CLOCK_ACCEPT")
            {
                Require(game.SiteIndex == 1 && game.ActiveSite == "clock", "incorrect repair selection");
                QaPhoto("clock-repair"); Go("CLOCK_SAVED"); Press(Z); return true;
            }
            if (phase == "CLOCK_SAVED")
            {
                Require(game.Walking && game.P.world.landmarkChoice == "clock", "clock repair failed: " + game.Message);
                CheckSaved(); Go("GATE"); return true;
            }
            if (phase == "FIGHT" && clockReady && clockPressedAt < 0)
            {
                Require(game.ClockFight && game.First.BellAvailable, "bell already spent");
                clockPressedAt = Time.frameCount; Press(Z); return true;
            }
            return false;
        }

        void ClockHud()
        {
            if (!gameClockTest || game.Battle.EncounterId != "C1-04" || !game.Battle.RoomActive) return;
            Require(game.ClockFight, "wrong boss route");
            var boss = game.Battle.Enemies.FirstOrDefault(e => e.IsAlive && e.Definition.kind == "boss");
            if (boss == null) return;
            bool prompt = qaText.Any(t => t == "Z 敲钟");
            Require(prompt == (game.First.BellAvailable && (boss.IsWarning || boss.IsAttacking)), "wrong ring prompt");
            if (clockPressedAt < 0 && prompt && boss.IsWarning && boss.WarningProgress >= .48f)
            {
                clockReady = true;
                QaPhoto("clock-ready");
            }
            if (clockPressedAt >= 0 && Time.frameCount > clockPressedAt && !clockInterrupted)
            {
                if (game.First.BellAvailable && Time.frameCount <= clockPressedAt + 2) return;
                Require(!game.First.BellAvailable && !prompt && boss.State == EnemyState.Staggered &&
                        boss.CurrentAttack == null && boss.StateDurationMs == 1800f, "clock did not interrupt");
                clockInterrupted = true;
                Trace("QA_CLOCK_RING consumed=true stagger=1800");
                QaPhoto("clock-used");
            }
            if (clockInterrupted && retries == 0) Require(!game.First.BellAvailable && !prompt, "bell reused");
        }

        void ClockFinish()
        {
            if (gameClockTest) Require(clockInterrupted && wins == 3 && game.P.world.landmarkChoice == "clock", "clock run incomplete");
        }
