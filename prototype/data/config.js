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
      "expToNext": 0,
      "baseHp": 240,
      "baseMp": 175,
      "baseAttack": 30,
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
      "recipeId": ""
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
      "slot": "accessory",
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
      "slot": "accessory",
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
      "recipeId": ""
    },
    {
      "id": "duelist_charm",
      "name": "守势徽记",
      "kind": "equipment",
      "slot": "accessory",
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
      "recipeId": ""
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
