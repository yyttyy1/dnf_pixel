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
  }
};
