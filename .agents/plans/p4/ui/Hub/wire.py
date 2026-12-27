"""Only the Hub owns these anchors; run after Entry and the independent feature patches."""


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError('Missing or ambiguous UI anchor: ' + before)
    return text.replace(before, after)


def replace_block(text, start, stop, replacement):
    left = text.index(start)
    right = text.index(stop, left)
    return once(text, text[left:right], replacement)


def wire(runtime, enabled):
    atlas = runtime / 'Adventure/TownAtlas.cs'
    s = atlas.read_text('utf8')
    s = once(s, 'EchoHunt = 102 }', '''EchoHunt = 102,
            HubCharacter = 110, HubItems, HubJournal, HubShop, HubSalvage, HubAuction, HubMail, HubTrade }''')
    s = replace_block(s, '        static readonly string[] AtlasNames', '        AtlasPage atlas;', '')
    s = once(s, 'if (blocked) return false;', '''if (blocked || UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Pause))) return false;
            if (HubShortcut()) return true;''')
    s = once(s, 'if (next != AtlasPage.EchoHunt && (uint)next >= AtlasNames.Length) return;',
             'if (!HubAllowed(next)) return;')
    s = once(s, '            CancelRosterForm();', '''            HubFind(atlas)?.Close?.Invoke();
            CancelRosterForm();''')
    s = once(s, '            atlas = next;\n            Fence();', '''            atlas = next;
            Fence();
            HubFind(next)?.Open?.Invoke();''')
    s = once(s, 'if (CancelRosterForm()) { Fence();',
             'if (CancelRosterForm() || HubFind(atlas)?.Back?.Invoke() == true) { Fence();')
    s = once(s, '                else SetAtlas(AtlasPage.Closed);\n            }',
             '                else SetAtlas(AtlasPage.Closed);\n            }\n            else HubKeys();')
    focus = '            if (clearAtlasFocus) { GUI.FocusControl(null); clearAtlasFocus = false; }\n'
    s = once(s, focus, '')
    s = replace_block(s, '            for (int i = 1; i < AtlasNames.Length;',
                      '            Label(76,595,1126,StoryLine', '            if (HubMenu()) return;\n')
    s = once(s, 'Label(76,595,1126,StoryLine','Label(318,595,892,StoryLine')
    s = once(s, 'case AtlasPage.Saves: DrawSaves(area); break;', '''case AtlasPage.Saves: DrawSaves(area); break;
                    default: HubFind(atlas)?.Draw?.Invoke(area); break;''')
    atlas.write_bytes(s.encode())

    hud = runtime / 'Adventure/CampaignHud.cs'
    s = hud.read_text('utf8')
    s = once(s, '            if (bindings && bindings.IsOpen) return;',
             focus + '            if (bindings && bindings.IsOpen) return;')
    s = once(s, 'if (release && Event.current.isMouse) return;',
             'if (release && (Event.current.isMouse || Event.current.isKey && atlas != AtlasPage.Closed)) return;')
    s = once(s, 'Button(899,25,94,"手记")', 'Button(899,25,94,"任务")')
    s = once(s, 'Button(879,224,309,"冒险手记")', 'Button(879,224,309,"任务  ·  冒险手记")')
    s = once(s, 'Button(999,25,154,"冒险册",true)', 'Button(999,25,154,HubMailLabel("冒险册"),true)')
    hud.write_bytes(s.encode())

    game = runtime / 'Adventure/M4Game.cs'
    s = once(game.read_text('utf8'), '            FocusPreferences(focused);', '''            FocusPreferences(focused);
            // Losing focus cancels sensitive quotes before the next IMGUI event.
            if (!focused && HubFind(atlas)?.Close != null) SetAtlas(AtlasPage.Closed);''')
    game.write_bytes(s.encode())

    if 'Shop' in enabled:
        resident = runtime / 'Features/residents/ResidentStreet.cs'
        s = once(resident.read_text('utf8'), '            if (Button(636, 328, 232, "拜访下一位"))', '''            if (npc.id == "granny")
            {
                if (Button(636, 328, 232, "逛桂婆婆的商店")) { SetAtlas(AtlasPage.HubShop); return; }
            }
            else if (Button(636, 328, 232, "拜访下一位"))''')
        resident.write_bytes(s.encode())
