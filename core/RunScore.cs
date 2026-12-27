using System;

namespace DungeonAtlas;

// Five subtotals on the rankings screen for runs started in v4.0.4.
internal readonly record struct RunScore(int Progress, int Treasure, int Exploration, int Bosses, int Quests)
{
    public int Base => Progress + Treasure + Exploration + Bosses + Quests;

    public static int ProgressPoints(int level, int depth) => Math.Min(50000, level * depth * 65);
    public static int TreasurePoints(int gold, int belongings) => Math.Min(20000, gold + belongings);

    // Each recorded regular floor counts towards N, including those that scored zero.
    // 50*N times 100%, 50%, 20% or 0% is already integral for every floor.
    public static int ExplorePoints(int full, int oneMiss, int twoMiss, int other)
    {
        int count = full + oneMiss + twoMiss + other;
        if (count > 20) throw new ArgumentOutOfRangeException(nameof(count));
        return count * (50 * full + 25 * oneMiss + 10 * twoMiss);
    }

    public static float ChallengeFactor(int count)
    {
        float factor = (float)Math.Pow(1.25, count);
        return MathF.Round(factor * 20f, MidpointRounding.AwayFromZero) / 20f;
    }

    public static float EndingFactor(int ending) => ending switch { 1 => 2f, 2 => 2.5f, _ => 1f };

    // Keep both multiplies in the same order and precision as Rankings.calculateScore.
    public int Total(int ending, int challenges) =>
        (int)(Base * (EndingFactor(ending) * ChallengeFactor(challenges)));

    public int MinimumChallenges(int ending, int target)
    {
        for (int i = 0; i <= 9; i++)
            if (Total(ending, i) >= target) return i;
        return -1;
    }
}
