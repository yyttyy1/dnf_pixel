using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        ChorusPage chorus;
        internal ChorusPage Chorus => chorus ??= new ChorusPage(this);
    }

    // The three switches belong to this character session. They do not teach a skill,
    // alter any F/G/H ID, or change the move list sent to an expedition partner.
    internal sealed class ChorusPage
    {
        readonly Campaign game;
        int choices;
        internal bool Open { get; private set; }
        internal int Row { get; private set; }
        internal Action Bind;
        internal ChorusPage(Campaign owner) { game = owner; }
        bool CanChange => game.Summoner && !game.InRoom && !game.Pending && !game.Trail.Active;
        internal bool Selected(int pet) => (choices & (1 << pet)) != 0;
        internal void Close() { Open = false; Row = 0; }
        internal void Show() { if (CanChange && !game.Book.Reviewing) Open = true; }

        internal void Unequipped(string id)
        {
            for (int i = 0; i < 3; ++i)
                if (PetVariantBook.Skill(i) == id) choices &= ~(1 << i);
        }

        internal void Pick(int row)
        {
            if (!CanChange || !Open || row < 0 || row > 3) return;
            Row = row;
            if (row == 0) { Bind?.Invoke(); return; }
            int pet = row - 1;
            var build = game.Service.CreateBuild();
            string id = PetVariantBook.Skill(pet);
            if (!build.HasUnlockedSkill(id) || Array.IndexOf(game.P.skillLoadout.Snapshot(build), id) < 0)
            {
                Close();
                game.Book.Locate(id);
                game.Message = "请先在技能页学会并装入" + game.Service.Catalog.Config.Skill(id).name + "。";
                return;
            }
            choices ^= 1 << pet;
            game.Message = Selected(pet) ? PetVariantBook.Name(pet) + " · " + PetVariantBook.Hint(pet) :
                "已恢复原招 · " + game.Service.Catalog.Config.Skill(id).name;
            game.Sound("Loadout");
        }

        internal bool Handle(Func<InputActionId, bool> down)
        {
            if (!Open)
            {
                if (down(Pause) || !down(BasicAttack) || !CanChange || game.Book.Reviewing) return false;
                Show();
                return true;
            }
            if (down(Pause) || down(BasicAttack)) Close();
            else if (down(MoveUp)) Row = (Row + 3) % 4;
            else if (down(MoveDown)) Row = (Row + 1) % 4;
            else if (down(Interact)) Pick(Row);
            return true;
        }

        internal bool Chapter => game.Summoner && game.Battle?.Summon != null && !game.InTrial &&
            game.Echo == null && game.Practice == null && Array.Exists(game.Service.Catalog.Config.chapterRooms,
                row => row.nodeId == game.Battle.EncounterId);

        internal void Begin()
        {
            if (!Chapter) return;
            var battle = game.Battle;
            int mask = 0;
            for (int pet = 0; pet < 3; ++pet)
                if (Selected(pet))
                    for (int i = 0; i < Campaign.Slots.Length; ++i)
                        if (battle.SummonSlot(i) == PetVariantBook.Skill(pet)) mask |= 1 << pet;
            battle.EnablePetVariants(mask);
            battle.EnableTidehart(game.P.level);
        }
    }
}
