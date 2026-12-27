using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class SummonArt
    {
        readonly TideVisual.Stamp[] tideStamps = new TideVisual.Stamp[TideVisual.Capacity];

        // Hide() disables the entire pool before each draw. No game timer advances here.
        void DrawTide(BattleSimulation b)
        {
            int count = TideVisual.Sample(tideStamps,b);
            for (int i=0;i<count;i++)
            {
                var mark = tideStamps[i];
                var image = mark.Page switch
                {
                    "line" => Frame("p97/line",mark.Slot,96,96,48,32),
                    "edge" => Frame("p97/edge",mark.Slot,128,16,8,32),
                    "ford" => Frame("p97/ford",mark.Slot,ppu:64f/3),
                    "hart" => Frame("p97/hart",mark.Slot,ppu:64f/3),
                    "crest" => Frame("p97/crest",mark.Slot,ppu:64f/3),
                    "chorus" => Frame("p97/chorus",mark.Slot,ppu:64f/3),
                    _ => null
                };
                int index = 13+i;
                Place(index,image,mark.X,mark.Y,mark.Depth,mark.Left);
                var tr = layers[index].transform;
                tr.localRotation = Quaternion.Euler(0,0,mark.Angle);
                tr.localScale = new Vector3(mark.ScaleX,1,1);
            }
        }
    }
}
