/* Private copy of ../fx-runtime/fx.js. Replace that script, never load both. */
(() => {
  'use strict';
  const PI = Math.PI, TAU = PI * 2;
  const ramps = {
    frost: ['#24427d','#3c91e2','#85dcff','#dbfaff'],
    mist:  ['#294477','#4f9fbf','#90ffe0','#e1fff0'],
    dusk:  ['#402862','#9258ca','#d1a0ff','#f4e5ff'],
    brass: ['#914035','#ed8341','#ffd069','#fff2c5'],
    ruby:  ['#612942','#de4964','#ff9890','#ffe4d5'],
    moon:  ['#455087','#8c9cf1','#becbff','#f6f7ff']
  };
  // frozen:start
  const catalog = {
    ss_ghost_slash: {sourceId:"swordsman_ghost_slash", totalMs:570, style:{"shape":"sickle","palette":"dusk","hz":355,"ms":204},
      phases:[["gather","lab_ghost_slash_gather",0,210],["release","lab_ghost_slash_release",210,160],["recover","lab_ghost_slash_recover",370,200]], events:[
        {"segmentIndex":2,"index":1,"type":"vfx","ref":"dusk_crescent","at":0.27,"ms":253,"resource":{"kind":"detail","n":0,"brush":"dusk_crescent","anchor":"x,y","palette":"dusk","spanMs":165,"condition":"cast"}},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.39,"ms":272},
      ]},
    ss_uppercut: {sourceId:"swordsman_uppercut", totalMs:400, style:{"shape":"lift","palette":"frost","hz":735,"ms":115},
      phases:[["dip","lab_uppercut_dip",0,100],["lift","lab_uppercut_lift",100,160],["recover","lab_uppercut_recover",260,140]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.4,"ms":164},
      ]},
    ss_block: {sourceId:"swordsman_block", totalMs:520, style:{"shape":"ward","palette":"moon","hz":1404,"ms":195},
      phases:[["raise","lab_block_raise",0,60],["hold","lab_block_hold",60,340],["lower","lab_block_lower",400,120]], events:[
        {"segmentIndex":2,"index":1,"type":"sfx","ref":"steel_ready","at":0,"ms":60,"resource":{"kind":"metal","n":0,"timbre":"steel","hz":1108,"spanMs":206,"anchor":"mono","condition":"cast"}},
      ]},
    ss_thrust: {sourceId:"swordsman_thrust", totalMs:430, style:{"shape":"needle","palette":"moon","hz":965,"ms":79},
      phases:[["align","lab_thrust_align",0,90],["pierce","lab_thrust_pierce",90,210],["withdraw","lab_thrust_withdraw",300,130]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.22,"ms":136},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.78,"ms":254},
      ]},
    ss_silver_airdrop: {sourceId:"swordsman_silver_airdrop", totalMs:480, style:{"shape":"ripple","palette":"frost","hz":292,"ms":179},
      phases:[["tuck","lab_silver_airdrop_tuck",0,60],["drop","lab_silver_airdrop_drop",60,240],["land","lab_silver_airdrop_land",300,180]], events:[
        {"segmentIndex":2,"index":1,"type":"vfx","ref":"impact_ring","at":0.96,"ms":290,"resource":{"kind":"swing","n":0,"brush":"ripple","anchor":"x,ground","palette":"frost","spanMs":190,"condition":"cast"}},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.96,"ms":290},
      ]},
    ss_air_combo: {sourceId:"swordsman_air_combo", totalMs:420, style:{"shape":"wing","palette":"mist","hz":913,"ms":112},
      phases:[["reach","lab_air_combo_reach",0,60],["slash1","lab_air_combo_slash1",60,100],["slash2","lab_air_combo_slash2",160,120],["land","lab_air_combo_land",280,140]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.45,"ms":105},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.52,"ms":222},
      ]},
    ss_kazan_field: {sourceId:"swordsman_kazan_field", totalMs:440, style:{"shape":"sigil","palette":"ruby","hz":273,"ms":212},
      phases:[["plant","lab_kazan_field_plant",0,160],["mark","lab_kazan_field_mark",160,120],["release","lab_kazan_field_release",280,160]], events:[
        {"segmentIndex":2,"index":1,"type":"vfx","ref":"field_boundary","at":0.4,"ms":208,"resource":{"kind":"detail","n":0,"brush":"field_boundary","anchor":"x,ground","palette":"ruby","spanMs":232,"condition":"cast"}},
      ]},
    ss_wave_grab: {sourceId:"swordsman_wave_grab", totalMs:610, style:{"shape":"coil","palette":"moon","hz":482,"ms":140},
      phases:[["reach","lab_wave_grab_reach",0,110],["check","lab_wave_grab_check",110,90],["rotate","lab_wave_grab_rotate",200,260],["recover","lab_wave_grab_recover",460,150]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.49,"ms":154},
      ]},
    ss_crash_strike: {sourceId:"swordsman_crash_strike", totalMs:600, style:{"shape":"fault","palette":"brass","hz":163,"ms":192},
      phases:[["leap","lab_crash_strike_leap",0,170],["descend","lab_crash_strike_descend",170,120],["impact","lab_crash_strike_impact",290,110],["brace","lab_crash_strike_brace",400,200]], events:[
        {"segmentIndex":1,"index":1,"type":"lunge","ref":"forward_44","at":0.2,"ms":34},
        {"segmentIndex":3,"index":1,"type":"vfx","ref":"stone_dust","at":0.12,"ms":303,"resource":{"kind":"swing","n":0,"brush":"fault","anchor":"x+55,ground","palette":"brass","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":2,"type":"hitbox","ref":null,"at":0.12,"ms":303},
      ]},
    ss_triple_slash: {sourceId:"swordsman_triple_slash", totalMs:710, style:{"shape":"relay","palette":"frost","hz":623,"ms":112},
      phases:[["step1","lab_triple_slash_step1",0,180],["step2","lab_triple_slash_step2",180,160],["step3","lab_triple_slash_step3",340,210],["brake","lab_triple_slash_brake",550,160]], events:[
        {"segmentIndex":1,"index":1,"type":"lunge","ref":"forward_38","at":0.17,"ms":31},
        {"segmentIndex":1,"index":2,"type":"hitbox","ref":null,"at":0.58,"ms":104},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"forward_34","at":0.12,"ms":199},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.58,"ms":273},
        {"segmentIndex":3,"index":1,"type":"lunge","ref":"forward_40","at":0.15,"ms":372},
        {"segmentIndex":3,"index":2,"type":"hitbox","ref":null,"at":0.55,"ms":456},
      ]},
    ss_ground_wave: {sourceId:"swordsman_ground_wave", totalMs:410, style:{"shape":"surf","palette":"mist","hz":396,"ms":175},
      phases:[["cast","lab_ground_wave_cast",0,150],["launch","lab_ground_wave_launch",150,80],["recover","lab_ground_wave_recover",230,180]], events:[
        {"segmentIndex":2,"index":1,"type":"projectile","ref":"wave_runner","at":0.35,"ms":178},
      ]},
    ss_backstep_slash: {sourceId:"swordsman_backstep_slash", totalMs:360, style:{"shape":"hook","palette":"moon","hz":748,"ms":123},
      phases:[["recoil","lab_backstep_slash_recoil",0,120],["counter","lab_backstep_slash_counter",120,110],["land","lab_backstep_slash_land",230,130]], events:[
        {"segmentIndex":1,"index":1,"type":"lunge","ref":"back_30","at":0.1,"ms":12},
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.42,"ms":166},
      ]},
    ss_cross_cut: {sourceId:"swordsman_cross_cut", totalMs:510, style:{"shape":"plus","palette":"ruby","hz":831,"ms":120},
      phases:[["prepare","lab_cross_cut_prepare",0,100],["horizontal","lab_cross_cut_horizontal",100,110],["vertical","lab_cross_cut_vertical",210,140],["recover","lab_cross_cut_recover",350,160]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.52,"ms":157},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.45,"ms":273},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"cross_joint","at":0.54,"ms":286,"resource":{"kind":"detail","n":0,"brush":"cross_joint","anchor":"x,y","palette":"ruby","spanMs":165,"condition":"cast"}},
      ]},
    ss_li_gui: {sourceId:"swordsman_li_gui", totalMs:610, style:{"shape":"fan","palette":"moon","hz":798,"ms":88},
      phases:[["ready","li_gui_ready",0,90],["slash1","li_gui_slash1",90,110],["slash2","li_gui_slash2",200,120],["slash3","li_gui_slash3",320,130],["recovery","li_gui_recovery",450,160]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_li_gui","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":798,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"sfx","ref":"blade.skill.release.swordsman_li_gui","at":0.8,"ms":178,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":798,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":2,"type":"vfx","ref":"blade.skill.release.swordsman_li_gui","at":0.8,"ms":178,"resource":{"kind":"swing","n":0,"brush":"fan","anchor":"x,y + tip","palette":"moon","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"hitbox","ref":null,"at":0.8,"ms":178},
        {"segmentIndex":3,"index":1,"type":"sfx","ref":"blade.skill.release.swordsman_li_gui","at":0.5,"ms":260,"resource":{"kind":"swing","n":1,"timbre":"blade","hz":820.344,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"blade.skill.release.swordsman_li_gui","at":0.5,"ms":260,"resource":{"kind":"swing","n":1,"brush":"fan","anchor":"x,y + tip","palette":"moon","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"hitbox","ref":null,"at":0.5,"ms":260},
        {"segmentIndex":4,"index":1,"type":"sfx","ref":"blade.skill.release.swordsman_li_gui","at":0.6,"ms":398,"resource":{"kind":"swing","n":2,"timbre":"blade","hz":842.688,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":4,"index":2,"type":"vfx","ref":"blade.skill.release.swordsman_li_gui","at":0.6,"ms":398,"resource":{"kind":"swing","n":2,"brush":"fan","anchor":"x,y + tip","palette":"moon","spanMs":207,"condition":"cast"}},
        {"segmentIndex":4,"index":3,"type":"hitbox","ref":null,"at":0.6,"ms":398},
      ]},
    ss_moon_slash: {sourceId:"swordsman_moon_slash", totalMs:530, style:{"shape":"halo","palette":"moon","hz":1049,"ms":148},
      phases:[["draw","lab_moon_slash_draw",0,80],["side","lab_moon_slash_side",80,120],["arc","lab_moon_slash_arc",200,160],["settle","lab_moon_slash_settle",360,170]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.4,"ms":128},
        {"segmentIndex":3,"index":1,"type":"vfx","ref":"silver_arc","at":0.28,"ms":245,"resource":{"kind":"detail","n":0,"brush":"silver_arc","anchor":"x,y","palette":"moon","spanMs":165,"condition":"cast"}},
        {"segmentIndex":3,"index":2,"type":"hitbox","ref":null,"at":0.51,"ms":282},
      ]},
    ss_flow_stance: {sourceId:"swordsman_flow_stance", totalMs:400, style:{"shape":"pool","palette":"mist","hz":617,"ms":193},
      phases:[["enter","flow_stance_enter",0,90],["stance","flow_stance_stance",90,220],["exit","flow_stance_exit",310,90]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_flow_stance","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":617,"spanMs":104,"anchor":"mono","condition":"cast"}},
      ]},
    ss_flow_stab: {sourceId:"swordsman_flow_stab", totalMs:380, style:{"shape":"lance","palette":"mist","hz":1092,"ms":116},
      phases:[["enter","flow_stab_enter",0,100],["thrust","flow_stab_thrust",100,130],["recovery","flow_stab_recovery",230,150]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_flow_stab","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":1092,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"flow_stab_thrust","at":0,"ms":100},
        {"segmentIndex":2,"index":2,"type":"sfx","ref":"blade.skill.release.swordsman_flow_stab","at":0.5,"ms":165,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":1092,"spanMs":116,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"blade.skill.release.swordsman_flow_stab","at":0.5,"ms":165,"resource":{"kind":"swing","n":0,"brush":"lance","anchor":"x,y + tip","palette":"mist","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"hitbox","ref":null,"at":0.5,"ms":165},
      ]},
    ss_soul_grip: {sourceId:"swordsman_soul_grip", totalMs:560, style:{"shape":"clasp","palette":"ruby","hz":218,"ms":163},
      phases:[["reach","lab_soul_grip_reach",0,100],["check","lab_soul_grip_check",100,110],["burst","lab_soul_grip_burst",210,170],["settle","lab_soul_grip_settle",380,180]], events:[
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.39,"ms":143},
        {"segmentIndex":3,"index":1,"type":"vfx","ref":"grip_release","at":0.48,"ms":292,"resource":{"kind":"detail","n":0,"brush":"grip_release","anchor":"x,y","palette":"ruby","spanMs":165,"condition":"Hit","fromMs":143}},
      ]},
    ss_flow_leap: {sourceId:"swordsman_flow_leap", totalMs:590, style:{"shape":"plume","palette":"mist","hz":859,"ms":145},
      phases:[["crouch","flow_leap_crouch",0,100],["leap","flow_leap_leap",100,180],["descend","flow_leap_descend",280,170],["recovery","flow_leap_recovery",450,140]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_flow_leap","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":859,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"flow_leap_leap","at":0,"ms":100},
        {"segmentIndex":2,"index":2,"type":"sfx","ref":"blade.skill.release.swordsman_flow_leap","at":0.8,"ms":244,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":859,"spanMs":145,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"blade.skill.release.swordsman_flow_leap","at":0.8,"ms":244,"resource":{"kind":"swing","n":0,"brush":"plume","anchor":"x,y + tip","palette":"mist","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"hitbox","ref":null,"at":0.8,"ms":244},
      ]},
    ss_breaker_rising: {sourceId:"swordsman_breaker_rising", totalMs:610, style:{"shape":"tower","palette":"brass","hz":423,"ms":176},
      phases:[["dash","breaker_rising_dash",0,120],["lift","breaker_rising_lift",120,160],["slam","breaker_rising_slam",280,150],["recovery","breaker_rising_recovery",430,180]], events:[
        {"segmentIndex":1,"index":1,"type":"lunge","ref":"breaker_rising_dash","at":0,"ms":0},
        {"segmentIndex":1,"index":2,"type":"sfx","ref":"blade.skill.windup.swordsman_breaker_rising","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":423,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"sfx","ref":"blade.skill.release.swordsman_breaker_rising","at":0.5,"ms":200,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":423,"spanMs":176,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":2,"type":"vfx","ref":"blade.skill.release.swordsman_breaker_rising","at":0.5,"ms":200,"resource":{"kind":"swing","n":0,"brush":"tower","anchor":"x,y + tip + x+34,ground","palette":"brass","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"hitbox","ref":null,"at":0.5,"ms":200},
      ]},
    ss_flow_rise: {sourceId:"swordsman_flow_rise", totalMs:620, style:{"shape":"spring","palette":"mist","hz":722,"ms":160},
      phases:[["charge","flow_rise_charge",0,150],["rising_slash","flow_rise_rising_slash",150,160],["fall","flow_rise_fall",310,160],["recovery","flow_rise_recovery",470,150]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_flow_rise","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":722,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"flow_rise_rising_slash","at":0,"ms":150},
        {"segmentIndex":2,"index":2,"type":"sfx","ref":"blade.skill.release.swordsman_flow_rise","at":0.5,"ms":230,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":722,"spanMs":160,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"blade.skill.release.swordsman_flow_rise","at":0.5,"ms":230,"resource":{"kind":"swing","n":0,"brush":"spring","anchor":"x,y + tip + x,ground","palette":"mist","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"hitbox","ref":null,"at":0.5,"ms":230},
      ]},
    ss_draw_slash: {sourceId:"swordsman_draw_slash", totalMs:579, style:{"shape":"horizon","palette":"frost","hz":890,"ms":184},
      phases:[["sheath","draw_slash_sheath",0,110],["draw","draw_slash_draw",110,139],["arc","draw_slash_arc",249,160],["recovery","draw_slash_recovery",409,170]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_draw_slash","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":890,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"sfx","ref":"blade.skill.release.swordsman_draw_slash","at":0,"ms":249,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":890,"spanMs":184,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"blade.skill.release.swordsman_draw_slash","at":0,"ms":249,"resource":{"kind":"swing","n":0,"brush":"horizon","anchor":"x,y + tip","palette":"frost","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"hitbox","ref":null,"at":0,"ms":249},
      ]},
    ss_dragon_dash: {sourceId:"swordsman_dragon_dash", totalMs:740, style:{"shape":"wake","palette":"frost","hz":512,"ms":137},
      phases:[["charge","dragon_dash_charge",0,140],["dash1","dragon_dash_dash1",140,150],["dash2","dragon_dash_dash2",290,150],["brake","dragon_dash_brake",440,120],["recovery","dragon_dash_recovery",560,180]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"blade.skill.windup.swordsman_dragon_dash","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":512,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"dragon_dash_dash1","at":0,"ms":140},
        {"segmentIndex":2,"index":2,"type":"sfx","ref":"blade.skill.release.swordsman_dragon_dash","at":0.8,"ms":260,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":512,"spanMs":137,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"blade.skill.release.swordsman_dragon_dash","at":0.8,"ms":260,"resource":{"kind":"swing","n":0,"brush":"wake","anchor":"x,y + tip","palette":"frost","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"hitbox","ref":null,"at":0.8,"ms":260},
        {"segmentIndex":3,"index":1,"type":"lunge","ref":"dragon_dash_dash2","at":0,"ms":290},
        {"segmentIndex":3,"index":2,"type":"sfx","ref":"blade.skill.release.swordsman_dragon_dash","at":0.8,"ms":410,"resource":{"kind":"swing","n":1,"timbre":"blade","hz":526.336,"spanMs":137,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"vfx","ref":"blade.skill.release.swordsman_dragon_dash","at":0.8,"ms":410,"resource":{"kind":"swing","n":1,"brush":"wake","anchor":"x,y + tip","palette":"frost","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":4,"type":"hitbox","ref":null,"at":0.8,"ms":410},
      ]},
    ss_dragon_breaker: {sourceId:"swordsman_dragon_breaker", totalMs:860, style:{"shape":"split","palette":"brass","hz":301,"ms":195},
      phases:[["brace","opt_c_dragon_breaker_brace",0,180],["rush","opt_c_dragon_breaker_rush",180,120],["rise","opt_c_dragon_breaker_rise",300,180],["land","opt_c_dragon_breaker_land",480,180],["recovery","opt_c_dragon_breaker_recovery",660,200]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"dragon_breaker_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":301,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"rush_84","at":0,"ms":180},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.5,"ms":240},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"dragon_breaker_arc_2_60","at":0.5,"ms":240,"resource":{"kind":"swing","n":0,"brush":"split","anchor":"x,y + tip + x+62,ground","palette":"brass","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"sfx","ref":"dragon_breaker_swing","at":0.5,"ms":240,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":301,"spanMs":195,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.4,"ms":372},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"dragon_breaker_arc_3_72","at":0.4,"ms":372,"resource":{"kind":"swing","n":1,"brush":"split","anchor":"x,y + tip + x+62,ground","palette":"brass","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"sfx","ref":"dragon_breaker_swing","at":0.4,"ms":372,"resource":{"kind":"swing","n":1,"timbre":"blade","hz":309.428,"spanMs":195,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":4,"index":1,"type":"hitbox","ref":null,"at":0.9,"ms":642},
        {"segmentIndex":4,"index":2,"type":"vfx","ref":"dragon_breaker_arc_4_162","at":0.9,"ms":642,"resource":{"kind":"swing","n":2,"brush":"split","anchor":"x,y + tip + x+62,ground","palette":"brass","spanMs":207,"condition":"cast"}},
        {"segmentIndex":4,"index":3,"type":"sfx","ref":"dragon_breaker_swing","at":0.9,"ms":642,"resource":{"kind":"swing","n":2,"timbre":"blade","hz":317.856,"spanMs":195,"anchor":"mono","condition":"cast"}},
      ]},
    ss_phantom_sword_dance: {sourceId:"swordsman_phantom_sword_dance", totalMs:1260, style:{"shape":"shuttle","palette":"moon","hz":982,"ms":88},
      phases:[["stance","opt_c_phantom_sword_dance_stance",0,180],["flurry","opt_c_phantom_sword_dance_flurry",180,600],["finish","opt_c_phantom_sword_dance_finish",780,220],["recovery","opt_c_phantom_sword_dance_recovery",1000,260]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"phantom_sword_dance_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":982,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"hitbox","ref":null,"at":0.1,"ms":240},
        {"segmentIndex":2,"index":2,"type":"vfx","ref":"phantom_sword_dance_arc_2_60","at":0.1,"ms":240,"resource":{"kind":"swing","n":0,"brush":"shuttle","anchor":"x,y + tip","palette":"moon","spanMs":140,"condition":"cast"}},
        {"segmentIndex":2,"index":3,"type":"sfx","ref":"phantom_sword_dance_swing","at":0.1,"ms":240,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":982,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"hitbox","ref":null,"at":0.3,"ms":360},
        {"segmentIndex":2,"index":5,"type":"vfx","ref":"phantom_sword_dance_arc_2_180","at":0.3,"ms":360,"resource":{"kind":"swing","n":1,"brush":"shuttle","anchor":"x,y + tip","palette":"moon","spanMs":140,"condition":"cast"}},
        {"segmentIndex":2,"index":6,"type":"sfx","ref":"phantom_sword_dance_swing","at":0.3,"ms":360,"resource":{"kind":"swing","n":1,"timbre":"blade","hz":1009.496,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":7,"type":"hitbox","ref":null,"at":0.5,"ms":480},
        {"segmentIndex":2,"index":8,"type":"vfx","ref":"phantom_sword_dance_arc_2_300","at":0.5,"ms":480,"resource":{"kind":"swing","n":2,"brush":"shuttle","anchor":"x,y + tip","palette":"moon","spanMs":140,"condition":"cast"}},
        {"segmentIndex":2,"index":9,"type":"sfx","ref":"phantom_sword_dance_swing","at":0.5,"ms":480,"resource":{"kind":"swing","n":2,"timbre":"blade","hz":1036.992,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":10,"type":"hitbox","ref":null,"at":0.7,"ms":600},
        {"segmentIndex":2,"index":11,"type":"vfx","ref":"phantom_sword_dance_arc_2_420","at":0.7,"ms":600,"resource":{"kind":"swing","n":3,"brush":"shuttle","anchor":"x,y + tip","palette":"moon","spanMs":140,"condition":"cast"}},
        {"segmentIndex":2,"index":12,"type":"sfx","ref":"phantom_sword_dance_swing","at":0.7,"ms":600,"resource":{"kind":"swing","n":3,"timbre":"blade","hz":1064.488,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":13,"type":"hitbox","ref":null,"at":0.9,"ms":720},
        {"segmentIndex":2,"index":14,"type":"vfx","ref":"phantom_sword_dance_arc_2_540","at":0.9,"ms":720,"resource":{"kind":"swing","n":4,"brush":"shuttle","anchor":"x,y + tip","palette":"moon","spanMs":140,"condition":"cast"}},
        {"segmentIndex":2,"index":15,"type":"sfx","ref":"phantom_sword_dance_swing","at":0.9,"ms":720,"resource":{"kind":"swing","n":4,"timbre":"blade","hz":1091.9840000000002,"spanMs":88,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.45454545454545453,"ms":880},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"phantom_sword_dance_arc_3_100","at":0.45454545454545453,"ms":880,"resource":{"kind":"swing","n":5,"brush":"shuttle","anchor":"x,y + tip","palette":"moon","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"sfx","ref":"phantom_sword_dance_swing","at":0.45454545454545453,"ms":880,"resource":{"kind":"swing","n":5,"timbre":"blade","hz":1119.48,"spanMs":88,"anchor":"mono","condition":"cast"}},
      ]},
    ss_meteor_fall: {sourceId:"swordsman_meteor_fall", totalMs:1020, style:{"shape":"rain","palette":"frost","hz":1183,"ms":146},
      phases:[["spring","opt_c_meteor_fall_spring",0,160],["rain","opt_c_meteor_fall_rain",160,480],["landing","opt_c_meteor_fall_landing",640,200],["recovery","opt_c_meteor_fall_recovery",840,180]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"meteor_fall_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":1183,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"vfx","ref":"rain_marks","at":0,"ms":160,"resource":{"kind":"detail","n":0,"brush":"rain_marks","anchor":"targetX,ground","palette":"frost","spanMs":165,"condition":"cast"}},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.16666666666666666,"ms":240},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"meteor_fall_arc_2_80","at":0.16666666666666666,"ms":240,"resource":{"kind":"swing","n":0,"brush":"rain","anchor":"targetX,ground","palette":"frost","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"sfx","ref":"meteor_fall_swing","at":0.16666666666666666,"ms":240,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":1183,"spanMs":146,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":5,"type":"hitbox","ref":null,"at":0.5,"ms":400},
        {"segmentIndex":2,"index":6,"type":"vfx","ref":"meteor_fall_arc_2_240","at":0.5,"ms":400,"resource":{"kind":"swing","n":1,"brush":"rain","anchor":"targetX,ground","palette":"frost","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":7,"type":"sfx","ref":"meteor_fall_swing","at":0.5,"ms":400,"resource":{"kind":"swing","n":1,"timbre":"blade","hz":1216.124,"spanMs":146,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":8,"type":"hitbox","ref":null,"at":0.8333333333333334,"ms":560},
        {"segmentIndex":2,"index":9,"type":"vfx","ref":"meteor_fall_arc_2_400","at":0.8333333333333334,"ms":560,"resource":{"kind":"swing","n":2,"brush":"rain","anchor":"targetX,ground","palette":"frost","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":10,"type":"sfx","ref":"meteor_fall_swing","at":0.8333333333333334,"ms":560,"resource":{"kind":"swing","n":2,"timbre":"blade","hz":1249.248,"spanMs":146,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.95,"ms":830},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"meteor_fall_arc_3_190","at":0.95,"ms":830,"resource":{"kind":"swing","n":3,"brush":"rain","anchor":"targetX,ground","palette":"frost","spanMs":190,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"sfx","ref":"meteor_fall_swing","at":0.95,"ms":830,"resource":{"kind":"swing","n":3,"timbre":"blade","hz":1282.372,"spanMs":146,"anchor":"mono","condition":"cast"}},
      ]},
    ss_air_break_draw: {sourceId:"swordsman_air_break_draw", totalMs:1200, style:{"shape":"breaker","palette":"frost","hz":391,"ms":268},
      phases:[["ready","opt_c_air_break_draw_ready",0,200],["coil","opt_c_air_break_draw_coil",200,280],["hold","opt_c_air_break_draw_hold",480,220],["draw","opt_c_air_break_draw_draw",700,280],["settle","opt_c_air_break_draw_settle",980,220]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"air_break_draw_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":391,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":4,"index":1,"type":"projectile","ref":"single_wave","at":0.4607142857142857,"ms":829},
        {"segmentIndex":4,"index":2,"type":"hitbox","ref":null,"at":0.4607142857142857,"ms":829},
        {"segmentIndex":4,"index":3,"type":"vfx","ref":"air_break_draw_arc_4_129","at":0.4607142857142857,"ms":829,"resource":{"kind":"swing","n":0,"brush":"breaker","anchor":"x,y + tip","palette":"frost","spanMs":300,"condition":"cast"}},
        {"segmentIndex":4,"index":4,"type":"sfx","ref":"air_break_draw_swing","at":0.4607142857142857,"ms":829,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":391,"spanMs":268,"anchor":"mono","condition":"cast"}},
      ]},
    ss_extreme_break_slash: {sourceId:"swordsman_extreme_break_slash", totalMs:820, style:{"shape":"prism","palette":"moon","hz":554,"ms":211},
      phases:[["focus","opt_c_extreme_break_slash_focus",0,280],["pulse","opt_c_extreme_break_slash_pulse",280,120],["break_slash","opt_c_extreme_break_slash_break_slash",400,180],["recovery","opt_c_extreme_break_slash_recovery",580,240]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"extreme_break_slash_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":554,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"vfx","ref":"converge","at":0,"ms":280,"resource":{"kind":"detail","n":0,"brush":"converge","anchor":"targetX,targetY-58","palette":"moon","spanMs":165,"condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.3,"ms":454},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"extreme_break_slash_arc_3_54","at":0.3,"ms":454,"resource":{"kind":"swing","n":0,"brush":"prism","anchor":"targetX,targetY-58","palette":"moon","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"sfx","ref":"extreme_break_slash_swing","at":0.3,"ms":454,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":554,"spanMs":211,"anchor":"mono","condition":"cast"}},
      ]},
    ss_instant_slash: {sourceId:"swordsman_instant_slash", totalMs:490, style:{"shape":"flash","palette":"mist","hz":1498,"ms":134},
      phases:[["ready","opt_c_instant_slash_ready",0,110],["lunge","opt_c_instant_slash_lunge",110,100],["brake","opt_c_instant_slash_brake",210,100],["recovery","opt_c_instant_slash_recovery",310,180]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"instant_slash_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":1498,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"lunge","ref":"dash_112","at":0,"ms":110},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.5,"ms":160},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"instant_slash_arc_2_50","at":0.5,"ms":160,"resource":{"kind":"swing","n":0,"brush":"flash","anchor":"x,y + tip","palette":"mist","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"sfx","ref":"instant_slash_swing","at":0.5,"ms":160,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":1498,"spanMs":134,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"vfx","ref":"echo","at":0,"ms":210,"resource":{"kind":"detail","n":0,"brush":"echo","anchor":"x,y","palette":"mist","spanMs":165,"condition":"cast"}},
      ]},
    ss_formless_cut: {sourceId:"swordsman_formless_cut", totalMs:920, style:{"shape":"seal","palette":"dusk","hz":774,"ms":170},
      phases:[["aim","opt_c_formless_cut_aim",0,150],["cross","opt_c_formless_cut_cross",150,300],["seal","opt_c_formless_cut_seal",450,240],["recovery","opt_c_formless_cut_recovery",690,230]], events:[
        {"segmentIndex":1,"index":1,"type":"sfx","ref":"formless_cut_prepare","at":0,"ms":0,"resource":{"kind":"windup","n":0,"timbre":"intake","hz":774,"spanMs":104,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":1,"type":"vfx","ref":"cross_mark","at":0,"ms":150,"resource":{"kind":"detail","n":0,"brush":"cross_mark","anchor":"targetX,targetY-58","palette":"dusk","spanMs":165,"condition":"cast"}},
        {"segmentIndex":2,"index":2,"type":"hitbox","ref":null,"at":0.2,"ms":210},
        {"segmentIndex":2,"index":3,"type":"vfx","ref":"formless_cut_arc_2_60","at":0.2,"ms":210,"resource":{"kind":"swing","n":0,"brush":"seal","anchor":"targetX,targetY-58","palette":"dusk","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":4,"type":"sfx","ref":"formless_cut_swing","at":0.2,"ms":210,"resource":{"kind":"swing","n":0,"timbre":"blade","hz":774,"spanMs":170,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":2,"index":5,"type":"hitbox","ref":null,"at":0.6,"ms":330},
        {"segmentIndex":2,"index":6,"type":"vfx","ref":"formless_cut_arc_2_180","at":0.6,"ms":330,"resource":{"kind":"swing","n":1,"brush":"seal","anchor":"targetX,targetY-58","palette":"dusk","spanMs":207,"condition":"cast"}},
        {"segmentIndex":2,"index":7,"type":"sfx","ref":"formless_cut_swing","at":0.6,"ms":330,"resource":{"kind":"swing","n":1,"timbre":"blade","hz":795.672,"spanMs":170,"anchor":"mono","condition":"cast"}},
        {"segmentIndex":3,"index":1,"type":"hitbox","ref":null,"at":0.6,"ms":594},
        {"segmentIndex":3,"index":2,"type":"vfx","ref":"formless_cut_arc_3_144","at":0.6,"ms":594,"resource":{"kind":"swing","n":2,"brush":"seal","anchor":"targetX,targetY-58","palette":"dusk","spanMs":207,"condition":"cast"}},
        {"segmentIndex":3,"index":3,"type":"sfx","ref":"formless_cut_swing","at":0.6,"ms":594,"resource":{"kind":"swing","n":2,"timbre":"blade","hz":817.344,"spanMs":170,"anchor":"mono","condition":"cast"}},
      ]},
  };
  // frozen:end

  function check(ok,key) {
    if(!ok) throw Error('Missing or mismatched preview binding: '+key);
  }
  function entry(id) {
    check(typeof id==='string' && Object.hasOwn(catalog,id),id);
    return catalog[id];
  }
  function lookup({id,segmentIndex,index,type,ref}) {
    const event=entry(id).events.find(e=>e.segmentIndex===segmentIndex && e.index===index &&
      e.type===type && e.ref===ref && e.resource);
    check(event,`${id}/${segmentIndex}:${index}/${type}/${ref}`);
    return {id,segmentIndex,index,type,ref,ms:event.ms,...event.resource,source:'exact'};
  }

  // Resolve *every* key first. Only then fill unoccupied lanes at each preview tick.
  function plan({id,skill}) {
    const row=entry(id);
    check(skill?.id===id && skill.sourceId===row.sourceId && skill.totalMs===row.totalMs,id+'/source');
    check(Array.isArray(skill.phases) && skill.phases.length===row.phases.length,id+'/segments');
    row.phases.forEach(([name,anim,t,d],i)=>{
      const p=skill.phases[i];
      check(p?.id===name && p.anim===anim && p.startMs===t && p.durationMs===d,id+'/segment'+(i+1));
    });
    check(Array.isArray(skill.events) && row.events.length===skill.events.length,id+'/events');
    const ticks=new Map();
    row.events.forEach((e,i)=>{
      const a=skill.events[i];
      check(a?.active===true && e.segmentIndex===a.segmentIndex && e.index===a.index &&
        e.type===a.type && (a.ref??null)===e.ref && e.at===a.at,`${id}/${e.segmentIndex}:${e.index}`);
      const group=ticks.get(e.ms)??{ms:e.ms,events:[],hints:[]};
      group.events.push(e.type);
      if(e.resource) {
        check(!group[e.type],id+'/duplicate '+e.type+' at '+e.ms);
        group[e.type]=lookup({...a,id});
      }
      ticks.set(e.ms,group);
    });
    const {shape,palette,hz,ms:span}=row.style;
    let ordinal=0;
    const ordered=[...ticks.values()].sort((a,b)=>a.ms-b.ms);
    for(const tick of ordered) {
      const {ms,events}=tick, remaining=row.totalMs-ms;
      const hint=(kind,brush,anchor,spanMs,n=0)=>({source:'generic',type:'vfx',ms,kind,brush,anchor,
        palette,spanMs:Math.min(remaining,spanMs),n,condition:'cast'});
      const sound=(kind,spanMs,n=0)=>({source:'generic',type:'sfx',ms,kind,n,spanMs,
        hz:hz*(1+n*.028),timbre:kind==='step'?'foot':'blade',anchor:'mono',condition:'cast'});
      if(events.includes('hitbox')) {
        const n=ordinal++;
        tick.vfx??=hint('swing',shape,'x,y + tip',207,n);
        tick.sfx??=sound('swing',span,n);
        if(!n)tick.hints.push({...hint('glint','intake','hand',165),ms:ms-165,spanMs:165});
      } else if(events.includes('projectile')) {
        tick.vfx??=hint('wave',shape,'x,ground',232);
        tick.sfx??=sound('wave',span);
      }
      if(events.includes('lunge')) {
        tick.vfx??=hint('step',id==='ss_backstep_slash'?'back':'forward','x,y',135);
        tick.sfx??=sound('step',61);
      }
      if(tick.sfx?.kind==='windup') {
        const pool=shape==='pool';
        tick.hints.push(hint('windup',pool?'pool':'spark',pool?'x,ground':'hand',pool?remaining:120));
      }
      if(tick.sfx?.kind==='metal')tick.vfx??=hint('detail','steel_ready','x,y',remaining);
      if(tick.vfx?.brush==='field_boundary')tick.sfx??=sound('detail',span);
    }
    return ordered;
  }

  const resultRank = {PlayerHurt:1, Hit:2, Interrupted:3, Blocked:4, PerfectBlocked:5,
    BreakFailed:6, SkillFailed:7, SkillCancelled:8, PlayerInterrupted:9};
  function confirmed(results) {
    const ticks = new Map();
    for (const r of results || []) {
      if (!Object.hasOwn(resultRank, r.type) || !Number.isFinite(r.ms) || r.ms < 0) continue;
      const tick = Math.round(r.ms), old = ticks.get(tick);
      if (!old || resultRank[r.type] > resultRank[old.kind]) ticks.set(tick,{ms:tick,kind:r.type});
    }
    return [...ticks.values()].sort((a,b) => a.ms-b.ms);
  }

  // Pure pixel brush. Thin, discrete, tapered ribbons are stamped along a quadratic spine.
  function paint(g, f, style, cues, results, total, solo) {
    const c = ramps[style.palette], now = f.ms, x = f.x, y = f.y, ground = f.targetY ?? 259;
    const tx = f.targetX ?? 448, ty = ground - 58, hx = f.handX ?? x+24, hy = f.handY ?? y-56;
    const tipX = f.tipX ?? x+119, tipY = f.tipY ?? y-71;
    const white = '#ffffff';
    function dot(a,b,width,height,colour,alpha=1) {
      if (alpha <= 0 || width <= 0 || height <= 0) return;
      g.globalAlpha = Math.min(1,alpha);
      g.fillStyle = colour;
      g.fillRect(Math.round(a),Math.round(b),Math.ceil(width),Math.ceil(height));
    }
    function star(a,b,r,k,p=c) {
      const s = Math.max(1,Math.round(r/3));
      dot(a-2*s,b-2*s,4*s,4*s,p[1],k*.2);
      dot(a-r*1.5,b-1,r*3,2,p[2],k); dot(a-1,b-r,2,2*r,p[2],k);
      dot(a-s,b-s,2*s,2*s,white,k);
    }
    function ribbon(ax,ay,bx,by,bend,width,k,p=c,heat=1) {
      const dx=bx-ax, dy=by-ay, len=Math.hypot(dx,dy)||1;
      const nx=-dy/len, ny=dx/len, steps=Math.ceil(len + Math.abs(bend)*2);
      // Hard colour bands. Keep the dark rim on one side of the hot edge.
      function band(size, thickness, tint, opacity, start, end) {
        g.fillStyle=tint; g.globalAlpha=Math.min(1,opacity);
        for(let i=Math.floor(steps*start);i<=steps*end;i+=2) {
          const t=i/steps, w=4*t*(1-t), r=width*w*(.45+.55*t)*size;
          const a=ax+t*dx+nx*bend*w, b=ay+t*dy+ny*bend*w;
          const sx=Math.abs(nx)*r+thickness, sy=Math.abs(ny)*r+thickness;
          g.fillRect(Math.round(a-sx),Math.round(b-sy),Math.ceil(2*sx),Math.ceil(2*sy));
        }
      }
      band(1.12,1.5,p[0],k*.63,0,1);
      band(.82,1,p[1],k,.01,.98);
      band(.54,1,p[2],k,.065,.97);
      band(.24,1,heat>.5?white:p[3],k*heat,.19,.91);
    }
    function ring(a,b,r,h,k,p=c,angle=0,span=TAU) {
      const steps=Math.ceil(Math.max(r,h)*span/2);
      for(let i=0;i<=steps;i++) {
        const th=angle+span*i/steps;
        const xx=a+r*Math.cos(th), yy=b+h*Math.sin(th);
        dot(xx-1,yy,3,3,p[1],k*.65);
        dot(xx,yy-1,2,2,i%11<8?p[2]:p[3],k);
      }
    }
    function scatter(a,b,t,count,r,k,p=c,fan=PI*1.4) {
      for(let i=0;i<count;i++) {
        const theta=-PI/2+fan*((i*.618034+.27)%1-.5), v=r*(.48+.52*((i*17+3)%19)/18);
        const l=v*t*(2-t), dx=Math.cos(theta), dy=Math.sin(theta);
        const xx=a+dx*l, yy=b+dy*l+32*t*t, d=1+Math.round((1-t)*(i%5+2));
        dot(xx-2,yy-1,5,4,p[1],k*.24);
        for(let j=0;j<d;j++) dot(xx-dx*j*1.6,yy-dy*j*1.6,2,2,j?p[2]:white,k*(1-.65*j/d));
      }
    }
    function earth(a,r,t,k,heavy=false) {
      ring(a,ground-4,r,Math.max(3,.146*r),k);
      if(heavy) ring(a,ground-4,.71*r,.11*r,k*.68);
      scatter(a,ground-7,t,heavy?19:11,r+22,k,c,PI);
      for (const sign of [-1,1]) {
        const end=a+sign*r;
        ribbon(a+sign*8,ground-4,end,ground-9,sign*4,3,k);
        if(heavy) ribbon(end-sign*25,ground-6,end+sign*18,ground-38,sign*9,4,k);
      }
    }

    g.save();
    try {
      g.beginPath(); g.rect(0,0,640,308); g.clip();
      const strike = cues.find(a=>a.kind==='glint');
      // Cap a long draw's hold at a quiet hand shimmer until the final intake.
      if (strike && now>strike.ms && now<strike.ms+strike.spanMs) {
        const u=(now-strike.ms)/strike.spanMs, shape=style.shape;
        star(hx,hy,2+9*u*u,u*.85);
        if (shape==='breaker' || shape==='horizon') {
          for(let i=0;i<6;i++) {
            const a=TAU*i/6, d=(shape==='breaker'?83:46)*(1-u)+12;
            dot(hx+d*Math.cos(a),hy+.6*d*Math.sin(a),4,2,c[2],u);
          }
        }
      }
      for (const cue of cues) {
        const age=now-cue.ms;
        if (age<0) break;
        const {brush:shape,kind,n,spanMs:life}=cue;
        if(kind==='glint'||age>=life)continue;
        if(cue.condition==='Hit'&&!results.some(r=>r.kind==='Hit'&&r.ms>=cue.fromMs&&r.ms<=cue.ms))continue;
        if (kind==='windup') {
          if (shape==='pool') {
            const t=age/total;
            ring(x,ground-3,41+24*t,10+6*t,Math.sin(PI*t));
            for(let i=0;i<3;i++) {
              const a=t*3+i*TAU/3;
              star(x+53*Math.cos(a),ground-15+10*Math.sin(a)-40*t,5,Math.sin(PI*t));
            }
          } else if(age<120) star(hx,hy,5,1-age/120);
          continue;
        }
        if (kind==='step') {
          const t=age/135, d=shape==='back'?-1:1;
          if(t<1) for (let j=0;j<3;j++) {
            const b=y-12-j*16;
            ribbon(x-d*(42+j*18+t*36),b,x-d*10,b-4,2,1,1-t);
          }
          continue;
        }
        if (kind==='detail') {
          const ref=cue.brush;
          if(ref==='steel_ready') {
            const t=age/(total-cue.ms), k=Math.min(1,(1-t)*4);
            ring(x+36,y-55,38,58,k,c,-1.26,2.52);
            star(x+74,y-55,9,k);
          } else if(ref==='field_boundary') {
            const t=age/(total-cue.ms), k=Math.min(1,(1-t)*3), r=65+57*(1-(1-t)**3);
            ring(x,ground-5,r,r*.19,k); ring(x,ground-5,r*.84,r*.16,k*.72);
            for(let i=0;i<6;i++) star(x+r*Math.cos(i*PI/3),ground-6+r*.19*Math.sin(i*PI/3),6,k);
          } else if (age<165) {
            const t=age/165, k=1-t;
            if(ref==='dusk_crescent') ribbon(x+55,y-134,x+146,y-24,-46,10,k);
            if(ref==='cross_joint') star(x+96,y-62,14,k);
            if(ref==='silver_arc') ring(x+55,y-62,76,68,k,c,-1.8,3.1);
            if(ref==='grip_release') scatter(x+92,y-56,t,20,96,k);
            if(ref==='echo') ribbon(x-178,y-36,x+154,y-78,4,3,k*.6);
            if(ref==='rain_marks') for(const a of [tx-75,tx,tx+75]) ring(a,ground,30,6,k);
            if(ref==='cross_mark') for(const d of [-1,1]) ribbon(tx-d*45,ty-50,tx+d*45,ty+50,0,2,k);
            if(ref==='converge') for(let i=0;i<7;i++) {
              const a=i*TAU/7, r=104*(1-t)+12;
              ribbon(tx+r*Math.cos(a),ty+r*Math.sin(a),tx+(r+23)*Math.cos(a),ty+(r+23)*Math.sin(a),2,2,1-k);
            }
          }
          continue;
        }
        const t=age/life, out=1-(1-t)**3, k=Math.min(1,(1-t)*1.25);
        const a=x+48, b=y-62, z=x+100, s=n%2?-1:1;
        const cut=(x0,y0,x1,y1,bend,width,fade=1)=>ribbon(x0,y0,x1,y1,bend,width*(1-.6*t),fade*k,c,1-t);
        switch(shape) {
          case 'sickle': cut(x-15,b-55,z+69,b+39,-49,11); break;
          case 'lift': cut(a,b+48,z+9,b-79,42,7); break;
          case 'needle': case 'lance': {
            const r=shape==='lance'?220:157;
            cut(a,b+6*s,a+r,b+6*s-9,0,5);
            cut(a+33,b+6*s-6,a+r-24,b+6*s-10,-3,2);
            if(shape==='lance') ring(a+r*out,b-4,10,28,k);
            break;
          }
          case 'ripple': earth(x,42+95*out,t,k); cut(x-5,ground-119,x+3,ground,0,5); break;
          case 'wing': cut(x-17,b-51*s,z+44,b+37*s,-49*s,6); break;
          case 'coil': cut(a,b+18,z+32,b-10,-26,5);
            if(results.some(r=>r.kind==='Hit'&&r.ms>=cue.ms)) ring(z,b,48,39,k,c,t*5,4.5);
            break;
          case 'fault': earth(z-45,54+111*out,t,k,true); break;
          case 'relay': cut(x-64,b-30*s,z+42,b+27*s,-31*s,5+n); break;
          case 'surf': {
            const l=x+58+304*t;
            cut(l-72,ground-3,l+20,ground-44,16,9);
            cut(l-24,ground-64,l+24,ground-5,-18,6);
            scatter(l-31,ground-9,t,7,47,k); break;
          }
          case 'hook': cut(z+51,b-47,a,b+48,-36,5); break;
          case 'plus': if(!n) cut(x+18,b,z+97,b,0,5); else cut(z,b-75,z,b+54,0,6); break;
          case 'fan': cut(x+2,b-54*s,z+64,b+38*s,-46*s,n===2?10:5); break;
          case 'halo': if(!n) cut(a,b+14,z+58,b+14,20,4); else cut(a,b+44,a+12,b-91,94,7); break;
          case 'clasp': for(const sign of [-1,1]) cut(a,b+sign*37,z+18,b+sign*6,-6*sign,4); break;
          case 'plume': for(let j=0;j<3;j++) cut(x-52,b-18*j,z+48-j*14,b+73-j*27,-39,6-j,1-j*.2); break;
          case 'tower': cut(x-26,y-9,z+18,y-147,57,10); earth(z-66,88*out,t,k*.8); break;
          case 'spring': cut(x-19,y+14,z-20,y-143,65,7); ring(x,ground-7,42+37*out,14,k); break;
          case 'horizon': case 'breaker': {
            const big=shape==='breaker', end=x+(big?354:259);
            cut(x-76,b+2,end,b-5,16,big?10:6);
            cut(x-35,b+4,end-42,b+1,-17,3,.7);
            star(end,b-5,15*(1-t),k);
            if(big) {
              const front=x+98+272*t;
              cut(front-36,b-95,front-30,b+77,-50,9);
              cut(front-84,b-83,front-61,b+62,-56,4,.72);
              scatter(front,b,t,18,86,k);
            }
            break;
          }
          case 'wake': for(let j=0;j<3;j++) cut(x-146,b+j*15*s,z+63,b-26*s,31*s,7-j*2,1-j*.23); break;
          case 'split':
            if(n===0) cut(x-60,b+18,z+58,b-30,12,7);
            if(n===1) cut(x+30,y-4,x+49,y-173,98,9);
            if(n===2) {
              earth(z-38,42+93*out,t,k);
              for(const sign of [-1,1]) {
                const edge=z-38+sign*(57+36*out);
                cut(edge,ground-111+52*t,z-38,ground-3,-sign*27,8);
                cut(edge+sign*21,ground-78+48*t,z-32,ground-7,-sign*21,3,.71);
              }
            }
            break;
          case 'shuttle':
            if(n<5) cut(x-16,b+(64-9*n)*s,z+104,b-(41+5*n)*s,24*s,4+n*.7);
            else for(let j=0;j<3;j++) cut(x-11,b-68+j*18,z+161,b+17+j*12,-30,9-j*2);
            break;
          case 'rain': {
            const u=tx+(n-1)*75;
            if(n<3){ cut(u+55,38,u,ground-6,-5,6); ring(u,ground-4,21+47*out,9,k); }
            else {
              earth(tx,94+77*out,t,k,true);
              for(let j=-2;j<=2;j++) {
                const a=tx+j*52, v=ground-146+Math.abs(j)*43+74*t;
                cut(a+21,v,a,ground-5,0,j?3:7,.91);
                star(a,ground-5,j?6:10,k);
              }
            }
            break;
          }
          case 'prism': for(let j=0;j<4;j++) {
            const m=j*PI/4+.3, h=105-8*j;
            cut(tx-h*Math.cos(m),ty-h*Math.sin(m),tx+h*Math.cos(m),ty+h*Math.sin(m),8,6-j);
          } break;
          case 'flash': cut(Math.max(5,x-198),b+33,z+118,b-38,0,6); cut(x-147,b+33,z+133,b-42,-7,2); break;
          case 'seal': if(n<2) cut(tx-76*s,ty-79,tx+76*s,ty+68,-9*s,6);
            else {ring(tx,ty,68*out,68*out,k); cut(tx,ty-118,tx,ty+70,2,9);} break;
        }
        if(!['fault','ripple','surf','seal','prism','rain'].includes(shape)) {
          if(age<57) star(tipX,tipY,10*(1-age/57),k);
          scatter(tipX,tipY,t,7,48,k);
        }
      }
      if(solo)return; // Isolated probes consume conditions but never add the shared result layer.
      for (const r of results) {
        const t=(now-r.ms)/152, k=1-t;
        if(t<0||t>=1) continue;
        const guard=r.kind==='Blocked'||r.kind==='PerfectBlocked', fail=r.kind==='BreakFailed';
        if(guard || fail) {
          const p=fail?ramps.ruby:r.kind==='PerfectBlocked'?ramps.brass:ramps.moon;
          for(const d of [-1,1]) ribbon(tx-23+d*10,ty-33,tx-23+(fail?-d:d)*10,ty+33,0,3,k,p);
          if(r.kind==='PerfectBlocked') ring(tx-23,ty,22+t*33,22+t*33,k,p);
        } else {
          const hurt=r.kind==='PlayerHurt', power=r.kind==='Interrupted';
          const u=hurt?x:tx,v=hurt?y-52:ty,p=hurt?ramps.ruby:power?ramps.brass:c;
          star(u,v,(power?23:13)*k,k,p); scatter(u,v,t,power?21:12,power?102:53,k,p,TAU);
        }
      }
    } finally { g.restore(); }
  }

  // Build band-limited noise swishes, damped metal and short thuds. One source per cue.
  function soundBuffer(ac, cue) {
    let {hz,spanMs:span}=cue;
    const kind=cue.kind, ready=cue.timbre==='intake', step=cue.timbre==='foot';
    const hard=kind==='Hit'||kind==='Interrupted', dull=kind==='BreakFailed'||kind==='PlayerHurt';
    const metal=kind==='PerfectBlocked'||kind==='Blocked'||cue.timbre==='steel';
    const rate=ac.sampleRate;
    if(dull||hard) {hz=dull?114:kind==='Hit'?198:305; span=dull?116:149;}
    if(metal&&!cue.timbre) {hz=kind==='PerfectBlocked'?1782:1108;span=kind==='Blocked'?109:206;}
    const buf=ac.createBuffer(1,Math.ceil(rate*span/1000),rate), pcm=buf.getChannelData(0);
    let seed=Math.round(hz*123+span*197),low=0, mid=0, phase=0;
    for(let i=0;i<pcm.length;i++) {
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const u=i/(pcm.length-1), sec=i/rate, hiss=seed/2147483648-1;
      low+=(hiss-low)*.065; mid+=(hiss-mid)*Math.min(.81,(.18+hz/2490)*(1-u*.66));
      const env=Math.min(1,sec*(ready?105:950))*(1-u)**2;
      phase+=TAU*hz/rate*(metal?1:ready?.43+u:1.7-u*1.36);
      const ring=(Math.sin(phase)+.47*Math.sin(phase*2.386)+.24*Math.sin(phase*4.12))/1.71;
      const mix=metal?.75*ring+.25*(mid-low):dull||hard?.62*Math.sin(phase)+.78*mid:
        step?low*1.7:(mid-low)*1.55+low*.44+ring*(ready?.28:.21);
      pcm[i]=env*(ready||step?.082:.19)*Math.tanh(mix*1.6);
    }
    return buf;
  }

  function create(options) {
    const ticks=plan(options);
    return playback(options.id,ticks,false,structuredClone(options.skill.previewResults??[]));
  }
  function isolate(key) {
    const cue=lookup(key);
    return playback(cue.id,[{[cue.type]:cue,hints:[]}],true,[]);
  }
  function playback(id,ticks,solo,preset) {
    const {style,totalMs:total}=entry(id);
    const visuals=ticks.flatMap(t=>[...t.hints,t.vfx]).filter(Boolean).sort((a,b)=>a.ms-b.ms);
    const sounds=ticks.map(t=>t.sfx).filter(Boolean);
    const buffers=new Map(), voices=new Map();
    let ac=null,dead=false,cycle=null,previous=-1,lastHurt=-Infinity,aborted=false;
    function stop(key) {
      const v=voices.get(key);
      if(v) {
        v.onended=null;
        try {v.stop(); v.disconnect();} catch { /* already stopped */ }
        voices.delete(key);
      }
    }
    function hush() {for(const key of voices.keys())stop(key);}
    function close() {
      hush(); buffers.clear();
      try {ac?.close()?.catch(()=>{});} catch { /* unavailable output */ }
      ac=null;
    }
    function unlock() {
      if(dead || window.navigator?.userActivation?.isActive===false) return false;
      try {
        ac ??= new (window.AudioContext || window.webkitAudioContext)();
        const live=ac;
        if(ac.state==='suspended') ac.resume()?.catch(()=>{ if(live===ac)close(); });
        return true;
      } catch { close(); return false; }
    }
    function play(cue,lane) {
      const key=[cue.kind,cue.timbre,cue.hz,cue.spanMs].join(':');
      try {
        if(!buffers.has(key)) buffers.set(key,soundBuffer(ac,cue));
        stop(lane);
        const voice=ac.createBufferSource();
        voice.buffer=buffers.get(key); voice.connect(ac.destination);
        voices.set(lane,voice);
        voice.onended=()=>{voice.disconnect(); if(voices.get(lane)===voice)voices.delete(lane);};
        voice.start();
      } catch {close();}
    }
    function draw(ctx,frame) {
      if(dead) return;
      const {ms,playing,sound,muted,seek}=frame, lap=frame.cycle??frame.loop??0;
      const fresh=lap!==cycle, reverse=!fresh&&ms<previous;
      const from=fresh?-1:Math.max(previous,frame.prevMs??previous);
      if(fresh||reverse||seek) { hush(); lastHurt=-Infinity; }
      if(fresh)aborted=false;
      cycle=lap; previous=ms;
      const results=confirmed(frame.results??preset).filter(r=>r.ms<=ms);
      if(frame.cancelled||frame.failed||results.some(r=>resultRank[r.kind]>=7))aborted=true;
      if(ms<0||ms>=total||aborted) {
        hush(); return;
      }
      if(frame.effects!==false) paint(ctx,frame,style,visuals,results,total,solo);
      if(!playing||!sound||muted||seek||reverse||!ac) {hush();return;}
      if(ms<=from) return;
      const crossed=r=>r.ms>from&&r.ms<=ms;
      // No catch-up burst after a suspended tab. Explicit results supersede same-tick swishes.
      const result=!solo && results.filter(crossed).at(-1);
      if(result) {
        if(result.kind==='PlayerHurt'&&result.ms-lastHurt<85)return;
        if(result.kind==='PlayerHurt')lastHurt=result.ms;
        stop('action'); play(result,'result'); return;
      }
      const cue=sounds.filter(crossed).at(-1);
      if(cue) play(cue,'action');
    }
    return {draw,unlock,destroy(){dead=true;close();}};
  }
  window.SwordFX=Object.freeze({create,isolate,resolve:lookup,plan});
})();
