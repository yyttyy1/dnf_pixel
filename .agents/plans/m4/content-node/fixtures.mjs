// In-memory source CSVs use only the audited columns. No Unity assets or exports are written.
export const valid = {
  frames: ['Art/combo_a.png', 'Art/combo_b.png'],
  csv: {
    Animation: '\uFEFFId,Frames,Note\r\nwindup,combo_a,"第一行,""起手""\r\n第二行"\r\nstrike,combo_b,收势',
    Skill: 'Id\ncombo',
    SkillSegment: 'SkillId,Index,Id,Anim,Chain\ncombo,1,start,windup,next\ncombo,2,hit,strike,end',
    SkillEvent: 'SkillId,SegmentIndex,Index\ncombo,2,1',
    Enemy: 'Id,Attacks\nguard,charge',
    EnemyAttack: 'Id,EnemyId\ncharge,guard',
    CharacterProgression: 'Id,Level,Unlocks\nlv1,1,skill.combo|recipe.forge',
    Item: `Id,Kind,RequiredLevel,EffectIds,RecipeId
worn_sword,equipment,1,,
blade,equipment,1,power,forge
ore,material,1,,
charm,equipment,1,,`,
    Modifier: 'Id\npower',
    Recipe: 'Id,OutputItem,MaterialCosts,UnlockFlag\nforge,blade,ore:2,recipe.forge',
    Enhancement: 'FromLevel,ToLevel,MaterialCosts\n0,1,ore:1',
    DungeonRoom: 'Id,Layer,RequiredLevel,RequiredFlag\nr1,1,1,',
    DropTable: `Id,Room,EntryKind,Entry,Weight,Quantity,Guarantee,FirstClearOnly
xp1,1,xp,xp,1,10,1,1
ore1,1,item,ore,1,3,1,1`,
    WorldArea: 'Id\ntown',
    WorldInteractable: `Id,Area,RequirementKind,RequirementValue,RequirementAmount,RequirementFlag,OutcomeFlag
board,town,none,,0,,board.open`,
    WorldRoute: 'Id,Area,Layer,RequiredFlag,EntryFlag\nmain,town,1,board.open,',
    Quest: 'Id,EntryId,ResultFlag,RewardId\npatrol,board,patrol.done,q1',
    Reward: `Id,RewardId,EntryKind,Entry,Quantity
xp,q1,xp,xp,20
gift,q1,item,charm,1`,
  },
};

export function changed(replacements) {
  const input = structuredClone(valid);
  for (const [table, change] of Object.entries(replacements)) {
    if (change === null) delete input.csv[table];
    else {
      const [from, to] = change;
      if (!input.csv[table].includes(from)) throw new Error(`fixture 无此内容：${table}.${from}`);
      input.csv[table] = input.csv[table].replace(from, to);
    }
  }
  return input;
}

export const unknown = changed({
  Animation: ['combo_b', 'missing_frame'],
  SkillSegment: ['hit,strike', 'hit,bad_animation'],
  SkillEvent: ['combo,2', 'combo,3'],
  DropTable: ['ore1,1,item,ore', 'ore1,9,item,coal'],
  Recipe: ['ore:2', 'blade:2'],
  WorldRoute: ['main,town,1', 'main,town,2'],
});

export const noOutput = changed({
  Quest: ['patrol.done,q1', ',absent'],
  Reward: ['charm,1', 'charm,0'],
});
