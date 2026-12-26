using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace DungeonAtlas.Combat;

internal readonly record struct GearLevel(
    int Min, int Max, int? Strength, int? Surprise, int? BlockMin, int? BlockMax)
{
    public double Midpoint => (Min + Max) / 2.0;
}

internal sealed record Gear(
    int First, GearLevel[] Levels, double? Accuracy, double? Delay, int? Reach,
    int? Uses, string? Skill, string? Note, bool CanAmbush)
{
    public int Last => Levels.Length - 1;
    public double? AttacksPerTurn => Delay > 0 ? 1.0 / Delay : null;
    public bool HasLevel(int level) => First <= level && level <= Last;
}

internal readonly record struct ArmorResult(double BlockPercent, double MeanDamage, double HighPercent);

// Read the offline tables once. No Godot objects or JsonElements escape into the catalog.
internal sealed class CombatCatalog
{
    private readonly Dictionary<string, Gear> _gear = new(StringComparer.Ordinal);
    private readonly Dictionary<(string Enemy, string Armor), Dictionary<int, ArmorResult>> _series = new();
    public string[] Enemies { get; }
    public string[] Armors { get; }
    public int[] SimulationLevels { get; }

    public CombatCatalog(string json)
    {
        using var document = JsonDocument.Parse(json);
        foreach (var pair in document.RootElement.GetProperty("gear").EnumerateObject())
            _gear.Add(pair.Name, ReadGear(pair.Name, pair.Value));

        var levels = new SortedSet<int>();
        var enemies = new List<string>();
        var armors = new List<string>();
        foreach (var row in document.RootElement.GetProperty("sim").EnumerateArray())
        {
            var enemy = row[0].GetString() ?? throw new InvalidDataException("Missing enemy key");
            var armor = row[1].GetString() ?? throw new InvalidDataException("Missing armor key");
            var level = row[2].GetInt32();
            if (GetGear(armor)?.HasLevel(level) != true)
                throw new InvalidDataException($"Unknown armor or level for {armor} +{level}");

            if (!_series.TryGetValue((enemy, armor), out var results))
            {
                _series.Add((enemy, armor), results = new());
                if (!enemies.Contains(enemy)) enemies.Add(enemy);
                if (!armors.Contains(armor)) armors.Add(armor);
            }
            results.Add(level, new ArmorResult(row[3].GetDouble(), row[4].GetDouble(), row[5].GetDouble()));
            levels.Add(level);
        }
        Enemies = enemies.ToArray();
        Armors = armors.ToArray();
        SimulationLevels = levels.ToArray();
    }

    public Gear? GetGear(string key) => _gear.GetValueOrDefault(key);

    public IReadOnlyDictionary<int, ArmorResult>? Series(string enemy, string armor) =>
        _series.GetValueOrDefault((enemy, armor));

    // An unsupported +5 selection uses the lower +3 row, never the higher +6.
    public int ArmorLevel(int requested)
    {
        if (SimulationLevels.Length == 0) return 0;
        var index = Array.BinarySearch(SimulationLevels, requested);
        return SimulationLevels[index >= 0 ? index : Math.Max(0, ~index - 1)];
    }

    public string[] WeaponChoices(Func<string, int> tier)
    {
        // Keep the source order within a tier. TippedDart has stats but no item entry.
        var keys = _gear.Where(pair => pair.Value.First == 0 && pair.Value.Last >= 20
                && pair.Key != "TippedDart" && !Armors.Contains(pair.Key))
            .Select(pair => (Key: pair.Key, Tier: tier(pair.Key)))
            .Where(pair => pair.Tier is >= 1 and <= 5)
            .OrderBy(pair => pair.Tier)
            .Select(pair => pair.Key)
            .ToList();
        if (_gear.ContainsKey("TippedDart")) keys.Add("TippedDart");
        return keys.ToArray();
    }

    private static Gear ReadGear(string key, JsonElement item)
    {
        static int? OptionalInt(JsonElement v) => v.ValueKind == JsonValueKind.Null ? null : v.GetInt32();
        static double? OptionalDouble(JsonElement v) => v.ValueKind == JsonValueKind.Null ? null : v.GetDouble();

        var raw = item.GetProperty("levels");
        var block = item.GetProperty("block");
        // SpiritBow uses hero levels 1–30, so its first JSON element is a null sentinel.
        var first = key == "SpiritBow" ? 1 : 0;
        var levels = new GearLevel[raw.GetArrayLength()];
        for (int i = first; i < levels.Length; i++)
        {
            var row = raw[i];
            var guard = block.ValueKind == JsonValueKind.Array ? block[i] : default;
            var hasGuard = guard.ValueKind == JsonValueKind.Array;
            levels[i] = new GearLevel(row[0].GetInt32(), row[1].GetInt32(),
                OptionalInt(row[2]), OptionalInt(row[3]),
                hasGuard ? guard[0].GetInt32() : null, hasGuard ? guard[1].GetInt32() : null);
        }

        return new Gear(first, levels, OptionalDouble(item.GetProperty("acc")),
            OptionalDouble(item.GetProperty("delay")), OptionalInt(item.GetProperty("reach")),
            OptionalInt(item.GetProperty("uses")), item.GetProperty("skill").GetString(),
            item.GetProperty("note").GetString(), key != "Flail");
    }
}
