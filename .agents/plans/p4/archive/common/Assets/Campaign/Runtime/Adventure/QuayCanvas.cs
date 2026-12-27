using System;
using System.Text;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        Texture2D[] pier;
        Texture2D lightAtlas, marks, smallMarks;
        internal bool LoadTravelMarks()
        {
            Texture2D Optional(string name,int w,int h)
            {
                try { return Load("Quay/" + name,w,h); }
                catch (Exception) { return null; }
            }
            lightAtlas = Optional("quay",640,640);
            marks = Optional("waymarks-24",168,48);
            smallMarks = Optional("waymarks-16",112,32);
            return lightAtlas != null;
        }
        static void Discard(params Texture2D[] images)
        {
            if (images == null) return;
            foreach (var image in images) if (image) UnityEngine.Object.Destroy(image);
        }
        void DisposeQuay()
        {
            Discard(pier); Discard(lightAtlas,marks,smallMarks);
        }
        internal QuayWalk PrepareQuay()
        {
            var spec = JsonUtility.FromJson<QuayMap>(Encoding.UTF8.GetString(Bytes("Quay/bell_quay_objects")));
            var walk = new QuayWalk(spec,Bytes("Quay/bell_quay_walkmask"));
            var images = new Texture2D[4];
            string[] names = { "base", "state", "state_b", "foreground" };
            try
            {
                for (int i=0; i<images.Length; i++) images[i] = Load("Quay/bell_quay_" + names[i],640,360);
            }
            catch { Discard(images); throw; }
            if (staging != null) { staging.Images = images; return walk; }
            Discard(pier); pier = images;
            return walk;
        }
        internal TownWalkV02 PrepareTown(bool spawn)
        {
            var walk = new TownWalkV02(Bytes("broken"),Bytes("repaired"));
            if (!spawn) walk.LandWest();
            var images = new Texture2D[maps.Length];
            try
            {
                for (int i=0; i<images.Length; i++) images[i] = Load("town_" + Layers[i],1536,864);
            }
            catch { Discard(images); throw; }
            if (staging != null) { staging.Images = images; return walk; }
            Discard(maps); Array.Copy(images,maps,maps.Length);
            Discard(pier); pier = null;
            return walk;
        }
        void Mark(int gate, float x, float y, bool near, int size=48)
        {
            var image = size == 16 ? smallMarks : marks;
            if (!image) return;
            GUI.DrawTextureWithTexCoords(new Rect(Mathf.Round(x)-size/2,Mathf.Round(y)-size/2,size,size),
                image,new Rect(gate/7f,near ? 0f : .5f,1/7f,.5f),true);
        }
        internal void GuideRing(int x,int y) => Mark(QuayMap.South,x,y,false,16);
        internal void OverviewRing(int x,int y) => Mark(QuayMap.South,x,y,false,24);
        void Ring(WorldDriver world, bool near, int x, int y, int landingX, int landingY)
        {
            if (!lightAtlas || !world.Animate) return;
            void Draw(int n,int cx,int cy) => GUI.DrawTextureWithTexCoords(new Rect(cx-80,cy-120,160,160),
                lightAtlas,new Rect(n%8/8f,(7-n/8)/8f,.125f,.125f),true);
            int tick = (int)(world.Millis/100);
            Draw(world.Departing ? world.DepartureFrame : near ? 24+tick%16 : tick%24,x,y);
            if (world.ArrivalFrame >= 0) Draw(world.ArrivalFrame,landingX,landingY);
        }
        void DrawSouth(WorldDriver world, int left, int top, float scale)
        {
            if (!world.SouthRingOpen) return;
            bool near = world.Near == "south_ring";
            if (scale == 2) Ring(world,near,left+1692,top+1204,left+1564,top+1204);
            Mark(QuayMap.South,left+914*scale,top+578*scale,near,scale == 2 ? 48 : 16);
        }
        void DrawQuay(WorldDriver world)
        {
            var q = world.Quay;
            var area = new Rect(0,0,1280,720);
            GUI.DrawTexture(area,pier[0]);
            GUI.DrawTexture(area,pier[world.Animate && (int)(world.Millis/480)%2 == 1 ? 2 : 1]);
            int near = q.Nearby();
            Ring(world,near == QuayMap.Home,640,560,640,448);
            for (int i=0; i<q.Map.sites.Length; ++i)
            {
                var marker = q.Map.sites[i].marker;
                Mark(i,2*marker[0],2*marker[1],i==near);
            }
            if (q.Guide >= 0 && near != q.Guide)
            {
                int step = 0;
                var color = GUI.color;
                foreach (var point in q.Route())
                {
                    if (++step < 20 || step%8 != 0) continue;
                    int px = point%640*2, py = point/640*2;
                    GUI.color = new Color32(43,28,34,230); GUI.DrawTexture(new Rect(px-6,py-4,12,9),Texture2D.whiteTexture);
                    GUI.color = new Color32(255,213,108,255); GUI.DrawTexture(new Rect(px-4,py-2,8,5),Texture2D.whiteTexture);
                }
                GUI.color = color;
            }
            DrawWalker(world,2*(int)(q.X+.5),2*(int)(q.Y+.5));
            GUI.DrawTexture(area,pier[3]);
        }
    }
}
