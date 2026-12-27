using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedJournal
    {
        static int assertions;
        static void Require(bool condition, string reason)
        {
            if (!condition) throw new Exception(reason);
            ++assertions;
        }

        void Edge(params InputKey[] down)
        {
            UnityKeyboardAdapter.Down = down;
            world.Frame(16, false);
            UnityKeyboardAdapter.Down = Array.Empty<InputKey>();
            Require(!InputActionCatalog.All.Any(a => keys.IsPressed(a.Id)), "action leaked past page");
        }

        void Exercise(string save, bool remap)
        {
            var book = new RecordedBook(game,keys);
            if (remap)
            {
                Require(keys.Assign(Interact,InputKey.K,BindingConflictResolution.Swap).Changed,"remap interaction");
                Require(keys.Assign(SkillSlotH,InputKey.J,BindingConflictResolution.Swap).Changed,"remap skill");
            }
            var accept = keys.Profile.GetKey(Interact);
            var slot = keys.Profile.GetKey(SkillSlotH);
            string saved = File.ReadAllText(save);
            world.Shortcut(4); OpenJournal();
            Require(world.Panel == 4 && Draw() && text.Contains(Key(Interact)+"  追踪此项"),"journal did not open");
            Edge(slot, InputKey.RightArrow);
            Require(journalGroup == JournalGroup.Commission && game.Book.Slot == 0, "journal key selected slot");
            Edge(InputKey.LeftArrow);
            Edge(accept,InputKey.Escape);
            Require(world.Panel == 0 && !game.HasJournalPin,"journal escape lost priority");
            world.Shortcut(4); OpenJournal(); Edge(accept);
            Require(world.Panel == 0 && game.HasJournalPin && !game.Book.Reviewing, "pin leaked to skill");
            string lead = game.JournalLead.Id;
            world.Shortcut(3);
            Require(world.Panel == 3 && book.Draw().Contains(Key(Interact)+" 查看变更"), "skill page prompt");
            Edge(InputKey.RightArrow); Edge(InputKey.DownArrow);
            Require(game.Book.Cursor == 1 && game.Book.Slot == 1 && journalGroup == JournalGroup.Main, "skill keys toggled group");
            Edge(slot); Edge(accept);
            Require(game.Book.Reviewing && game.Book.Slot == 2 && book.Draw().Contains("确认保存"),"missing review");
            Edge(InputKey.Escape,accept);
            Require(!game.Book.Reviewing && world.Panel == 3 && saved == File.ReadAllText(save), "cancel changed loadout");
            Edge(InputKey.Escape);
            Require(world.Panel == 0 && game.Book.Cursor == 0 && game.Book.Slot == 0 && game.JournalLead.Id == lead,
                "close must reset cursor and retain tracking");
            world.Shortcut(3); Edge(slot); Edge(accept); Edge(accept);
            Require(game.P.skillLoadout.Snapshot(game.Service.CreateBuild())[2] == game.SkillChoices[0].skill.id,
                "skill confirm wrong id");
            Require(game.HasJournalPin && game.JournalLead.Id == lead && saved != File.ReadAllText(save), "commit changed lead");
            Edge(InputKey.Escape); saved = File.ReadAllText(save);
            world.Shortcut(4); OpenJournal();
            Require(Draw() && text.Contains(Key(Interact)+"  取消追踪"),"lost pinned HUD");
            Edge(accept);
            Require(!game.HasJournalPin && world.Panel == 0 && saved == File.ReadAllText(save), "unpin rewrote profile");
        }

        static void Main()
        {
            var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
                new JsonSerializerOptions { IncludeFields = true });
            foreach(var job in new[]{"swordsman","summoner"})
            foreach(bool remap in new[]{false,true})
            {
                string save = Path.GetFullPath($"{job}-{remap}.json");
                var game = new Campaign(config,save,job);
                game.Service.AddExperience(game.P,config.progression.Take(49).Sum(x=>x.expToNext));
                Require(game.Service.SaveNow(out string reason),reason);
                var ui = new RecordedJournal(game);
                Require(ui.keys.RestoreDefaults(), "reset synthetic keyboard");
                ui.Exercise(save, remap);
                var again = new Campaign(config,save,job);
                Require(!again.HasJournalPin && again.P.skillLoadout.Snapshot(again.Service.CreateBuild())[2] ==
                    game.SkillChoices[0].skill.id, "reload");
                Console.WriteLine($"PASS {job} remap={remap}: track, cancel, equip, untrack and reopen");
            }
            Console.WriteLine($"PASS shared input + HUD {assertions} assertions");
        }
    }
}
