using System;
using DnfPixel.Adventure;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.MistCrossing
{
    internal sealed class MistVisit : IFerryVisit
    {
        public string MapId => FerryBoard.Mist;
        internal readonly MistVoyage Voyage;
        internal readonly MistRooms Rooms;
        readonly MistRecord record;
        readonly WorldDriver world;
        readonly InputRouter keys;
        readonly Action<MistVisit> draw;
        readonly Texture2D atlas;
        internal bool Click, Back;
        bool disposed;
        double litMs;

        internal MistVisit(Campaign game, WorldDriver world, InputRouter keys, Action<MistVisit> draw)
        {
            this.world = world; this.keys = keys; this.draw = draw;
            record = new MistRecord(game.Sides);
            Rooms = new MistRooms(game);
            try
            {
                var west = TownCanvas.Bytes("Mist/mist-west");
                var east = TownCanvas.Bytes("Mist/mist-east");
                atlas = TownCanvas.LoadMistAtlas();
                Voyage = new MistVoyage(west,east,atlas != null);
            }
            catch (Exception)
            {
                Voyage = new MistVoyage(null,null,false);
            }
        }

        public FerryExit Step(float ms)
        {
            var v = Voyage;
            if (v.Exit == Exit.Town) return FerryExit.Town;
            if (disposed || v.Exit != Exit.None) return FerryExit.Quay;
            bool pressed = Click || keys.IsPressed(Interact);
            bool back = Back || keys.IsPressed(Pause);
            bool held = keys.IsHeld(Interact);
            litMs += ms;
            if (v.Fighting)
            {
                Rooms.Step(v,ms,keys.IsPressed,keys.IsHeld,Click,Back);
                if (!v.Fighting)
                {
                    Rooms.Clear();
                    if (v.Phase == MistPhase.Record) record.Save(v);
                }
            }
            else if (v.Phase == MistPhase.Record)
            {
                if (pressed) record.Save(v);
            }
            else
            {
                if (v.Phase == MistPhase.Walk)
                    world.WalkMist(ms,keys.Axis(MoveLeft,MoveRight),keys.Axis(MoveUp,MoveDown),v.Move);
                bool test = v.Nearby() == MistSite.Lamp && pressed;
                v.Input(pressed,held,back,keys.IsPressed(Retry));
                if (test && v.LampTested) litMs = 0;
                if (v.Fighting) Rooms.Start(v);
            }
            Click = Back = false;
            return v.Exit == Exit.None ? FerryExit.Stay : FerryExit.Quay;
        }

        internal void Paint(TownCanvas canvas)
        {
            if (Event.current.type != EventType.Repaint || !atlas) return;
            var rect = new Rect(0,0,1280,720);
            void Tile(int i) => GUI.DrawTextureWithTexCoords(rect,atlas,
                new Rect((i%3)/3f,(2-i/3)/3f,1f/3f,1f/3f),true);
            Tile(0); Tile(1); Tile(2);
            Tile(3+(int)Voyage.Route);
            bool flash = Voyage.Signal == Signal.ShortFlash && world.Animate && litMs%1400 >= 320;
            Tile(6 + (Voyage.LampTested && !flash ? (int)Voyage.Signal : 0));
            canvas.DrawWalker(world,2*(int)(Voyage.X+.5),2*(int)(Voyage.Y+.5));
        }

        public void Draw()
        {
            if (!disposed && Voyage.Exit == Exit.None) draw(this);
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Voyage.Dispose(); Rooms.Clear();
            if (atlas) UnityEngine.Object.Destroy(atlas);
        }
    }
}
