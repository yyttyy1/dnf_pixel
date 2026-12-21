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
    }
  }
};
