// Recorder only. This file and the application shell never enter the install delta.
using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.IO;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace UnityEngine
{
    partial class Texture2D
    {
        internal string name;
        internal bool image;
        internal bool LoadImage(byte[] data, bool release)
        {
            image=true;
            width=BinaryPrimitives.ReadInt32BigEndian(data.AsSpan(16));
            height=BinaryPrimitives.ReadInt32BigEndian(data.AsSpan(20));
            return release;
        }
    }
    partial struct Vector2 { public float x,y; }
    partial struct Rect
    {
        public float xMax=>x+width;
        public float yMax=>y+height;
        public float yMin { set { height+=y-value; y=value; } }
        public Vector2 center=>new Vector2{x=x+width/2,y=y+height/2};
        public bool Contains(Vector2 p)=>p.x>=x && p.x<xMax && p.y>=y && p.y<yMax;
    }
    enum ScaleMode { ScaleToFit }
    static class GUIStyle { internal static object none; }
    static class GUIContent { internal static object none; }
    static class Debug { internal static void LogWarning(string s){} }
    static class Mathf
    {
        internal static float Min(float a,float b)=>Math.Min(a,b);
        internal static float Max(float a,float b)=>Math.Max(a,b);
        internal static float Clamp(float a,float b,float c)=>Math.Clamp(a,b,c);
        internal static float Round(float a)=>(float)Math.Round(a);
    }
    static partial class GUI
    {
        internal static List<(Texture2D t,Rect r,Rect uv)> calls=new();
        internal static void Record(Rect rect,Texture2D tex,Rect uv)
        {
            if (!tex) throw new InvalidOperationException("disposed or null texture");
            draws.Add(tex); calls.Add((tex,rect,uv));
        }
        internal static void DrawTexture(Rect r, Texture2D t, ScaleMode s=default)=>Record(r,t,default);
        internal static void Label(Rect r,string text)=>throw new Exception(text);
        internal static bool Button(Rect r,object content,object style)=>r.Contains(Event.current.mousePosition);
        internal static void Clear() { calls.Clear(); draws.Clear(); }
    }
}

namespace DnfPixel.Adventure
{
    // All three stores pass through this recorder-only local directory, never a user folder.
    internal static class Environment
    {
        internal enum SpecialFolder { LocalApplicationData }
        internal static string GetFolderPath(SpecialFolder _) => Directory.GetCurrentDirectory();
    }
    sealed class WorldDriver
    {
        internal TownWalkV02 Nav;
        internal TownMotion Motion=new();
        internal sealed class Staff { public string Page="idle"; public int Slot,Face=1; }
        internal Staff SummonMotion;
        internal QuayWalk Quay;
        internal string Near, Remote;
        internal string MapId => Remote ?? Quay?.Map.mapId ?? FerryBoard.Town;
        internal bool AtQuay=>Quay!=null;
        internal WorldDriver Visual=>this;
        internal bool GuardInFestivalDress,BridgeOpen,ClockRinging,GateLit,AllLit,InnOpen,LamplighterRescued;
        internal bool Animate=true,SouthRingOpen=true,Departing,FerrySign,MirrorParty;
        internal int ArrivalFrame=-1,DepartureFrame,Millis,Look,Panel;
        internal object Rumors;
        internal LanternScene StreetLamps;
        internal void Close() { Panel=0; }
    }
    internal sealed partial class TownCanvas
    {
        sealed class Preview { internal Texture2D[] Images; }
        Preview staging;
        readonly Dictionary<int,Texture2D> landmarks=new();
        Texture2D chapterDecor;
        void DrawFerryPointer(){}
        void DrawChapterDecorations(WorldDriver world,int x,int y,float scale){}
        void DrawLandmarks(object rumors,int x,int y,float scale){}
        void ReleaseKeepsakes(){}
    }
    public sealed partial class M4Game
    {
        bool ResidentLandmark(int n)=>false;
        void SyncPanel(){}
    }
}
