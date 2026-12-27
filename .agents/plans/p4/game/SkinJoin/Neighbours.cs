// Test-only: original V13 driver, roster, maps, conversations and appearance UI.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Move only the synthetic camera to put every speaker on screen, once on either side.
        void CameraAt(int index, int offset)
        {
            var person=ResidentStories.People[index];
            foreach (var (name,value) in new[]{("X",person.x),("Y",person.y+offset)})
                typeof(TownWalkV02).GetProperty(name,BindingFlags.Instance|BindingFlags.NonPublic)
                    .SetValue(world.Nav,(double)value);
        }

        Texture2D StreetFrame(int index, int frame, bool front, bool expectClothes)
        {
            Clear();
            Time.unscaledTimeAsDouble=(frame+.25)*.120;
            var lens=world.Nav.Lens;
            var person=ResidentStories.People[index];
            var r=ResidentStreet.Footprint(lens,index);
            Check(r.x+64==(person.x-lens.X)*2 && r.y+116==(person.y-lens.Y)*2 && r.width==128 && r.height==128,"footpoint");
            ResidentStreet.Draw(world,!front);
            Check(!GUI.calls.Any(c=>c.r.Equals(r)),"wrong depth");
            ResidentStreet.Draw(world,front);
            var call=GUI.calls.Single(c=>c.r.Equals(r));
            Check(call.uv.Equals(new Rect((frame+3*index)%24/24f,0,1f/24,1)),"frame, UV or phase");
            var slot=ResidentModSlot.Find(person.id,ResidentStreet.DefaultSkin(person.id));
            var pack=ResidentModView.Store.Selected(slot);
            Check(expectClothes ? pack!=null && call.t.pixels==pack.Pixels : call.t==ResidentStreet.Art(index,false),"wrong resident");
            return call.t;
        }

        void Talk(int index)
        {
            var r=ResidentStreet.Footprint(world.Nav.Lens,index);
            Event.current.mousePosition=r.center;
            Check(ResidentClick() && residentIndex==index && !residentModsOpen,"interactive resident");
            SetAtlas(AtlasPage.Residents); Frame();
            var person=ResidentStories.People[index];
            Check(labels.Contains(person.name+"  ·  "+person.role) && labels.Contains(person.place) &&
                  GUI.draws.Contains(ResidentStreet.Art(index,true)),"speaker/portrait mismatch");
        }

        void RecoverResident(string dir)
        {
            var slot=ResidentModSlot.Find("granny","03B");
            var guard=ResidentModSlot.Find("guard","06B");
            var file=Path.Combine(LocalClothesRoot,"Mods","Residents","ginkgo-tea","f23.png");
            var choice=Path.Combine(dir,"granny-03B-idle.txt");
            var original=File.ReadAllBytes(file);
            var setting=File.ReadAllText(choice);
            CameraAt(2,-8); Talk(2); Press("居民外观");
            Check(!ResidentModView.Choose(slot,ResidentModView.Store.Selected(guard),out _),"accepted other resident");
            using(File.Open(choice+".writer",FileMode.CreateNew,FileAccess.Write,FileShare.None)) Press("恢复原版");
            File.Delete(choice+".writer");
            StreetFrame(2,23,true,true);
            File.Delete(file); Press("刷新"); StreetFrame(2,23,true,false);
            File.WriteAllBytes(file,original[..24]); Press("刷新"); StreetFrame(2,12,true,false);
            Check(File.ReadAllText(choice)==setting && residentLooks.Count==0 && ResidentModView.Store.Selected(guard)!=null,"damaged pack isolation");
            File.WriteAllBytes(file,original); Press("刷新"); StreetFrame(2,0,true,true);
            Press("衣橱"); Check(!residentModsOpen && residentSlot==null,"preview survived tab change");
            Press("返回街上");
            ResidentModView.Bind(LocalClothesRoot); StreetFrame(2,2,true,true);
            Talk(2); Press("居民外观"); Press("恢复原版"); Press("返回街上");
            ResidentModView.Bind(LocalClothesRoot); StreetFrame(2,2,true,false);
            // A missing original cannot be replaced by a valid 24-frame mod. Simulate first load.
            var figures=(Texture2D[])typeof(ResidentStreet).GetField("Figures",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
            figures[5]=null; Resources.missing="P4/idle/06B";
            CameraAt(5,-8); Clear(); ResidentStreet.Draw(world,true);
            var draw=GUI.calls.Single(c=>c.r.Equals(ResidentStreet.Footprint(world.Nav.Lens,5)));
            Check(draw.t.name=="P4/portraits/guard" && draw.uv.width==.25f && !Overlay(draw.t),"missing original did not return to portrait");
            Resources.missing=null; figures[5]=null; StreetFrame(5,2,true,true);
            Console.WriteLine("PASS resident write conflict, foreign slot, missing/corrupt last PNG, repair, rebind, persistent reset, absent 06B -> stock four-frame portrait");
        }

        void Neighbours()
        {
            string before=ProfileStamp(), gear=File.ReadAllText(Settings);
            string dir=Path.Combine(LocalClothesRoot,"settings","residents");
            Directory.CreateDirectory(dir);
            string future=Path.Combine(dir,"guard-06A-idle.txt");
            File.WriteAllText(future,"synthetic future choice");
            var hero=Appearance.Hand;
            var people=ResidentStories.People;
            var store=ResidentModView.Store;
            Check(people.Length==6 && store.Packs.Count==6 && !store.Issues.Any(),"six resident slots");
            for (int i=0; i<people.Length; ++i)
            {
                CameraAt(i,-8);
                var original=StreetFrame(i,0,true,false);
                Talk(i);
                var thread=residentThreads[i];
                Press(thread.Question);
                Check(residentAnswer && labels.Contains(thread.Reply),"reply");
                Press("居民外观");
                var slot=residentSlot;
                Check(residentLooks.Count==1 && slot.Resident==people[i].id && store.Selected(slot)==null,"preview wrote selection");
                Check(StreetFrame(i,0,true,false)==original,"preview changed street");
                Press("启用"); Press("回到交谈");
                Check(residentAnswer && thread.Equals(residentThreads[i]) && labels.Contains(thread.Reply),"story changed");
                Press("返回街上");
                foreach (int offset in new[]{-8,8})
                {
                    CameraAt(i,offset);
                    for(int n=0;n<24;n++) StreetFrame(i,n,offset<0,true);
                }
                Talk(i);
                Check(thread.Equals(residentThreads[i]) && !residentAnswer,"new conversation");
                Press("居民外观");
                int next=(i+1)%people.Length;
                Press(people[next].name+"  ·  "+ResidentStories.States[(int)residentThreads[next].Stage]);
                Check(residentIndex==next && !residentModsOpen && residentSlot==null,"stale preview");
                Press("返回街上");
            }
            Console.WriteLine("PASS six residents x two depth planes x 24 phases; footpoints, identity, original portraits, clicks, reply/stage and preview isolation");
            RecoverResident(dir);
            Check(File.ReadAllText(future)=="synthetic future choice" && ResidentModSlot.Find("guard","06A")==null,"V13 wrote festival choice");
            Check(ProfileStamp()==before && gear==File.ReadAllText(Settings) && hero.Equals(Appearance.Hand) && wornMod!=null,"cross-store write");
            Console.WriteLine("PASS V13 guard 06B; 06A choice left intact, equipment, player skin, profile and backup unchanged");
        }
    }
}
