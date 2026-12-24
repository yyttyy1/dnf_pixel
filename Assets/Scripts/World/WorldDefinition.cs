using System;

namespace DnfPixel.World
{
    [Serializable]
    public sealed class WorldAreaDefinition
    {
        public string id, name, palette, description, backdrop;
        public int boundsMinX, boundsMinY, boundsMaxX, boundsMaxY;
        public int entryX, entryY;
    }

    [Serializable]
    public sealed class WorldInteractableDefinition
    {
        public string id, area, kind, name, prompt;
        public int x, y;
        public string requirementKind, requirementValue, requirementFlag;
        public int requirementAmount;
        public string outcomeKind, outcomeValue, outcomeFlag;
        public string description, confirmText, successText;
    }

    [Serializable]
    public sealed class WorldRouteDefinition
    {
        public string id, area, name, requiredChoice, requiredFlag, entryFlag, mode;
        public int layer;
        public string description, successText;
    }
}
