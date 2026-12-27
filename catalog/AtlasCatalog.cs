using DungeonAtlas.Search;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;

namespace DungeonAtlas.Catalog;

// The JSON files contain additional display fields. Read just the indexing fields here,
// so the search service can be tested without Godot or a second copy of the data files.
internal sealed class AtlasCatalog
{
    internal SearchEntry[] Entries { get; }
    private readonly string[] _recipes;
    private readonly string[][] _ingredients;
    private readonly Dictionary<string, List<int>> _related = new(StringComparer.Ordinal);

    internal static string Normalize(string value) => value.ToLowerInvariant().Replace(" ", "")
        .Replace(".", "").Replace("-", "").Replace("·", "").Replace("_", "").Replace("　", "");

    public AtlasCatalog(string items, string numbers, string guide, string tips, string aliases, string groups, params string[] supplements)
    {
        using var itemFile = JsonDocument.Parse(items);
        using var numberFile = JsonDocument.Parse(numbers);
        using var guideFile = JsonDocument.Parse(guide);
        using var tipFile = JsonDocument.Parse(tips);
        using var aliasFile = JsonDocument.Parse(aliases);
        using var groupFile = JsonDocument.Parse(groups);
        var book = guideFile.RootElement;
        var categories = groupFile.RootElement;
        var shelves = new Dictionary<string, (int Index, string Title)>(StringComparer.Ordinal);
        int shelfIndex = 0;
        foreach (var shelf in categories.GetProperty("SHELVES").EnumerateArray())
        {
            shelfIndex++;
            foreach (var group in shelf[2].EnumerateArray())
                shelves.Add(group.GetString()!, (shelfIndex, shelf[0].GetString()!));
        }
        var rows = new List<SearchEntry>();
        string Alias(string key) => aliasFile.RootElement.TryGetProperty(key, out var names) ? names.GetString()! : "";
        void Add(string prefix, string key, string title, string sub, string extra, string art,
                 int shelf = 0, int tier = 0, int region = 0)
        {
            rows.Add(new SearchEntry(prefix + key, Normalize(title), Normalize(key),
                Normalize(title + key + Alias(key)), Normalize(sub + extra), shelf, tier, region,
                title, sub, art));
        }

        var namesToKeys = new Dictionary<string, List<string>>(StringComparer.Ordinal);
        foreach (var it in itemFile.RootElement.EnumerateArray())
        {
            var key = Text(it, "key");
            var name = Text(it, "name");
            var group = Text(it, "group");
            var shelf = shelves[group];
            var rawTier = it.GetProperty("tier");
            int tier = rawTier.ValueKind == JsonValueKind.String && rawTier.GetString() == ""
                ? 0 : rawTier.GetInt32();
            if (tier is < 0 or > 5) throw new InvalidDataException($"Invalid tier for {key}");
            var sub = tier == 0 ? group : $"T{tier}  ·  {group}";
            var extra = new StringBuilder(Text(it, "desc"));
            foreach (var line in it.GetProperty("recipe").EnumerateArray()) extra.Append(line.GetString());
            if (book.GetProperty("more").TryGetProperty(key, out var more))
                foreach (var paragraph in more.EnumerateArray()) extra.Append(Text(paragraph, "plain"));
            Add("i/", key, name, sub, extra.Append(shelf.Title).ToString(), key, shelf.Index, tier);
            if (!namesToKeys.TryGetValue(name, out var keys)) namesToKeys[name] = keys = [];
            keys.Add(key);
        }

        foreach (var mob in numberFile.RootElement.GetProperty("mobs").EnumerateArray())
        {
            var key = Text(mob, "key");
            var floor = mob.GetProperty("floor").GetInt32();
            var region = floor / 5;
            var tip = tipFile.RootElement.GetProperty(key);
            var sub = categories.GetProperty("REGIONS")[region].GetString() + $"  ·  第 {floor} 层起";
            Add("m/", key, Text(mob, "name"), sub, Text(mob, "loot") + Text(tip, "tip") + Text(tip, "rule"),
                key, region: region + 1);
        }
        var bosses = categories.GetProperty("BOSSES");
        foreach (var topic in book.GetProperty("topics").EnumerateArray())
        {
            var key = Text(topic, "id");
            var chapter = topic.GetProperty("chapter").GetInt32();
            var sub = $"第 {chapter:00} 章  ·  " + Text(book.GetProperty("chapters")[chapter-1], "name");
            int region = 0;
            if (chapter == 13 && int.TryParse(key.AsSpan(key.IndexOf('-') + 1), out var boss)
                && boss > 0 && boss <= bosses.GetArrayLength()) region = boss;
            Add("t/", key, Text(topic, "name"), sub, Text(topic, "plain"),
                region == 0 ? "" : bosses[region-1].GetString()!, region: region);
        }
        foreach (string json in supplements)
        {
            using var file = JsonDocument.Parse(json);
            foreach (var item in file.RootElement.EnumerateArray())
            {
                string id = Text(item, "id"), title = Text(item, "name"), sub = Text(item, "sub");
                string key = id[(id.IndexOf('/') + 1)..];
                string tags = item.TryGetProperty("tags", out var keywords) ? keywords.GetString() ?? "" : "";
                string group = Text(item, "group");
                int tier = item.TryGetProperty("tier", out var t) ? t.GetInt32() : 0;
                var body = new StringBuilder(sub).Append(group).Append(Text(item, "desc"));
                if (item.TryGetProperty("sections", out var sections))
                    foreach (var section in sections.EnumerateArray())
                        body.Append(section[0].GetString()).Append(section[1].GetString());
                if (item.TryGetProperty("pages", out var pages))
                    foreach (var page in pages.EnumerateArray())
                        body.Append(page[0].GetString()).Append(page[1].GetString());
                rows.Add(new SearchEntry(id, Normalize(title), Normalize(key), Normalize(title + key + tags),
                    Normalize(body.ToString()), 0, tier, 0, title, sub, Text(item, "art"), group));
            }
        }
        Entries = rows.ToArray();

        var formulas = numberFile.RootElement.GetProperty("recipes");
        _recipes = new string[formulas.GetArrayLength()];
        _ingredients = new string[_recipes.Length][];
        for (int i = 0; i < _recipes.Length; i++)
        {
            var recipe = formulas[i];
            var key = Text(recipe, "key");
            var parts = Text(recipe, "materials");
            _recipes[i] = Normalize(Text(recipe, "name") + key + parts + Alias(key));
            var ingredients = new List<string>();
            foreach (var part in parts.Split(" + ", StringSplitOptions.RemoveEmptyEntries))
                if (namesToKeys.TryGetValue(part.Split(" ×", 2)[0], out var keys)) ingredients.AddRange(keys);
            _ingredients[i] = ingredients.ToArray();
            foreach (var item in ingredients.Append(key).Distinct())
            {
                if (!_related.TryGetValue(item, out var links)) _related[item] = links = [];
                links.Add(i);
            }
        }
    }

    private static string Text(JsonElement element, string field) =>
        element.GetProperty(field).GetString() ?? throw new InvalidDataException($"Missing {field}");

    public int[] FindRecipes(string text)
    {
        string query = Normalize(text);
        return Enumerable.Range(0, _recipes.Length)
            .Where(i => _recipes[i].Contains(query, StringComparison.Ordinal)).ToArray();
    }

    public int[] RelatedRecipes(string itemKey) =>
        _related.TryGetValue(itemKey, out var links) ? links.ToArray() : [];
    public string[] Ingredients(int recipe) => (uint)recipe < (uint)_ingredients.Length ? _ingredients[recipe] : [];
}
