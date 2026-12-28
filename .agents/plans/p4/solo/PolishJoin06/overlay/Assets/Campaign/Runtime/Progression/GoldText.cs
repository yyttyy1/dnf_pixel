using System;
using System.Globalization;

namespace DnfPixel.Progression
{
    // Profiles, pending auction orders, mail and trades keep a common ledger unit.
    // Denominate only at the UI boundary. Decimal covers even Int64.MinValue × 100 exactly.
    internal static class GoldText
    {
        const decimal CoinsPerUnit = 100m;

        internal static string Format(long units) =>
            (units * CoinsPerUnit).ToString("N0", CultureInfo.InvariantCulture);

        internal static string Signed(long units) => (units > 0 ? "+" : "") + Format(units);

        // For narrow HUD balances only. Truncate so a player never sees more than they own.
        internal static string Short(long units)
        {
            decimal amount = units * CoinsPerUnit;
            if (Math.Abs(amount) < 1_000_000m) return Format(units);
            string suffix = "万";
            amount /= 10_000m;
            if (Math.Abs(amount) >= 10_000m) { amount /= 10_000m; suffix = "亿"; }
            if (Math.Abs(amount) >= 10_000m) { amount /= 10_000m; suffix = "万亿"; }
            if (Math.Abs(amount) >= 10_000m) { amount /= 10_000m; suffix = "亿亿"; }
            decimal precision = Math.Abs(amount) < 100m ? 100m : Math.Abs(amount) < 1000m ? 10m : 1m;
            var value = decimal.Truncate(amount * precision) / precision;
            return value.ToString("0.##", CultureInfo.InvariantCulture) + suffix;
        }
    }
}
