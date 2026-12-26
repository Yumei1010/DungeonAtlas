using System.Linq;
using Godot;
using Row = Godot.Collections.Dictionary;

namespace DungeonAtlas;

public partial class AtlasBridge
{
    // Preserve missing values as Nil. Zero is a valid damage, resistance or requirement.
    // JSON.parse_string originally supplied floats to the detail labels (e.g. "10.0").
    private static Variant Optional(int? value) => value.HasValue ? Variant.From((double)value.Value) : default;
    private static Variant Optional(double? value) => value.HasValue ? Variant.From(value.Value) : default;
    private static Variant Optional(string? value) => value is null ? default : Variant.From(value);

    public bool HasGear(string key) => Combat.GetGear(key) is not null;

    public int[] GearLimits(string key) =>
        Combat.GetGear(key) is { } gear ? [gear.First, gear.Last] : [];

    public Row GearStats(string key, int level)
    {
        var gear = Combat.GetGear(key);
        if (gear is null || !gear.HasLevel(level)) return new();
        var value = gear.Levels[level];
        return new Row
        {
            ["min"] = value.Min, ["max"] = value.Max, ["midpoint"] = value.Midpoint,
            ["strength"] = Optional(value.Strength), ["surprise"] = Optional(value.Surprise),
            ["block_min"] = Optional(value.BlockMin), ["block_max"] = Optional(value.BlockMax),
            ["acc"] = Optional(gear.Accuracy), ["delay"] = Optional(gear.Delay),
            ["rate"] = Optional(gear.AttacksPerTurn), ["reach"] = Optional(gear.Reach),
            ["uses"] = Optional(gear.Uses), ["skill"] = Optional(gear.Skill),
            ["note"] = Optional(gear.Note), ["can_ambush"] = gear.CanAmbush
        };
    }

    public int[] GrowthCaps(string key) =>
        Combat.GetGear(key)?.Levels.Select(value => value.Max).ToArray() ?? [];

    public string[] WeaponChoices(Row items) => Combat.WeaponChoices(key =>
    {
        if (!items.TryGetValue(key, out var value)) return 0;
        var item = value.AsGodotDictionary();
        return item["group"].AsString() == "护甲" ? 0 : item["tier"].AsInt32();
    });

    public string[] SimulationEnemies() => Combat.Enemies;
    public string[] SimulationArmors() => Combat.Armors;
    public int[] SimulationLevels() => Combat.SimulationLevels;
    public int ArmorLevel(int requested) => Combat.ArmorLevel(requested);

    public Row ArmorSeries(string enemy, string armor)
    {
        var result = new Row();
        if (Combat.Series(enemy, armor) is not { } series) return result;
        foreach (var (level, value) in series)
            result[level] = new double[] { value.BlockPercent, value.MeanDamage, value.HighPercent };
        return result;
    }
}
