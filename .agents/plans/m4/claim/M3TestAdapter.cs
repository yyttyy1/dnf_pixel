using System;
using DnfPixel.Progression;

namespace M4.ClaimPrototype
{
    // 只为现行 M3 源码运行样机。等级补丁联调时排除此文件，改用同签名的实例方法。
    internal static class M3TestAdapter
    {
        internal static int AddExperience(this ProgressionService progression, GameProfile p, int xp)
        {
            p.experience = checked(p.experience + xp);
            while (p.level < 10)
            {
                int cost = (int)progression.Catalog.Level(p.level).expToNext;
                if (cost <= 0) throw new ArgumentException("首章成长门槛无效");
                if (p.experience < cost) break;
                p.experience -= cost;
                foreach (string tag in progression.Catalog.Level(++p.level).unlocks ?? Array.Empty<string>())
                {
                    bool skill = tag.StartsWith("skill.", StringComparison.Ordinal);
                    var list = skill ? p.unlockedSkills : p.unlockedFeatures;
                    string id = skill ? tag.Substring(6) : tag;
                    if (!list.Contains(id)) list.Add(id);
                }
            }
            return xp;
        }
    }
}
