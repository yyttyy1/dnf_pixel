// Compiled only in the disposable Player. All photos are its own final frame buffer.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static int qaPoseIndex;
        static string qaClip;
        int qaMask, qaRepaints, qaSeenThemes, qaLureFrames, qaNoticeCases, qaMeshSamples;
        readonly HashSet<string> qaShots = new HashSet<string>();
        readonly HashSet<string> qaClipped = new HashSet<string>();
        readonly List<string> qaText = new List<string>();
        readonly HashSet<string> qaRooms = new HashSet<string>();
        readonly HashSet<string> qaMoves = new HashSet<string>();
        readonly Rect[] qaSlots = new Rect[10];
        string qaRoom;
        int qaRoomStart;
        int QaAge => Time.frameCount - qaRoomStart;
        string QaTheme => fightTabs[fightTheme];

        internal static void QaPose(string clip,int index) { qaClip=clip; qaPoseIndex=index; }

        bool QaBody(SpriteRenderer[] layers)
        {
            var hand=layers.FirstOrDefault(x=>x.name=="Weapon");
            if (!hand || !hand.sprite || !hand.sprite.texture) return false;
            var group=hand.transform.parent;
            Require(Math.Abs(group.localScale.x-LayeredHeroSprites.SwordsmanScale)<.0001f &&
                group.localScale.y==group.localScale.x,"unexpected scale");
            var mesh=group.GetComponentsInChildren<MeshRenderer>().FirstOrDefault(x=>x.enabled && x.name=="Body deformed");
            var body=layers.FirstOrDefault(x=>x.name=="Body");
            if (mesh)
            {
                var props=new MaterialPropertyBlock();
                mesh.GetPropertyBlock(props);
                var shape=mesh.GetComponent<MeshFilter>().sharedMesh;
                ++qaMeshSamples;
                return !body && mesh.sharedMaterial && props.GetTexture("_MainTex") && shape &&
                       shape.vertexCount>4 && mesh.bounds.size.x>0 && mesh.bounds.size.y>0;
            }
            return body && body.sprite && body.sprite.texture;
        }

        // Only use the town's existing, atomic equip path. No changes to XP or unlocks.
        void QaLoadout()
        {
            Require(fightTheme==0,"HUD did not reset at process start");
            if (task!="chapter3" && task!="chapter4") return;
            var expected=new[]{"swordsman_whirlwind","swordsman_parry","swordsman_skyfall"};
            for(int i=0;i<(task=="chapter3"?1:3);++i)
            {
                var slot=Campaign.Slots[i];
                var current=game.P.skillLoadout.Resolve(slot,game.Service.CreateBuild());
                if(current!=expected[i]) Require(game.SetSkill(slot,current,expected[i]),game.Message);
            }
            CheckSaved();
            Trace("QA_EQUIP "+string.Join(",",game.P.skillLoadout.Snapshot(game.Service.CreateBuild())));
        }

        // Inject only the return value of the tab/hover test in this QA copy. No pointer movement.
        bool QaPickTheme(int wanted)
        {
            if(Event.current.type!=EventType.Repaint) return false;
            var id=game.Battle.EncounterId;
            if(id!=qaRoom) { qaRoomStart=Time.frameCount; qaRoom=id; }
            int target=QaAge<8 ? 0 : QaAge<16 ? 1 : QaAge<24 ? 2 : (wins+QaAge/96)%3;
            if (wanted!=target || fightTheme==target) return false;
            Trace($"QA_TAB injected={wanted} room={id} time={game.Battle.ElapsedMs:F0}");
            return true;
        }

        void QaBeginHud() { qaMask=0; qaText.Clear(); }
        bool QaHover(int index,int x,int y,int w,int h)
        {
            Require(index>=0 && index<10 && (qaMask&(1<<index))==0,"duplicate slot");
            var r=new Rect(x,y,w,h);
            Require(x>=0 && y>=0 && x+w<=1280 && y+h<=720,"out of bounds slot");
            for(int i=0;i<10;++i) if((qaMask&(1<<i))!=0) Require(!qaSlots[i].Overlaps(r),"overlapping slots");
            qaMask|=1<<index;
            qaSlots[index]=r;
            return wins==0 && QaAge<24 && QaAge%8==6 && index==fightRead.Slots.Length-1;
        }

        void QaText(int x,int y,int w,int h,string source,string drawn)
        {
            if (source!=drawn && qaClipped.Add(source)) Trace($"QA_CLIPPED {source} => {drawn}");
            if (y>=117 && y<=217) qaText.Add(drawn);
        }

        void QaObserveHud(FightRead f)
        {
            ++qaRepaints;
            var b=game.Battle;
            qaSeenThemes|=1<<fightTheme;
            int expected=task=="chapter4"?10:task=="chapter3"?8:7;
            Require(qaMask==(1<<expected)-1 && f.Slots.Length==expected,"missing or extra HUD slot");
            Require(f.Hp==b.Hp && f.MaxHp==b.MaxHp && f.Mp==b.Mp && f.MaxMp==b.MaxMp && f.Level==game.P.level,
                "HUD vitals mismatch");
            Require(f.Target==null ? !b.Enemies.Any(e=>e.IsAlive) : f.Target.IsAlive && f.Target.Health==f.Life &&
                f.Target.MaxHealth==f.MaxLife && (!b.Enemies.Any(e=>e.IsAlive && e.Definition.kind=="boss") || f.Boss),
                "target mismatch");
            foreach(var slot in f.Slots)
                Require(slot.Ready>=0 && slot.Ready<=1 && !(slot.Disabled && slot.Active) && slot.Note!="0.0" &&
                    slot.Key==InputKeyCatalog.DisplayName(keys.Profile.GetKey(slot.Action)),"slot state "+slot.Name);
            if (qaRooms.Add(qaRoom+"-"+QaTheme))
                Trace($"QA_HUD {qaRoom} theme={QaTheme} slots={f.Slots.Length} keys="+string.Join(",",f.Slots.Select(s=>s.Key)));
            if (wins==0 && QaAge<24 && QaAge%8==3) QaPhoto("slots-"+expected+"-"+QaTheme);
            if (wins==0 && QaAge<24 && QaAge%8==6)
            {
                Require(hoverSlot==expected-1,"missing slot hover");
                QaPhoto("hover-"+QaTheme);
            }
            if (QaAge==27) QaPhoto(qaRoom+"-walk");
            if (b.Enemies.Any(e=>e.IsAlive && e.IsWarning && e.WarningProgress>.48f)) QaPhoto(qaRoom+"-warn");
            if (qaRoom=="C1-04")
            {
                if (b.BellPreview && qaText.Any(x=>x.Contains("金线"))) QaPhoto("bell-preview");
                if (b.BellStep!=GateBellStep.None && qaText.Count>0)
                {
                    ++qaNoticeCases;
                    QaPhoto("bell-"+b.BellStep);
                }
            }
            if (b.Hp<b.MaxHp*.20f) QaPhoto("low-hp");
            if (b.IsJumping && b.JumpHeight>35) QaPhoto(b.Windborne?"highjump":"jump");
            if (b.Action!=CombatAction.None && b.SegmentId!="windup" && b.SegmentId!="recovery" &&
                b.SegmentId!="dash" && b.SegmentId!="draw" && b.ActionProgress>.33f)
            {
                string move=b.EquippedSkillId??b.Action.ToString();
                if (b.Traversing) move+="-"+b.Crossing;
                if(qaMoves.Add(move))
                {
                    CheckSceneSprites(false);
                    QaPhoto("action-"+move);
                }
                if (f.Combo>=3) QaPhoto("combo-"+QaTheme);
            }
        }

        bool QaFightInput()
        {
            var b=game.Battle;
            if (task=="fresh" && retries==0 && age<92)
            {
                if (age==4) Press(Q);
                else if (age==30) Press(C);
                else if (age==73) Press(D);
                return true;
            }
            if (b.EncounterId=="C1-04" && retries==0)
            {
                if (b.BellStep==GateBellStep.Lure)
                {
                    ++qaLureFrames;
                    if (Math.Abs(b.Y-b.BellY)>6) Press(b.Y>b.BellY?UpArrow:DownArrow);
                    return true;
                }
                if (b.BellStep==GateBellStep.Locked && qaLureFrames>0)
                {
                    if (Math.Abs(b.Y-b.BellY)<65) Press(b.BellY>500?UpArrow:DownArrow);
                    return true;
                }
            }
            if (task=="chapter2" && b.EncounterId=="C2-03" && retries==0) return true;
            if (task=="chapter3" && wins==0 && retries==0 && age<87)
            {
                if(age==25 || b.LinkRemaining>0 && age%2==0) Press(RightArrow, E);
                return true;
            }
            if (task=="chapter4" && wins==0 && retries==0 && age<133)
            {
                if (age==30) Press(F);
                else if (age==84) Press(H);
                return true;
            }
            return false;
        }

        void QaTrialFrame()
        {
            if (game.Cleared) QaPhoto("victory");
            else if (game.Trial.Sample!=null && game.Trial.Sample.LocalTick>=20) QaPhoto("cue-"+game.Trial.Sample.Step);
        }

        void QaPhoto(string name)
        {
            name=task+"-"+name;
            if (!qaShots.Add(name)) return;
            var b=game.Battle;
            Trace($"QA_FRAME {name} theme={QaTheme} room={b?.EncounterId} hero={qaClip}/{qaPoseIndex} hp={b?.Hp} mp={b?.Mp} atk={b?.Action} seg={b?.SegmentId} ms={b?.ElapsedMs:F0} text={string.Join(" | ",qaText)}");
            StartCoroutine(QaWritePng(name));
        }

        IEnumerator QaWritePng(string name)
        {
            yield return new WaitForEndOfFrame();
            var t=new Texture2D(Screen.width,Screen.height,TextureFormat.RGB24,false);
            try
            {
                t.ReadPixels(new Rect(0,0,t.width,t.height),0,0,false);
                t.Apply(false,false);
                File.WriteAllBytes(Path.Combine(TestUserRoot(),"..",name+".png"),t.EncodeToPNG());
            }
            finally { Destroy(t); }
        }

        void QaFinish()
        {
            if (wins>0)
            {
                Require(qaRepaints>0 && qaSeenThemes==7 && qaRooms.Count>=wins*3,"missing HUD repaint");
                Require(qaMeshSamples>0,"missing deformed body samples");
            }
            if (task=="extend") Require(qaNoticeCases>0,"no bell cues");
            if (task=="chapter2") Require(retries>=1,"expected a loss/retry");
            if (task=="readfinal" && game.P.skillLoadout.Snapshot(game.Service.CreateBuild()).Any(x=>x!=null))
                Require(game.P.skillLoadout.Snapshot(game.Service.CreateBuild()).All(x=>x!=null),"lost a skill slot");
            Trace($"QA_DONE wins={wins} retries={retries} hud={qaRepaints} themes={qaSeenThemes} rooms={qaRooms.Count} mesh={qaMeshSamples} notices={qaNoticeCases} clipped={qaClipped.Count} moves={string.Join(",",qaMoves)}");
        }
    }
}
