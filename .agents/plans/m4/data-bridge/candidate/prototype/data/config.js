// 此文件由 Tools/export-config.mjs 从 Config/*.csv 自动生成，请勿手改。
window.GAME_CONFIG = {
  "animations": {
    "idle": {
      "frames": [
        "swordsman_idle_0",
        "swordsman_idle_1",
        "swordsman_idle_2",
        "swordsman_idle_3"
      ],
      "frameMs": 200,
      "loop": true
    },
    "walk": {
      "frames": [
        "swordsman_walk_0",
        "swordsman_walk_1",
        "swordsman_walk_2",
        "swordsman_walk_3"
      ],
      "frameMs": 110,
      "loop": true
    },
    "atk_windup": {
      "frames": [
        "swordsman_atk_windup"
      ],
      "frameMs": 200,
      "loop": false
    },
    "atk_strike": {
      "frames": [
        "swordsman_atk_strike"
      ],
      "frameMs": 140,
      "loop": false
    },
    "atk_recovery": {
      "frames": [
        "swordsman_atk_recovery"
      ],
      "frameMs": 180,
      "loop": false
    },
    "chase_dash": {
      "frames": [
        "swordsman_chase_dash"
      ],
      "frameMs": 90,
      "loop": false
    },
    "chase_strike": {
      "frames": [
        "swordsman_chase_strike"
      ],
      "frameMs": 110,
      "loop": false
    },
    "chase_recovery": {
      "frames": [
        "swordsman_chase_recovery"
      ],
      "frameMs": 180,
      "loop": false
    },
    "break_windup": {
      "frames": [
        "swordsman_break_windup"
      ],
      "frameMs": 280,
      "loop": false
    },
    "break_strike": {
      "frames": [
        "swordsman_break_strike"
      ],
      "frameMs": 140,
      "loop": false
    },
    "break_recovery": {
      "frames": [
        "swordsman_break_recovery"
      ],
      "frameMs": 180,
      "loop": false
    },
    "guard_perfect": {
      "frames": [
        "swordsman_guard_perfect"
      ],
      "frameMs": 150,
      "loop": false
    },
    "guard_hold": {
      "frames": [
        "swordsman_guard_hold"
      ],
      "frameMs": 160,
      "loop": false
    },
    "guard_recovery": {
      "frames": [
        "swordsman_guard_recovery"
      ],
      "frameMs": 100,
      "loop": false
    },
    "whirlwind_windup": {
      "frames": [
        "swordsman_whirlwind_windup"
      ],
      "frameMs": 150,
      "loop": false
    },
    "whirlwind_sweep": {
      "frames": [
        "swordsman_whirlwind_sweep"
      ],
      "frameMs": 300,
      "loop": false
    },
    "whirlwind_recovery": {
      "frames": [
        "swordsman_whirlwind_recovery"
      ],
      "frameMs": 170,
      "loop": false
    },
    "parry_draw": {
      "frames": [
        "swordsman_parry_draw"
      ],
      "frameMs": 70,
      "loop": false
    },
    "parry_riposte": {
      "frames": [
        "swordsman_parry_riposte"
      ],
      "frameMs": 100,
      "loop": false
    },
    "parry_recovery": {
      "frames": [
        "swordsman_parry_recovery"
      ],
      "frameMs": 130,
      "loop": false
    },
    "skyfall_windup": {
      "frames": [
        "swordsman_skyfall_windup"
      ],
      "frameMs": 360,
      "loop": false
    },
    "skyfall_strike": {
      "frames": [
        "swordsman_skyfall_strike"
      ],
      "frameMs": 160,
      "loop": false
    },
    "skyfall_recovery": {
      "frames": [
        "swordsman_skyfall_recovery"
      ],
      "frameMs": 240,
      "loop": false
    },
    "edge_storm_windup": {
      "frames": [
        "swordsman_edge_storm_windup"
      ],
      "frameMs": 220,
      "loop": false
    },
    "edge_storm_wave": {
      "frames": [
        "swordsman_edge_storm_wave"
      ],
      "frameMs": 400,
      "loop": false
    },
    "edge_storm_recovery": {
      "frames": [
        "swordsman_edge_storm_recovery"
      ],
      "frameMs": 240,
      "loop": false
    }
  },
  "skills": {
    "swordsman_basic_attack": {
      "meta": {
        "id": "swordsman_basic_attack",
        "name": "普通攻击",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 0,
        "cooldown": 0.35,
        "charges": 1
      },
      "cast": {
        "target": "direction",
        "facing": "cursor",
        "moveAllowed": false,
        "interruptible": false,
        "guard": false
      },
      "segments": [
        {
          "id": "windup",
          "anim": "atk_windup",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "strike",
          "anim": "atk_strike",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.35,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                72,
                52
              ],
              "offset": [
                40,
                -30
              ],
              "damage": 12,
              "hitstopMs": 70
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "atk_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0.12
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_chase": {
      "meta": {
        "id": "swordsman_chase",
        "name": "追斩",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 20,
        "cooldown": 4,
        "charges": 1
      },
      "cast": {
        "target": "direction",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "dash",
          "anim": "chase_dash",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "strike",
          "anim": "chase_strike",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.35,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                80,
                52
              ],
              "offset": [
                44,
                -29
              ],
              "damage": 18,
              "hitstopMs": 55
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "chase_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_break": {
      "meta": {
        "id": "swordsman_break",
        "name": "破势",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 25,
        "cooldown": 8,
        "charges": 1
      },
      "cast": {
        "target": "direction",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "windup",
          "anim": "break_windup",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "strike",
          "anim": "break_strike",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.45,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                84,
                58
              ],
              "offset": [
                42,
                -30
              ],
              "damage": 20,
              "hitstopMs": 90
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "break_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_guard": {
      "meta": {
        "id": "swordsman_guard",
        "name": "回风守",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 0,
        "cooldown": 5,
        "charges": 1
      },
      "cast": {
        "target": "self",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "perfect",
          "anim": "guard_perfect",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "guard",
          "anim": "guard_hold",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "guard_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_whirlwind": {
      "meta": {
        "id": "swordsman_whirlwind",
        "name": "旋风",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 32,
        "cooldown": 6,
        "charges": 1
      },
      "cast": {
        "target": "self",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "windup",
          "anim": "whirlwind_windup",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "sweep",
          "anim": "whirlwind_sweep",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.2,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                152,
                52
              ],
              "offset": [
                0,
                -30
              ],
              "damage": 10,
              "hitstopMs": 30
            },
            {
              "at": 0.8,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                152,
                52
              ],
              "offset": [
                0,
                -30
              ],
              "damage": 12,
              "hitstopMs": 40
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "whirlwind_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_parry": {
      "meta": {
        "id": "swordsman_parry",
        "name": "招架",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 12,
        "cooldown": 5,
        "charges": 1
      },
      "cast": {
        "target": "direction",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "draw",
          "anim": "parry_draw",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "riposte",
          "anim": "parry_riposte",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.3,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                84,
                52
              ],
              "offset": [
                38,
                -29
              ],
              "damage": 16,
              "hitstopMs": 45
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "parry_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_skyfall": {
      "meta": {
        "id": "swordsman_skyfall",
        "name": "天落",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 46,
        "cooldown": 10,
        "charges": 1
      },
      "cast": {
        "target": "direction",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "windup",
          "anim": "skyfall_windup",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "strike",
          "anim": "skyfall_strike",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.5,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                92,
                58
              ],
              "offset": [
                116,
                -30
              ],
              "damage": 34,
              "hitstopMs": 85
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "skyfall_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    },
    "swordsman_edge_storm": {
      "meta": {
        "id": "swordsman_edge_storm",
        "name": "刃风",
        "class": "swordsman",
        "kind": "active"
      },
      "cost": {
        "mp": 60,
        "cooldown": 14,
        "charges": 1
      },
      "cast": {
        "target": "direction",
        "facing": "input",
        "moveAllowed": false,
        "interruptible": true,
        "guard": false
      },
      "segments": [
        {
          "id": "windup",
          "anim": "edge_storm_windup",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "wave",
          "anim": "edge_storm_wave",
          "durationScale": 1,
          "carrier": "actor",
          "events": [
            {
              "at": 0.1,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                128,
                52
              ],
              "offset": [
                64,
                -30
              ],
              "damage": 11,
              "hitstopMs": 25
            },
            {
              "at": 0.5,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                128,
                52
              ],
              "offset": [
                112,
                -30
              ],
              "damage": 13,
              "hitstopMs": 25
            },
            {
              "at": 0.9,
              "type": "hitbox",
              "active": true,
              "shape": "rect",
              "size": [
                128,
                52
              ],
              "offset": [
                160,
                -30
              ],
              "damage": 16,
              "hitstopMs": 45
            }
          ],
          "chain": "next",
          "cancelWindow": 0
        },
        {
          "id": "recovery",
          "anim": "edge_storm_recovery",
          "durationScale": 1,
          "carrier": "actor",
          "events": [],
          "chain": "end",
          "cancelWindow": 0
        }
      ],
      "overrideSlots": [
        "segments[].durationScale",
        "segments[].carrier",
        "segments[].events[].active"
      ]
    }
  },
  "enemies": {
    "watcher_guard": {
      "name": "巡山偶",
      "kind": "watcher",
      "maxHp": 70,
      "moveSpeed": 92,
      "depthWeight": 0.28,
      "radius": 24,
      "depthRadius": 20,
      "phaseThreshold": 0,
      "attacks": [
        "watcher_charge"
      ]
    },
    "stone_thrower": {
      "name": "抛石偶",
      "kind": "thrower",
      "maxHp": 55,
      "moveSpeed": 78,
      "depthWeight": 0.25,
      "radius": 22,
      "depthRadius": 18,
      "phaseThreshold": 0,
      "attacks": [
        "thrower_stone"
      ]
    },
    "gatekeeper": {
      "name": "双阶段守门人",
      "kind": "boss",
      "maxHp": 240,
      "moveSpeed": 96,
      "depthWeight": 0.32,
      "radius": 38,
      "depthRadius": 28,
      "phaseThreshold": 0.5,
      "attacks": [
        "gate_charge",
        "gate_slam",
        "gate_wall_charge"
      ]
    }
  },
  "enemyAttacks": {
    "watcher_charge": {
      "enemyId": "watcher_guard",
      "name": "巡山冲撞",
      "shape": "line",
      "warningMs": 900,
      "activeMs": 500,
      "recoveryMs": 1100,
      "damage": 24,
      "rangeX": 350,
      "rangeDepth": 52,
      "speed": 520,
      "interruptible": true,
      "phase": 1,
      "wallStun": false
    },
    "thrower_stone": {
      "enemyId": "stone_thrower",
      "name": "抛石落点",
      "shape": "circle",
      "warningMs": 750,
      "activeMs": 1,
      "recoveryMs": 350,
      "damage": 22,
      "rangeX": 86,
      "rangeDepth": 64,
      "speed": 0,
      "interruptible": true,
      "phase": 1,
      "wallStun": false
    },
    "gate_charge": {
      "enemyId": "gatekeeper",
      "name": "守门冲撞",
      "shape": "line",
      "warningMs": 820,
      "activeMs": 500,
      "recoveryMs": 950,
      "damage": 26,
      "rangeX": 380,
      "rangeDepth": 58,
      "speed": 560,
      "interruptible": true,
      "phase": 1,
      "wallStun": false
    },
    "gate_slam": {
      "enemyId": "gatekeeper",
      "name": "短距砸击",
      "shape": "circle",
      "warningMs": 520,
      "activeMs": 130,
      "recoveryMs": 880,
      "damage": 24,
      "rangeX": 150,
      "rangeDepth": 74,
      "speed": 0,
      "interruptible": false,
      "phase": 1,
      "wallStun": false
    },
    "gate_wall_charge": {
      "enemyId": "gatekeeper",
      "name": "撞墙冲锋",
      "shape": "line",
      "warningMs": 720,
      "activeMs": 500,
      "recoveryMs": 720,
      "damage": 32,
      "rangeX": 500,
      "rangeDepth": 62,
      "speed": 620,
      "interruptible": true,
      "phase": 2,
      "wallStun": true
    }
  },
  "progression": [
    {
      "id": "swordsman_lv_1",
      "level": 1,
      "expToNext": 60,
      "baseHp": 100,
      "baseMp": 100,
      "baseAttack": 10,
      "unlocks": [
        "skill.swordsman_basic_attack",
        "skill.swordsman_chase",
        "skill.swordsman_break",
        "skill.swordsman_guard"
      ]
    },
    {
      "id": "swordsman_lv_2",
      "level": 2,
      "expToNext": 90,
      "baseHp": 110,
      "baseMp": 105,
      "baseAttack": 11,
      "unlocks": [
        "equipment.accessory"
      ]
    },
    {
      "id": "swordsman_lv_3",
      "level": 3,
      "expToNext": 120,
      "baseHp": 120,
      "baseMp": 110,
      "baseAttack": 12,
      "unlocks": [
        "recipe.tempered_blade"
      ]
    },
    {
      "id": "swordsman_lv_4",
      "level": 4,
      "expToNext": 150,
      "baseHp": 135,
      "baseMp": 115,
      "baseAttack": 14,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_5",
      "level": 5,
      "expToNext": 190,
      "baseHp": 150,
      "baseMp": 120,
      "baseAttack": 16,
      "unlocks": [
        "recipe.ashguard_mail"
      ]
    },
    {
      "id": "swordsman_lv_6",
      "level": 6,
      "expToNext": 230,
      "baseHp": 165,
      "baseMp": 130,
      "baseAttack": 18,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_7",
      "level": 7,
      "expToNext": 280,
      "baseHp": 180,
      "baseMp": 140,
      "baseAttack": 20,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_8",
      "level": 8,
      "expToNext": 340,
      "baseHp": 200,
      "baseMp": 150,
      "baseAttack": 23,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_9",
      "level": 9,
      "expToNext": 420,
      "baseHp": 220,
      "baseMp": 160,
      "baseAttack": 26,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_10",
      "level": 10,
      "expToNext": 500,
      "baseHp": 240,
      "baseMp": 175,
      "baseAttack": 30,
      "unlocks": [
        "equipment.head",
        "equipment.bottom"
      ]
    },
    {
      "id": "swordsman_lv_11",
      "level": 11,
      "expToNext": 508,
      "baseHp": 247,
      "baseMp": 177,
      "baseAttack": 31,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_12",
      "level": 12,
      "expToNext": 516,
      "baseHp": 254,
      "baseMp": 179,
      "baseAttack": 32,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_13",
      "level": 13,
      "expToNext": 524,
      "baseHp": 261,
      "baseMp": 181,
      "baseAttack": 33,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_14",
      "level": 14,
      "expToNext": 532,
      "baseHp": 268,
      "baseMp": 183,
      "baseAttack": 34,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_15",
      "level": 15,
      "expToNext": 541,
      "baseHp": 275,
      "baseMp": 185,
      "baseAttack": 36,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_16",
      "level": 16,
      "expToNext": 550,
      "baseHp": 282,
      "baseMp": 187,
      "baseAttack": 37,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_17",
      "level": 17,
      "expToNext": 558,
      "baseHp": 290,
      "baseMp": 189,
      "baseAttack": 38,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_18",
      "level": 18,
      "expToNext": 567,
      "baseHp": 297,
      "baseMp": 191,
      "baseAttack": 39,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_19",
      "level": 19,
      "expToNext": 576,
      "baseHp": 305,
      "baseMp": 194,
      "baseAttack": 40,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_20",
      "level": 20,
      "expToNext": 585,
      "baseHp": 312,
      "baseMp": 196,
      "baseAttack": 41,
      "unlocks": [
        "skill.swordsman_whirlwind",
        "equipment.belt"
      ]
    },
    {
      "id": "swordsman_lv_21",
      "level": 21,
      "expToNext": 594,
      "baseHp": 320,
      "baseMp": 198,
      "baseAttack": 42,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_22",
      "level": 22,
      "expToNext": 604,
      "baseHp": 327,
      "baseMp": 201,
      "baseAttack": 44,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_23",
      "level": 23,
      "expToNext": 613,
      "baseHp": 335,
      "baseMp": 203,
      "baseAttack": 45,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_24",
      "level": 24,
      "expToNext": 622,
      "baseHp": 342,
      "baseMp": 205,
      "baseAttack": 46,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_25",
      "level": 25,
      "expToNext": 632,
      "baseHp": 350,
      "baseMp": 208,
      "baseAttack": 47,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_26",
      "level": 26,
      "expToNext": 642,
      "baseHp": 358,
      "baseMp": 210,
      "baseAttack": 48,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_27",
      "level": 27,
      "expToNext": 652,
      "baseHp": 366,
      "baseMp": 213,
      "baseAttack": 49,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_28",
      "level": 28,
      "expToNext": 662,
      "baseHp": 374,
      "baseMp": 215,
      "baseAttack": 50,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_29",
      "level": 29,
      "expToNext": 672,
      "baseHp": 382,
      "baseMp": 218,
      "baseAttack": 51,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_30",
      "level": 30,
      "expToNext": 682,
      "baseHp": 390,
      "baseMp": 221,
      "baseAttack": 52,
      "unlocks": [
        "equipment.bracelet",
        "recipe.forge_steel"
      ]
    },
    {
      "id": "swordsman_lv_31",
      "level": 31,
      "expToNext": 692,
      "baseHp": 398,
      "baseMp": 223,
      "baseAttack": 54,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_32",
      "level": 32,
      "expToNext": 702,
      "baseHp": 406,
      "baseMp": 226,
      "baseAttack": 55,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_33",
      "level": 33,
      "expToNext": 713,
      "baseHp": 414,
      "baseMp": 228,
      "baseAttack": 56,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_34",
      "level": 34,
      "expToNext": 724,
      "baseHp": 422,
      "baseMp": 231,
      "baseAttack": 57,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_35",
      "level": 35,
      "expToNext": 734,
      "baseHp": 430,
      "baseMp": 234,
      "baseAttack": 58,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_36",
      "level": 36,
      "expToNext": 745,
      "baseHp": 438,
      "baseMp": 237,
      "baseAttack": 59,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_37",
      "level": 37,
      "expToNext": 756,
      "baseHp": 447,
      "baseMp": 239,
      "baseAttack": 60,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_38",
      "level": 38,
      "expToNext": 767,
      "baseHp": 455,
      "baseMp": 242,
      "baseAttack": 62,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_39",
      "level": 39,
      "expToNext": 778,
      "baseHp": 464,
      "baseMp": 245,
      "baseAttack": 63,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_40",
      "level": 40,
      "expToNext": 790,
      "baseHp": 472,
      "baseMp": 248,
      "baseAttack": 64,
      "unlocks": [
        "skill.swordsman_parry"
      ]
    },
    {
      "id": "swordsman_lv_41",
      "level": 41,
      "expToNext": 801,
      "baseHp": 481,
      "baseMp": 251,
      "baseAttack": 65,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_42",
      "level": 42,
      "expToNext": 812,
      "baseHp": 489,
      "baseMp": 254,
      "baseAttack": 66,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_43",
      "level": 43,
      "expToNext": 824,
      "baseHp": 498,
      "baseMp": 257,
      "baseAttack": 67,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_44",
      "level": 44,
      "expToNext": 836,
      "baseHp": 506,
      "baseMp": 260,
      "baseAttack": 68,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_45",
      "level": 45,
      "expToNext": 848,
      "baseHp": 515,
      "baseMp": 263,
      "baseAttack": 69,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_46",
      "level": 46,
      "expToNext": 860,
      "baseHp": 524,
      "baseMp": 266,
      "baseAttack": 70,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_47",
      "level": 47,
      "expToNext": 872,
      "baseHp": 533,
      "baseMp": 269,
      "baseAttack": 72,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_48",
      "level": 48,
      "expToNext": 884,
      "baseHp": 542,
      "baseMp": 272,
      "baseAttack": 73,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_49",
      "level": 49,
      "expToNext": 896,
      "baseHp": 551,
      "baseMp": 275,
      "baseAttack": 74,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_50",
      "level": 50,
      "expToNext": 908,
      "baseHp": 560,
      "baseMp": 279,
      "baseAttack": 75,
      "unlocks": [
        "equipment.ring"
      ]
    },
    {
      "id": "swordsman_lv_51",
      "level": 51,
      "expToNext": 921,
      "baseHp": 569,
      "baseMp": 282,
      "baseAttack": 76,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_52",
      "level": 52,
      "expToNext": 934,
      "baseHp": 578,
      "baseMp": 285,
      "baseAttack": 77,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_53",
      "level": 53,
      "expToNext": 946,
      "baseHp": 587,
      "baseMp": 288,
      "baseAttack": 78,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_54",
      "level": 54,
      "expToNext": 959,
      "baseHp": 596,
      "baseMp": 292,
      "baseAttack": 80,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_55",
      "level": 55,
      "expToNext": 972,
      "baseHp": 605,
      "baseMp": 295,
      "baseAttack": 81,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_56",
      "level": 56,
      "expToNext": 985,
      "baseHp": 614,
      "baseMp": 298,
      "baseAttack": 82,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_57",
      "level": 57,
      "expToNext": 998,
      "baseHp": 624,
      "baseMp": 302,
      "baseAttack": 83,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_58",
      "level": 58,
      "expToNext": 1012,
      "baseHp": 633,
      "baseMp": 305,
      "baseAttack": 84,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_59",
      "level": 59,
      "expToNext": 1025,
      "baseHp": 643,
      "baseMp": 309,
      "baseAttack": 85,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_60",
      "level": 60,
      "expToNext": 1038,
      "baseHp": 652,
      "baseMp": 312,
      "baseAttack": 86,
      "unlocks": [
        "skill.swordsman_skyfall"
      ]
    },
    {
      "id": "swordsman_lv_61",
      "level": 61,
      "expToNext": 1052,
      "baseHp": 662,
      "baseMp": 316,
      "baseAttack": 87,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_62",
      "level": 62,
      "expToNext": 1066,
      "baseHp": 671,
      "baseMp": 319,
      "baseAttack": 88,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_63",
      "level": 63,
      "expToNext": 1080,
      "baseHp": 681,
      "baseMp": 323,
      "baseAttack": 90,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_64",
      "level": 64,
      "expToNext": 1094,
      "baseHp": 690,
      "baseMp": 326,
      "baseAttack": 91,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_65",
      "level": 65,
      "expToNext": 1108,
      "baseHp": 700,
      "baseMp": 330,
      "baseAttack": 92,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_66",
      "level": 66,
      "expToNext": 1122,
      "baseHp": 710,
      "baseMp": 334,
      "baseAttack": 93,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_67",
      "level": 67,
      "expToNext": 1136,
      "baseHp": 720,
      "baseMp": 337,
      "baseAttack": 94,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_68",
      "level": 68,
      "expToNext": 1150,
      "baseHp": 730,
      "baseMp": 341,
      "baseAttack": 95,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_69",
      "level": 69,
      "expToNext": 1165,
      "baseHp": 740,
      "baseMp": 345,
      "baseAttack": 96,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_70",
      "level": 70,
      "expToNext": 1180,
      "baseHp": 750,
      "baseMp": 348,
      "baseAttack": 98,
      "unlocks": [
        "equipment.sub_equipment",
        "equipment.magic_stone"
      ]
    },
    {
      "id": "swordsman_lv_71",
      "level": 71,
      "expToNext": 1194,
      "baseHp": 760,
      "baseMp": 352,
      "baseAttack": 99,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_72",
      "level": 72,
      "expToNext": 1209,
      "baseHp": 770,
      "baseMp": 356,
      "baseAttack": 100,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_73",
      "level": 73,
      "expToNext": 1224,
      "baseHp": 780,
      "baseMp": 360,
      "baseAttack": 101,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_74",
      "level": 74,
      "expToNext": 1239,
      "baseHp": 790,
      "baseMp": 364,
      "baseAttack": 102,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_75",
      "level": 75,
      "expToNext": 1254,
      "baseHp": 800,
      "baseMp": 368,
      "baseAttack": 103,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_76",
      "level": 76,
      "expToNext": 1270,
      "baseHp": 810,
      "baseMp": 372,
      "baseAttack": 104,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_77",
      "level": 77,
      "expToNext": 1285,
      "baseHp": 821,
      "baseMp": 376,
      "baseAttack": 105,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_78",
      "level": 78,
      "expToNext": 1300,
      "baseHp": 831,
      "baseMp": 380,
      "baseAttack": 106,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_79",
      "level": 79,
      "expToNext": 1316,
      "baseHp": 842,
      "baseMp": 384,
      "baseAttack": 108,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_80",
      "level": 80,
      "expToNext": 1332,
      "baseHp": 852,
      "baseMp": 388,
      "baseAttack": 109,
      "unlocks": [
        "skill.swordsman_edge_storm",
        "equipment.earring"
      ]
    },
    {
      "id": "swordsman_lv_81",
      "level": 81,
      "expToNext": 1348,
      "baseHp": 863,
      "baseMp": 392,
      "baseAttack": 110,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_82",
      "level": 82,
      "expToNext": 1364,
      "baseHp": 873,
      "baseMp": 396,
      "baseAttack": 111,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_83",
      "level": 83,
      "expToNext": 1380,
      "baseHp": 884,
      "baseMp": 400,
      "baseAttack": 112,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_84",
      "level": 84,
      "expToNext": 1396,
      "baseHp": 894,
      "baseMp": 405,
      "baseAttack": 113,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_85",
      "level": 85,
      "expToNext": 1412,
      "baseHp": 905,
      "baseMp": 409,
      "baseAttack": 114,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_86",
      "level": 86,
      "expToNext": 1428,
      "baseHp": 916,
      "baseMp": 413,
      "baseAttack": 116,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_87",
      "level": 87,
      "expToNext": 1445,
      "baseHp": 927,
      "baseMp": 417,
      "baseAttack": 117,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_88",
      "level": 88,
      "expToNext": 1462,
      "baseHp": 938,
      "baseMp": 422,
      "baseAttack": 118,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_89",
      "level": 89,
      "expToNext": 1478,
      "baseHp": 949,
      "baseMp": 426,
      "baseAttack": 119,
      "unlocks": []
    },
    {
      "id": "swordsman_lv_90",
      "level": 90,
      "expToNext": 0,
      "baseHp": 960,
      "baseMp": 431,
      "baseAttack": 120,
      "unlocks": []
    }
  ],
  "items": [
    {
      "id": "worn_sword",
      "name": "旧制短剑",
      "kind": "equipment",
      "slot": "weapon",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [
        {
          "stat": "Attack",
          "value": 2
        }
      ],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "watchman_blade",
      "name": "巡林人短刃",
      "kind": "equipment",
      "slot": "weapon",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [
        {
          "stat": "Attack",
          "value": 3
        }
      ],
      "effectIds": [
        "basic_mp_4"
      ],
      "recipeId": ""
    },
    {
      "id": "tempered_blade",
      "name": "暮铁长剑",
      "kind": "equipment",
      "slot": "weapon",
      "rarity": "rare",
      "requiredLevel": 3,
      "baseStats": [
        {
          "stat": "Attack",
          "value": 7
        }
      ],
      "effectIds": [
        "chase_refund_800"
      ],
      "recipeId": "tempered_blade"
    },
    {
      "id": "gatebreaker_edge",
      "name": "断门锋",
      "kind": "equipment",
      "slot": "weapon",
      "rarity": "epic",
      "requiredLevel": 6,
      "baseStats": [
        {
          "stat": "Attack",
          "value": 12
        }
      ],
      "effectIds": [
        "perfect_break_75"
      ],
      "recipeId": "gatebreaker_edge"
    },
    {
      "id": "scout_jacket",
      "name": "山行短衣",
      "kind": "equipment",
      "slot": "top",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [
        {
          "stat": "MaxHp",
          "value": 15
        }
      ],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "ashguard_mail",
      "name": "灰铸胸甲",
      "kind": "equipment",
      "slot": "top",
      "rarity": "rare",
      "requiredLevel": 3,
      "baseStats": [
        {
          "stat": "MaxHp",
          "value": 25
        },
        {
          "stat": "Defense",
          "value": 8
        }
      ],
      "effectIds": [],
      "recipeId": "ashguard_mail"
    },
    {
      "id": "windstep_boots",
      "name": "轻履",
      "kind": "equipment",
      "slot": "boots",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [
        {
          "stat": "MaxMp",
          "value": 10
        }
      ],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "reckless_boots",
      "name": "逐风战靴",
      "kind": "equipment",
      "slot": "boots",
      "rarity": "rare",
      "requiredLevel": 2,
      "baseStats": [
        {
          "stat": "MaxHp",
          "value": -15
        }
      ],
      "effectIds": [
        "reckless_guard",
        "reckless_cooldown"
      ],
      "recipeId": "reckless_boots"
    },
    {
      "id": "watch_charm",
      "name": "巡山护符",
      "kind": "equipment",
      "slot": "necklace",
      "rarity": "common",
      "requiredLevel": 2,
      "baseStats": [
        {
          "stat": "MaxMp",
          "value": 15
        }
      ],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "echo_charm",
      "name": "回响佩饰",
      "kind": "equipment",
      "slot": "necklace",
      "rarity": "rare",
      "requiredLevel": 3,
      "baseStats": [
        {
          "stat": "MaxMp",
          "value": 25
        }
      ],
      "effectIds": [
        "basic_high_hp_6"
      ],
      "recipeId": "echo_charm"
    },
    {
      "id": "duelist_charm",
      "name": "守势徽记",
      "kind": "equipment",
      "slot": "necklace",
      "rarity": "rare",
      "requiredLevel": 3,
      "baseStats": [
        {
          "stat": "Attack",
          "value": 2
        }
      ],
      "effectIds": [
        "perfect_break_50"
      ],
      "recipeId": "duelist_charm"
    },
    {
      "id": "iron_ore",
      "name": "暮铁矿石",
      "kind": "material",
      "slot": "",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "ash_wood",
      "name": "灰纹木料",
      "kind": "material",
      "slot": "",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "gate_shard",
      "name": "守门残片",
      "kind": "material",
      "slot": "",
      "rarity": "rare",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "bell_cord",
      "name": "暮铃铜丝绳",
      "kind": "material",
      "slot": "",
      "rarity": "rare",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "pit_shoulders",
      "name": "护灯肩片",
      "kind": "equipment",
      "slot": "shoulder",
      "rarity": "common",
      "requiredLevel": 10,
      "baseStats": [
        {
          "stat": "Defense",
          "value": 3
        }
      ],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "rail_shoulders",
      "name": "锻钢肩甲",
      "kind": "equipment",
      "slot": "shoulder",
      "rarity": "rare",
      "requiredLevel": 30,
      "baseStats": [
        {
          "stat": "Defense",
          "value": 3
        },
        {
          "stat": "Attack",
          "value": 12
        }
      ],
      "effectIds": [],
      "recipeId": "forge_steel"
    },
    {
      "id": "rail_trousers",
      "name": "导轨护腿",
      "kind": "equipment",
      "slot": "bottom",
      "rarity": "rare",
      "requiredLevel": 10,
      "baseStats": [
        {
          "stat": "MaxHp",
          "value": 30
        },
        {
          "stat": "Defense",
          "value": 2
        }
      ],
      "effectIds": [],
      "recipeId": "rail_trousers"
    },
    {
      "id": "signal_belt",
      "name": "调车腰带",
      "kind": "equipment",
      "slot": "belt",
      "rarity": "rare",
      "requiredLevel": 20,
      "baseStats": [
        {
          "stat": "MaxMp",
          "value": 20
        }
      ],
      "effectIds": [],
      "recipeId": "signal_belt"
    },
    {
      "id": "pulley_bracelet",
      "name": "滑轮腕机",
      "kind": "equipment",
      "slot": "bracelet",
      "rarity": "rare",
      "requiredLevel": 30,
      "baseStats": [
        {
          "stat": "MaxHp",
          "value": 20
        }
      ],
      "effectIds": [
        "chase_refund_200"
      ],
      "recipeId": "pulley_bracelet"
    },
    {
      "id": "tide_ring",
      "name": "潮痕指环",
      "kind": "equipment",
      "slot": "ring",
      "rarity": "artifact",
      "requiredLevel": 50,
      "baseStats": [
        {
          "stat": "MaxMp",
          "value": 15
        }
      ],
      "effectIds": [
        "basic_mp_2"
      ],
      "recipeId": "tide_ring"
    },
    {
      "id": "dial_compass",
      "name": "影长罗盘",
      "kind": "equipment",
      "slot": "sub_equipment",
      "rarity": "artifact",
      "requiredLevel": 70,
      "baseStats": [
        {
          "stat": "MaxHp",
          "value": 50
        }
      ],
      "effectIds": [
        "dial_cdr_5"
      ],
      "recipeId": "dial_compass"
    },
    {
      "id": "reflection_stone",
      "name": "回流镜石",
      "kind": "equipment",
      "slot": "magic_stone",
      "rarity": "legendary",
      "requiredLevel": 70,
      "baseStats": [
        {
          "stat": "MaxMp",
          "value": 35
        }
      ],
      "effectIds": [
        "basic_high_hp_2"
      ],
      "recipeId": "reflection_stone"
    },
    {
      "id": "moon_earring",
      "name": "守晷耳坠",
      "kind": "equipment",
      "slot": "earring",
      "rarity": "epic",
      "requiredLevel": 80,
      "baseStats": [
        {
          "stat": "Defense",
          "value": 3
        }
      ],
      "effectIds": [
        "perfect_break_10"
      ],
      "recipeId": "moon_earring"
    },
    {
      "id": "tower_seal",
      "name": "旧塔蜡印",
      "kind": "material",
      "slot": "",
      "rarity": "rare",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "rail_copper",
      "name": "轨铜",
      "kind": "material",
      "slot": "",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "rail_core",
      "name": "督工机芯",
      "kind": "material",
      "slot": "",
      "rarity": "rare",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "rift_salt",
      "name": "裂谷潮盐",
      "kind": "material",
      "slot": "",
      "rarity": "common",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "tide_core",
      "name": "司闸水眼",
      "kind": "material",
      "slot": "",
      "rarity": "artifact",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "moon_quartz",
      "name": "月庭镜晶",
      "kind": "material",
      "slot": "",
      "rarity": "rare",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    },
    {
      "id": "dial_core",
      "name": "守晷星针",
      "kind": "material",
      "slot": "",
      "rarity": "legendary",
      "requiredLevel": 1,
      "baseStats": [],
      "effectIds": [],
      "recipeId": ""
    }
  ],
  "recipes": [
    {
      "id": "tempered_blade",
      "outputItem": "tempered_blade",
      "materialCosts": [
        {
          "itemId": "iron_ore",
          "quantity": 2
        },
        {
          "itemId": "ash_wood",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.tempered_blade",
      "repeatable": false
    },
    {
      "id": "ashguard_mail",
      "outputItem": "ashguard_mail",
      "materialCosts": [
        {
          "itemId": "iron_ore",
          "quantity": 3
        },
        {
          "itemId": "ash_wood",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.ashguard_mail",
      "repeatable": false
    },
    {
      "id": "reckless_boots",
      "outputItem": "reckless_boots",
      "materialCosts": [
        {
          "itemId": "iron_ore",
          "quantity": 1
        },
        {
          "itemId": "ash_wood",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "unlockFlag": "",
      "repeatable": false
    },
    {
      "id": "gatebreaker_edge",
      "outputItem": "gatebreaker_edge",
      "materialCosts": [
        {
          "itemId": "gate_shard",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "unlockFlag": "",
      "repeatable": false
    },
    {
      "id": "echo_charm",
      "outputItem": "echo_charm",
      "materialCosts": [
        {
          "itemId": "tower_seal",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.echo_charm",
      "repeatable": false
    },
    {
      "id": "duelist_charm",
      "outputItem": "duelist_charm",
      "materialCosts": [
        {
          "itemId": "tower_seal",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.duelist_charm",
      "repeatable": false
    },
    {
      "id": "rail_trousers",
      "outputItem": "rail_trousers",
      "materialCosts": [
        {
          "itemId": "rail_copper",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.rail_trousers",
      "repeatable": false
    },
    {
      "id": "signal_belt",
      "outputItem": "signal_belt",
      "materialCosts": [
        {
          "itemId": "rail_copper",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.signal_belt",
      "repeatable": false
    },
    {
      "id": "pulley_bracelet",
      "outputItem": "pulley_bracelet",
      "materialCosts": [
        {
          "itemId": "rail_copper",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.pulley_bracelet",
      "repeatable": false
    },
    {
      "id": "forge_steel",
      "outputItem": "rail_shoulders",
      "materialCosts": [
        {
          "itemId": "rail_copper",
          "quantity": 3
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.forge_steel",
      "repeatable": false
    },
    {
      "id": "tide_ring",
      "outputItem": "tide_ring",
      "materialCosts": [
        {
          "itemId": "rail_core",
          "quantity": 1
        },
        {
          "itemId": "rift_salt",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.tide_ring",
      "repeatable": false
    },
    {
      "id": "dial_compass",
      "outputItem": "dial_compass",
      "materialCosts": [
        {
          "itemId": "tide_core",
          "quantity": 1
        },
        {
          "itemId": "moon_quartz",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.dial_compass",
      "repeatable": false
    },
    {
      "id": "reflection_stone",
      "outputItem": "reflection_stone",
      "materialCosts": [
        {
          "itemId": "moon_quartz",
          "quantity": 3
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.reflection_stone",
      "repeatable": false
    },
    {
      "id": "moon_earring",
      "outputItem": "moon_earring",
      "materialCosts": [
        {
          "itemId": "dial_core",
          "quantity": 1
        },
        {
          "itemId": "moon_quartz",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "unlockFlag": "recipe.moon_earring",
      "repeatable": false
    }
  ],
  "modifiers": [
    {
      "id": "basic_mp_4",
      "trigger": "BasicHit",
      "condition": "",
      "operation": "RestoreMp",
      "value": 4,
      "cap": 8
    },
    {
      "id": "basic_high_hp_6",
      "trigger": "BasicHit",
      "condition": "HpAbove:70",
      "operation": "RestoreMp",
      "value": 6,
      "cap": 12
    },
    {
      "id": "chase_refund_800",
      "trigger": "ChaseHit",
      "condition": "",
      "operation": "RefundCooldownMs",
      "value": 800,
      "cap": 1200
    },
    {
      "id": "perfect_break_75",
      "trigger": "PerfectBlock",
      "condition": "",
      "operation": "EmpowerNextBreakPercent",
      "value": 75,
      "cap": 100
    },
    {
      "id": "perfect_break_50",
      "trigger": "PerfectBlock",
      "condition": "",
      "operation": "EmpowerNextBreakPercent",
      "value": 50,
      "cap": 100
    },
    {
      "id": "reckless_guard",
      "trigger": "Build",
      "condition": "",
      "operation": "DamageTakenPercent",
      "value": 20,
      "cap": 35
    },
    {
      "id": "reckless_cooldown",
      "trigger": "Build",
      "condition": "",
      "operation": "CooldownReductionPercent",
      "value": 25,
      "cap": 40
    },
    {
      "id": "chase_refund_200",
      "trigger": "ChaseHit",
      "condition": "",
      "operation": "RefundCooldownMs",
      "value": 200,
      "cap": 1200
    },
    {
      "id": "basic_mp_2",
      "trigger": "BasicHit",
      "condition": "",
      "operation": "RestoreMp",
      "value": 2,
      "cap": 8
    },
    {
      "id": "dial_cdr_5",
      "trigger": "Build",
      "condition": "",
      "operation": "CooldownReductionPercent",
      "value": 5,
      "cap": 40
    },
    {
      "id": "basic_high_hp_2",
      "trigger": "BasicHit",
      "condition": "HpAbove:70",
      "operation": "RestoreMp",
      "value": 2,
      "cap": 12
    },
    {
      "id": "perfect_break_10",
      "trigger": "PerfectBlock",
      "condition": "",
      "operation": "EmpowerNextBreakPercent",
      "value": 10,
      "cap": 100
    }
  ],
  "dropTable": [
    {
      "id": "floor_1_xp",
      "room": 1,
      "entryKind": "xp",
      "entry": "xp",
      "weight": 1,
      "quantity": 60,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_1_iron",
      "room": 1,
      "entryKind": "item",
      "entry": "iron_ore",
      "weight": 1,
      "quantity": 3,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_1_bell_cord",
      "room": 1,
      "entryKind": "item",
      "entry": "bell_cord",
      "weight": 1,
      "quantity": 1,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_1_random_blade",
      "room": 1,
      "entryKind": "item",
      "entry": "watchman_blade",
      "weight": 60,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_1_random_boots",
      "room": 1,
      "entryKind": "item",
      "entry": "windstep_boots",
      "weight": 25,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_1_random_charm",
      "room": 1,
      "entryKind": "item",
      "entry": "watch_charm",
      "weight": 15,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_2_xp",
      "room": 2,
      "entryKind": "xp",
      "entry": "xp",
      "weight": 1,
      "quantity": 90,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_2_ash",
      "room": 2,
      "entryKind": "item",
      "entry": "ash_wood",
      "weight": 1,
      "quantity": 2,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_2_random_jacket",
      "room": 2,
      "entryKind": "item",
      "entry": "scout_jacket",
      "weight": 35,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_2_random_boots",
      "room": 2,
      "entryKind": "item",
      "entry": "reckless_boots",
      "weight": 35,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_2_random_charm",
      "room": 2,
      "entryKind": "item",
      "entry": "echo_charm",
      "weight": 30,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_3_xp",
      "room": 3,
      "entryKind": "xp",
      "entry": "xp",
      "weight": 1,
      "quantity": 120,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_3_shard",
      "room": 3,
      "entryKind": "item",
      "entry": "gate_shard",
      "weight": 1,
      "quantity": 1,
      "guarantee": true,
      "firstClearOnly": true
    },
    {
      "id": "floor_3_random_charm",
      "room": 3,
      "entryKind": "item",
      "entry": "duelist_charm",
      "weight": 40,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_3_random_mail",
      "room": 3,
      "entryKind": "item",
      "entry": "ashguard_mail",
      "weight": 45,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    },
    {
      "id": "floor_3_random_shard",
      "room": 3,
      "entryKind": "item",
      "entry": "gate_shard",
      "weight": 15,
      "quantity": 1,
      "guarantee": false,
      "firstClearOnly": true
    }
  ],
  "dungeons": [
    {
      "id": "trial_1",
      "layer": 1,
      "name": "巡山偶教学",
      "requiredLevel": 1,
      "requiredFlag": "",
      "seedSalt": 101
    },
    {
      "id": "trial_2",
      "layer": 2,
      "name": "抛石偶组合",
      "requiredLevel": 2,
      "requiredFlag": "equipment.accessory",
      "seedSalt": 211
    },
    {
      "id": "trial_3",
      "layer": 3,
      "name": "守门人深处",
      "requiredLevel": 3,
      "requiredFlag": "weapon.enhancement.1",
      "seedSalt": 307
    }
  ],
  "enhancements": [
    {
      "fromLevel": 0,
      "toLevel": 1,
      "attackBonus": 2,
      "materialCosts": [
        {
          "itemId": "iron_ore",
          "quantity": 1
        },
        {
          "itemId": "ash_wood",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "successChance": 1,
      "failureLoss": "materials_only"
    },
    {
      "fromLevel": 1,
      "toLevel": 2,
      "attackBonus": 4,
      "materialCosts": [
        {
          "itemId": "iron_ore",
          "quantity": 2
        },
        {
          "itemId": "ash_wood",
          "quantity": 1
        }
      ],
      "goldCost": 0,
      "successChance": 0.75,
      "failureLoss": "materials_only"
    },
    {
      "fromLevel": 2,
      "toLevel": 3,
      "attackBonus": 7,
      "materialCosts": [
        {
          "itemId": "gate_shard",
          "quantity": 1
        },
        {
          "itemId": "iron_ore",
          "quantity": 2
        }
      ],
      "goldCost": 0,
      "successChance": 0.5,
      "failureLoss": "materials_only"
    }
  ],
  "equipmentSlots": [
    {
      "slot": "weapon",
      "name": "武器",
      "group": "weapon",
      "level": 1,
      "unlock": "",
      "legacySlot": "weapon"
    },
    {
      "slot": "top",
      "name": "上衣",
      "group": "armor",
      "level": 1,
      "unlock": "",
      "legacySlot": "top"
    },
    {
      "slot": "shoulder",
      "name": "头肩",
      "group": "armor",
      "level": 10,
      "unlock": "equipment.head",
      "legacySlot": ""
    },
    {
      "slot": "bottom",
      "name": "下装",
      "group": "armor",
      "level": 10,
      "unlock": "equipment.bottom",
      "legacySlot": ""
    },
    {
      "slot": "belt",
      "name": "腰带",
      "group": "armor",
      "level": 20,
      "unlock": "equipment.belt",
      "legacySlot": ""
    },
    {
      "slot": "boots",
      "name": "鞋",
      "group": "armor",
      "level": 1,
      "unlock": "",
      "legacySlot": "boots"
    },
    {
      "slot": "bracelet",
      "name": "手镯",
      "group": "jewelry",
      "level": 30,
      "unlock": "equipment.bracelet",
      "legacySlot": ""
    },
    {
      "slot": "necklace",
      "name": "项链",
      "group": "jewelry",
      "level": 2,
      "unlock": "equipment.accessory",
      "legacySlot": "accessory"
    },
    {
      "slot": "ring",
      "name": "戒指",
      "group": "jewelry",
      "level": 50,
      "unlock": "equipment.ring",
      "legacySlot": ""
    },
    {
      "slot": "sub_equipment",
      "name": "辅助装备",
      "group": "special",
      "level": 70,
      "unlock": "equipment.sub_equipment",
      "legacySlot": ""
    },
    {
      "slot": "magic_stone",
      "name": "魔法石",
      "group": "special",
      "level": 70,
      "unlock": "equipment.magic_stone",
      "legacySlot": ""
    },
    {
      "slot": "earring",
      "name": "耳环",
      "group": "special",
      "level": 80,
      "unlock": "equipment.earring",
      "legacySlot": ""
    }
  ],
  "firstClears": [
    {
      "nodeId": "C1-01",
      "rewardId": "c1_c01_clear",
      "grants": [
        {
          "itemId": "iron_ore",
          "quantity": 6
        },
        {
          "itemId": "ash_wood",
          "quantity": 5
        },
        {
          "itemId": "bell_cord",
          "quantity": 1
        }
      ],
      "blueprints": [],
      "optionalPool": 1
    },
    {
      "nodeId": "C1-02",
      "rewardId": "c1_c02_clear",
      "grants": [
        {
          "itemId": "ash_wood",
          "quantity": 2
        }
      ],
      "blueprints": [],
      "optionalPool": 2
    },
    {
      "nodeId": "C1-03",
      "rewardId": "c1_c03_clear",
      "grants": [
        {
          "itemId": "iron_ore",
          "quantity": 1
        },
        {
          "itemId": "ash_wood",
          "quantity": 1
        }
      ],
      "blueprints": [],
      "optionalPool": 1
    },
    {
      "nodeId": "C1-04",
      "rewardId": "c1_c04_boss",
      "grants": [
        {
          "itemId": "gate_shard",
          "quantity": 1
        },
        {
          "itemId": "tower_seal",
          "quantity": 2
        },
        {
          "itemId": "windstep_boots",
          "quantity": 1
        },
        {
          "itemId": "watchman_blade",
          "quantity": 1
        }
      ],
      "blueprints": [
        "recipe.echo_charm",
        "recipe.duelist_charm"
      ],
      "optionalPool": 3
    },
    {
      "nodeId": "C2-01",
      "rewardId": "c2_c01_clear",
      "grants": [
        {
          "itemId": "pit_shoulders",
          "quantity": 1
        },
        {
          "itemId": "rail_copper",
          "quantity": 2
        }
      ],
      "blueprints": [
        "recipe.rail_trousers"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C2-02",
      "rewardId": "c2_c02_clear",
      "grants": [
        {
          "itemId": "rail_copper",
          "quantity": 2
        }
      ],
      "blueprints": [
        "recipe.signal_belt"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C2-03",
      "rewardId": "c2_c03_clear",
      "grants": [
        {
          "itemId": "rail_copper",
          "quantity": 5
        }
      ],
      "blueprints": [
        "recipe.pulley_bracelet"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C2-04",
      "rewardId": "c2_c04_boss",
      "grants": [
        {
          "itemId": "rail_core",
          "quantity": 1
        },
        {
          "itemId": "iron_ore",
          "quantity": 5
        },
        {
          "itemId": "ash_wood",
          "quantity": 2
        },
        {
          "itemId": "gate_shard",
          "quantity": 1
        }
      ],
      "blueprints": [
        "recipe.tide_ring"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C3-01",
      "rewardId": "c3_c01_clear",
      "grants": [
        {
          "itemId": "rift_salt",
          "quantity": 1
        }
      ],
      "blueprints": [],
      "optionalPool": 0
    },
    {
      "nodeId": "C3-02",
      "rewardId": "c3_c02_clear",
      "grants": [
        {
          "itemId": "rift_salt",
          "quantity": 1
        }
      ],
      "blueprints": [],
      "optionalPool": 0
    },
    {
      "nodeId": "C3-03",
      "rewardId": "c3_c03_clear",
      "grants": [
        {
          "itemId": "rift_salt",
          "quantity": 4
        }
      ],
      "blueprints": [
        "ascend.rift_temper"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C3-04",
      "rewardId": "c3_c04_boss",
      "grants": [
        {
          "itemId": "tide_core",
          "quantity": 1
        }
      ],
      "blueprints": [
        "recipe.dial_compass"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C4-01",
      "rewardId": "c4_c01_clear",
      "grants": [
        {
          "itemId": "moon_quartz",
          "quantity": 1
        }
      ],
      "blueprints": [],
      "optionalPool": 0
    },
    {
      "nodeId": "C4-02",
      "rewardId": "c4_c02_clear",
      "grants": [
        {
          "itemId": "moon_quartz",
          "quantity": 3
        }
      ],
      "blueprints": [
        "recipe.reflection_stone"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C4-03",
      "rewardId": "c4_c03_clear",
      "grants": [
        {
          "itemId": "moon_quartz",
          "quantity": 5
        }
      ],
      "blueprints": [
        "ascend.moon_temper",
        "recipe.moon_earring"
      ],
      "optionalPool": 0
    },
    {
      "nodeId": "C4-04",
      "rewardId": "c4_c04_boss",
      "grants": [
        {
          "itemId": "dial_core",
          "quantity": 1
        }
      ],
      "blueprints": [],
      "optionalPool": 0
    }
  ],
  "ascensions": [
    {
      "id": "rift_temper",
      "item": "rail_shoulders",
      "fromRank": 0,
      "toRank": 1,
      "name": "截潮",
      "materialCosts": [
        {
          "itemId": "rift_salt",
          "quantity": 4
        }
      ],
      "requiredLevel": 50,
      "unlockFlag": "ascend.rift_temper",
      "attackDelta": 20
    },
    {
      "id": "moon_temper",
      "item": "rail_shoulders",
      "fromRank": 1,
      "toRank": 2,
      "name": "分光",
      "materialCosts": [
        {
          "itemId": "moon_quartz",
          "quantity": 4
        }
      ],
      "requiredLevel": 80,
      "unlockFlag": "ascend.moon_temper",
      "attackDelta": 30
    }
  ],
  "worldAreas": [
    {
      "id": "dusk_town",
      "name": "暮铃镇",
      "palette": "town",
      "description": "暖米石街巷、赭红屋顶与金色灯火组成的山城入口。",
      "backdrop": "town",
      "boundsMinX": 28,
      "boundsMinY": 34,
      "boundsMaxX": 612,
      "boundsMaxY": 326,
      "entryX": 320,
      "entryY": 110
    },
    {
      "id": "mountain_road",
      "name": "暮铃山道",
      "palette": "mountain",
      "description": "苔绿坡地与土色石径，通往巡山偶与守门人的旧试炼场。",
      "backdrop": "battle_mountain",
      "boundsMinX": 28,
      "boundsMinY": 34,
      "boundsMaxX": 612,
      "boundsMaxY": 326,
      "entryX": 88,
      "entryY": 88
    },
    {
      "id": "old_tower",
      "name": "钟楼旧门",
      "palette": "tower",
      "description": "蓝灰石墙与铜色机关围成的旧塔侧门。",
      "backdrop": "battle_tower",
      "boundsMinX": 28,
      "boundsMinY": 34,
      "boundsMaxX": 612,
      "boundsMaxY": 326,
      "entryX": 88,
      "entryY": 88
    }
  ],
  "worldInteractables": [
    {
      "id": "dojo",
      "area": "dusk_town",
      "kind": "facility",
      "name": "暮铃道场",
      "x": 118,
      "y": 211,
      "prompt": "进入道场与试炼场",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "panel",
      "outcomeValue": "dojo",
      "outcomeFlag": "Open",
      "description": "赭红大屋顶下保存着已完成的训练、战斗与三层试炼入口。",
      "confirmText": "",
      "successText": "已打开道场。"
    },
    {
      "id": "notice_board",
      "area": "dusk_town",
      "kind": "facility",
      "name": "公告栏",
      "x": 232,
      "y": 174,
      "prompt": "查看公告、线索与已完成变化",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "panel",
      "outcomeValue": "notice_board",
      "outcomeFlag": "Open",
      "description": "木板会随首通、修复选择和隐藏事件更新，不显示尚未实现的功能。",
      "confirmText": "",
      "successText": "已打开公告栏。"
    },
    {
      "id": "workshop",
      "area": "dusk_town",
      "kind": "facility",
      "name": "工坊",
      "x": 334,
      "y": 211,
      "prompt": "打开工坊炉口与制作台",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "panel",
      "outcomeValue": "workshop",
      "outcomeFlag": "Open",
      "description": "复用 M2 的配方、材料、强化和装备实例规则；炉火营业状态直接画在地图上。",
      "confirmText": "",
      "successText": "已打开工坊。"
    },
    {
      "id": "storage",
      "area": "dusk_town",
      "kind": "facility",
      "name": "仓库与装备架",
      "x": 432,
      "y": 180,
      "prompt": "查看四槽、背包和预设",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "panel",
      "outcomeValue": "storage",
      "outcomeFlag": "Open",
      "description": "复用 M2 四槽、装备实例、双预设与背包，不扩展十二槽。",
      "confirmText": "",
      "successText": "已打开仓库。"
    },
    {
      "id": "inn",
      "area": "dusk_town",
      "kind": "facility",
      "name": "旅馆与药铺",
      "x": 520,
      "y": 122,
      "prompt": "进入旅馆药铺休整",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "rest",
      "outcomeValue": "inn",
      "outcomeFlag": "Open",
      "description": "药炉仍可休整：提交后生命与 MP 恢复到满值，并把旅馆标为营业。",
      "confirmText": "",
      "successText": "已打开旅馆与药铺。"
    },
    {
      "id": "gate",
      "area": "dusk_town",
      "kind": "facility",
      "name": "山门与路牌",
      "x": 318,
      "y": 74,
      "prompt": "查看当前可进入的地区与路线",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "panel",
      "outcomeValue": "gate",
      "outcomeFlag": "Open",
      "description": "只列出当前真正可进入的试炼和已修通路线；未开放内容不会显示空按钮。",
      "confirmText": "",
      "successText": "已打开山门路牌。"
    },
    {
      "id": "bridge",
      "area": "dusk_town",
      "kind": "repair",
      "name": "断桥",
      "x": 108,
      "y": 112,
      "prompt": "查看断桥修复条件",
      "requirementKind": "item",
      "requirementValue": "bell_cord",
      "requirementAmount": 1,
      "requirementFlag": "",
      "outcomeKind": "repair",
      "outcomeValue": "bridge",
      "outcomeFlag": "world.choice.bridge",
      "description": "修通后会从哨塔侧路直接抵达守门人，入口绕过前两场普通遭遇。",
      "confirmText": "消耗 1 根暮铃铜丝绳；本局不能再修钟楼。",
      "successText": "桥板已经接通，哨塔侧路与传送点开放。"
    },
    {
      "id": "clock",
      "area": "dusk_town",
      "kind": "repair",
      "name": "钟楼",
      "x": 580,
      "y": 196,
      "prompt": "查看钟楼修复条件",
      "requirementKind": "item",
      "requirementValue": "bell_cord",
      "requirementAmount": 1,
      "requirementFlag": "",
      "outcomeKind": "repair",
      "outcomeValue": "clock",
      "outcomeFlag": "world.choice.clock",
      "description": "修好后旧门开启；守门人战中可敲一次铜铃打断当前招式。",
      "confirmText": "消耗 1 根暮铃铜丝绳；本局不能再修断桥。",
      "successText": "铜钟重新摆动，旧门路线与传送点开放。"
    },
    {
      "id": "cracked_wall",
      "area": "dusk_town",
      "kind": "clue",
      "name": "塔下裂墙",
      "x": 562,
      "y": 86,
      "prompt": "观察裂墙与盾沿高度",
      "requirementKind": "none",
      "requirementValue": "",
      "requirementAmount": 0,
      "requirementFlag": "",
      "outcomeKind": "clue",
      "outcomeValue": "hidden.lamplighter",
      "outcomeFlag": "clue.lamplighter",
      "description": "墙上裂痕与守门人盾沿齐高；引他冲锋撞墙，可能有人被困在墙后。",
      "confirmText": "",
      "successText": "裂痕后传来微弱的灯油味。"
    }
  ],
  "worldRoutes": [
    {
      "id": "mountain_trial",
      "area": "mountain_road",
      "name": "山道·巡山偶与试炼",
      "layer": 1,
      "requiredChoice": "",
      "requiredFlag": "",
      "entryFlag": "",
      "mode": "standard",
      "description": "当前山道普通试炼仍按 M2 等级与装备门槛进入。",
      "successText": "山道试炼已推进，回镇不要求重打普通房。"
    },
    {
      "id": "sentry_route",
      "area": "mountain_road",
      "name": "哨塔侧路·守门人",
      "layer": 3,
      "requiredChoice": "bridge",
      "requiredFlag": "world.choice.bridge",
      "entryFlag": "world.choice.bridge",
      "mode": "boss_direct",
      "description": "断桥接通后可绕过前两场普通遭遇，直接进入同一场守门人首领战。",
      "successText": "哨塔侧路已经走通；回镇传送点保留，首领不重复结算。"
    },
    {
      "id": "bell_gate",
      "area": "old_tower",
      "name": "钟楼旧门·守门人",
      "layer": 3,
      "requiredChoice": "clock",
      "requiredFlag": "world.choice.clock",
      "entryFlag": "world.choice.clock",
      "mode": "boss_bell",
      "description": "旧门后仍是同一位守门人；战斗中按交互键可敲一次铃打断当前招式。",
      "successText": "钟楼旧门已经走通；铜铃只在本房生效，不提供永久攻击垄断。"
    }
  ]
};
