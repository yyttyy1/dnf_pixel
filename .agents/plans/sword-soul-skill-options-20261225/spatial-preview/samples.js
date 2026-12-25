const spatialSamples = {
  "pointY": -24,
  "depth": 18,
  "profiles": [
    {
      "id": "ss_crash_strike",
      "batch": "A",
      "name": "崩山击",
      "events": [
        {
          "slot": "1/1",
          "kind": "lunge",
          "ms": 34.0,
          "ref": "forward_44",
          "endMs": 170,
          "dx": 48,
          "source": "EXTERNAL_TEST_ONLY"
        },
        {
          "slot": "3/2",
          "kind": "hitbox",
          "ms": 303.19999980926514,
          "ref": null,
          "shape": "circle",
          "offsetX": 12,
          "offsetY": -9,
          "sizeW": 116,
          "sizeH": 116
        }
      ],
      "duration": 600.0,
      "visualFootDelta": 44
    },
    {
      "id": "ss_triple_slash",
      "batch": "A",
      "name": "三段斩",
      "events": [
        {
          "slot": "1/1",
          "kind": "lunge",
          "ms": 30.600000381469727,
          "ref": "forward_38",
          "endMs": 180,
          "dx": 28,
          "source": "EXTERNAL_TEST_ONLY"
        },
        {
          "slot": "1/2",
          "kind": "hitbox",
          "ms": 104.39999389648438,
          "ref": null,
          "shape": "rect",
          "offsetX": 36,
          "offsetY": -27,
          "sizeW": 64,
          "sizeH": 40
        },
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 199.19999885559082,
          "ref": "forward_34",
          "endMs": 340,
          "dx": 32,
          "source": "EXTERNAL_TEST_ONLY"
        },
        {
          "slot": "2/2",
          "kind": "hitbox",
          "ms": 272.7999954223633,
          "ref": null,
          "shape": "rect",
          "offsetX": 35,
          "offsetY": -29,
          "sizeW": 60,
          "sizeH": 44
        },
        {
          "slot": "3/1",
          "kind": "lunge",
          "ms": 371.50000190734863,
          "ref": "forward_40",
          "endMs": 550,
          "dx": 36,
          "source": "EXTERNAL_TEST_ONLY"
        },
        {
          "slot": "3/2",
          "kind": "hitbox",
          "ms": 455.5,
          "ref": null,
          "shape": "rect",
          "offsetX": 40,
          "offsetY": -30,
          "sizeW": 76,
          "sizeH": 46
        }
      ],
      "duration": 710.0,
      "visualFootDelta": 112
    },
    {
      "id": "ss_ground_wave",
      "batch": "A",
      "name": "地裂·波动剑",
      "events": [
        {
          "slot": "2/1",
          "kind": "projectile",
          "ms": 178.0,
          "ref": "wave_runner",
          "source": "EXTERNAL_TEST_ONLY",
          "originPx": 0,
          "speedPxPerMs": 0.375,
          "lifetimeMs": 520
        }
      ],
      "duration": 410.0,
      "visualFootDelta": 0
    },
    {
      "id": "ss_backstep_slash",
      "batch": "A",
      "name": "后跳斩",
      "events": [
        {
          "slot": "1/1",
          "kind": "lunge",
          "ms": 12.0,
          "ref": "back_30",
          "endMs": 120,
          "dx": -24,
          "source": "EXTERNAL_TEST_ONLY"
        },
        {
          "slot": "2/1",
          "kind": "hitbox",
          "ms": 166.1999969482422,
          "ref": null,
          "shape": "rect",
          "offsetX": 38,
          "offsetY": -24,
          "sizeW": 76,
          "sizeH": 36
        }
      ],
      "duration": 360.0,
      "visualFootDelta": -30
    },
    {
      "id": "ss_flow_stab",
      "batch": "B",
      "name": "流心·刺",
      "events": [
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 100.0,
          "ref": "flow_stab_thrust",
          "endMs": 230,
          "dx": 24,
          "source": "ForwardPx"
        },
        {
          "slot": "2/4",
          "kind": "hitbox",
          "ms": 165.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 58,
          "offsetY": -30,
          "sizeW": 106,
          "sizeH": 24
        }
      ],
      "duration": 380.0,
      "visualFootDelta": 53
    },
    {
      "id": "ss_flow_leap",
      "batch": "B",
      "name": "流心·跃",
      "events": [
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 100.0,
          "ref": "flow_leap_leap",
          "endMs": 280,
          "dx": 54,
          "source": "ForwardPx"
        },
        {
          "slot": "2/4",
          "kind": "hitbox",
          "ms": 244.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 39,
          "offsetY": -46,
          "sizeW": 74,
          "sizeH": 60
        }
      ],
      "duration": 590.0,
      "visualFootDelta": 90
    },
    {
      "id": "ss_breaker_rising",
      "batch": "B",
      "name": "破军升龙击",
      "events": [
        {
          "slot": "1/1",
          "kind": "lunge",
          "ms": 0.0,
          "ref": "breaker_rising_dash",
          "endMs": 120,
          "dx": 76,
          "source": "ForwardPx"
        },
        {
          "slot": "2/3",
          "kind": "hitbox",
          "ms": 200.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 35,
          "offsetY": -39,
          "sizeW": 70,
          "sizeH": 78
        }
      ],
      "duration": 610.0,
      "visualFootDelta": 72
    },
    {
      "id": "ss_flow_rise",
      "batch": "B",
      "name": "流心·升",
      "events": [
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 150.0,
          "ref": "flow_rise_rising_slash",
          "endMs": 310,
          "dx": 12,
          "source": "ForwardPx"
        },
        {
          "slot": "2/4",
          "kind": "hitbox",
          "ms": 230.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 30,
          "offsetY": -44,
          "sizeW": 54,
          "sizeH": 88
        }
      ],
      "duration": 620.0,
      "visualFootDelta": 28
    },
    {
      "id": "ss_dragon_dash",
      "batch": "B",
      "name": "猛龙断空斩",
      "events": [
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 140.0,
          "ref": "dragon_dash_dash1",
          "endMs": 290,
          "dx": 88,
          "source": "ForwardPx"
        },
        {
          "slot": "2/4",
          "kind": "hitbox",
          "ms": 260.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 40,
          "offsetY": -30,
          "sizeW": 78,
          "sizeH": 48
        },
        {
          "slot": "3/1",
          "kind": "lunge",
          "ms": 290.0,
          "ref": "dragon_dash_dash2",
          "endMs": 440,
          "dx": 72,
          "source": "ForwardPx"
        },
        {
          "slot": "3/4",
          "kind": "hitbox",
          "ms": 410.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 42,
          "offsetY": -30,
          "sizeW": 84,
          "sizeH": 52
        }
      ],
      "duration": 740.0,
      "visualFootDelta": 156
    },
    {
      "id": "ss_dragon_breaker",
      "batch": "C",
      "name": "破军斩龙击",
      "events": [
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 180.0,
          "ref": "rush_84",
          "endMs": 300,
          "dx": 84,
          "source": "DeltaXPx"
        },
        {
          "slot": "2/2",
          "kind": "hitbox",
          "ms": 240.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 34,
          "offsetY": -29,
          "sizeW": 70,
          "sizeH": 58
        },
        {
          "slot": "3/1",
          "kind": "hitbox",
          "ms": 372.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 40,
          "offsetY": -29,
          "sizeW": 80,
          "sizeH": 58
        },
        {
          "slot": "4/1",
          "kind": "hitbox",
          "ms": 642.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 36,
          "offsetY": -29,
          "sizeW": 94,
          "sizeH": 58
        }
      ],
      "duration": 860.0,
      "visualFootDelta": 84
    },
    {
      "id": "ss_air_break_draw",
      "batch": "C",
      "name": "破空拔刀斩",
      "events": [
        {
          "slot": "4/1",
          "kind": "projectile",
          "ms": 829.0,
          "ref": "single_wave",
          "source": "batch-high/replay.js",
          "originPx": 88,
          "speedPxPerMs": 0.5,
          "lifetimeMs": 360,
          "sharedWith": "4/2"
        },
        {
          "slot": "4/2",
          "kind": "hitbox",
          "ms": 829.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 44,
          "offsetY": -29,
          "sizeW": 88,
          "sizeH": 58
        }
      ],
      "duration": 1200.0,
      "visualFootDelta": 0
    },
    {
      "id": "ss_instant_slash",
      "batch": "C",
      "name": "极·神剑术（瞬斩）",
      "events": [
        {
          "slot": "2/1",
          "kind": "lunge",
          "ms": 110.0,
          "ref": "dash_112",
          "endMs": 210,
          "dx": 112,
          "source": "DeltaXPx"
        },
        {
          "slot": "2/2",
          "kind": "hitbox",
          "ms": 160.0,
          "ref": null,
          "shape": "rect",
          "offsetX": 10,
          "offsetY": -29,
          "sizeW": 150,
          "sizeH": 58
        }
      ],
      "duration": 490.0,
      "visualFootDelta": 112
    }
  ],
  "bridge": {
    "skills": 30,
    "runs": 180,
    "counts": {
      "vfx": 40,
      "hitbox": 47,
      "sfx": 45,
      "lunge": 13,
      "projectile": 2
    }
  }
};
