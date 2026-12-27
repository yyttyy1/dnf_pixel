#if UNITY_5_3_OR_NEWER
using System.Collections.Generic;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Expedition
{
    // Call from the formal raid's root OnGUI, outside any scaled group. No buttons or key polling here.
    public sealed class RaidHudUnity
    {
        readonly RaidHudCanvas canvas = new RaidHudCanvas();
        readonly Dictionary<string,Texture2D> textures = new Dictionary<string,Texture2D>();
        readonly GUIContent text = new GUIContent();
        GUIStyle label;

        public static RaidHudKeys ReadKeys(InputRouter router) => new RaidHudKeys {
            Attack = router.KeyLabel(BasicAttack), Chase = router.KeyLabel(Chase), Break = router.KeyLabel(Break),
            Guard = router.KeyLabel(Guard), Jump = router.KeyLabel(Jump), Interact = router.KeyLabel(Interact),
            Retry = router.KeyLabel(Retry), Up = router.KeyLabel(MoveUp), Down = router.KeyLabel(MoveDown),
            Left = router.KeyLabel(MoveLeft), Right = router.KeyLabel(MoveRight)
        };

        // The room owns its sampled frame. Repaints may only consume that sample, never tick it.
        public void Draw(RaidFrame sample, InputRouter keys, Font font, ExpeditionLink link = null, System.Func<Rect,bool> soloActor = null)
        {
            if (Event.current.type != EventType.Repaint) return;
            Draw(RaidHudAdapter.Project(sample, link?.LocalSeat ?? 0, ReadKeys(keys), link), font, soloActor);
        }

        public void Draw(RaidHudFrame frame, Font font, System.Func<Rect,bool> soloActor = null)
        {
            if (Event.current.type != EventType.Repaint) return;
            RaidHud.Render(frame,Screen.width,Screen.height,canvas);
            if (label == null) label = new GUIStyle(GUI.skin.label) {
                alignment = TextAnchor.MiddleCenter, clipping = TextClipping.Clip,
                padding = new RectOffset(), richText = false, wordWrap = false
            };
            label.font = font;
            var color = GUI.color; var content = GUI.contentColor; var matrix = GUI.matrix;
            try
            {
                GUI.matrix = Matrix4x4.identity;
                GUI.contentColor = Color.white;
                foreach (var c in canvas.Commands)
                {
                    var rect = new Rect(c.X,c.Y,c.Width,c.Height);
                    var rgba = new Color32((byte)(c.Color>>24),(byte)(c.Color>>16),(byte)(c.Color>>8),(byte)c.Color);
                    GUI.color = rgba;
                    if (c.Kind == RaidHudKind.Block) GUI.DrawTexture(rect,Texture2D.whiteTexture);
                    else if (c.Kind == RaidHudKind.Text)
                    {
                        GUI.color = Color.white;
                        label.normal.textColor = rgba;
                        label.fontStyle = c.Bold ? FontStyle.Bold : FontStyle.Normal;
                        label.fontSize = c.Size; text.text = c.Value;
                        while (label.fontSize>1)
                        {
                            var size = label.CalcSize(text);
                            if (size.x<=c.Width && size.y<=c.Height) break;
                            label.fontSize--;
                        }
                        GUI.Label(rect,text,label);
                    }
                    else
                    {
                        if (c.Value == "P4/duel/actors" && frame.Seats.Length == 1 && soloActor?.Invoke(rect) == true) continue;
                        if (!textures.TryGetValue(c.Value,out var sheet))
                            textures[c.Value] = sheet = Resources.Load<Texture2D>(c.Value);
                        if (!sheet) continue;
                        float w = sheet.width, h = sheet.height;
                        GUI.DrawTextureWithTexCoords(rect,sheet,new Rect((c.SourceX+(c.Flip ? c.SourceW : 0))/w,
                            1-(c.SourceY+c.SourceH)/h, (c.Flip ? -c.SourceW : c.SourceW)/w,c.SourceH/h));
                    }
                }
            }
            finally { GUI.matrix = matrix; GUI.color = color; GUI.contentColor = content; }
        }
    }
}
#endif
