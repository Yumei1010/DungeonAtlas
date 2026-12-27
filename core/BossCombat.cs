using System;

namespace DungeonAtlas;

// Analytic estimates for a connected hit. NormalIntRange bins the average of
// two independent uniform rolls into N inclusive outcomes. Integrate its
// triangular density instead of treating every integer as equally likely.
internal static class BossCombat
{
    private static double Cdf(double x) =>
        x <= 0.5 ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);

    private static double Weight(int index, int count) =>
        Cdf((index + 1.0) / count) - Cdf((double)index / count);

    public static (double Average, double Blocked, double Heavy) Incoming(
        int low, int high, int armorLow, int armorHigh)
    {
        double total = 0, blocked = 0, heavy = 0;
        for (int damage = low; damage <= high; damage++)
        {
            double attack = Weight(damage - low, high - low + 1);
            for (int armor = armorLow; armor <= armorHigh; armor++)
            {
                double probability = attack * Weight(armor - armorLow, armorHigh - armorLow + 1);
                int net = Math.Max(0, damage - armor);
                total += probability * net;
                if (net == 0) blocked += probability;
                if (net >= 10) heavy += probability;
            }
        }
        return (total, 100 * blocked, 100 * heavy);
    }

    // Some shifts (Goo's enrage) let the blow run through; others stop at a
    // hard floor. Tengu clips each blow before applying his arena transition.
    public static (int Min, int Max, double Average) Strike(
        int raw, int maxDr, int hp, int floor, int bracket, bool deferred)
    {
        if (bracket > 0)
            floor = Math.Max(floor, (hp / bracket - 1) * bracket + 1);
        int cap = deferred ? raw : hp - floor;
        int Net(int dr) => Math.Clamp(raw - dr, 0, cap);
        double total = 0;
        for (int dr = 0; dr <= maxDr; dr++)
            total += Net(dr) * Weight(dr, maxDr + 1);
        return (Net(maxDr), Net(0), total);
    }

    public static int PylonDamage(int raw) =>
        raw < 15 ? raw : 14 + (int)(Math.Sqrt(8 * (raw - 14) + 1) - 1) / 2;
}
