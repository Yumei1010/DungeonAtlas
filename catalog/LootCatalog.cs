using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace DungeonAtlas.Catalog;

// One entry per creature. Fixed quest rewards and scripted loot have different
// eligibility rules, so hovering over one common percentage would be misleading.
internal sealed class LootCatalog
{
    internal sealed record Drop(string Id, string Group, string Family, string Summary,
        (string Label, string Text)[] Sections, string[] Links, string Source, string Terms);

    internal Dictionary<string, Drop> Rows { get; } = new(StringComparer.Ordinal);
    internal string[] Groups { get; }
    internal string[] Families { get; }
    internal Dictionary<string, List<string>> Sources { get; } = new(StringComparer.Ordinal);

    public LootCatalog(string data, Func<string, (string Family, string Terms)> fields,
        Func<string, string> title)
    {
        using var file = JsonDocument.Parse(data);
        foreach (var row in file.RootElement.EnumerateArray())
        {
            string Read(string key) => row.GetProperty(key).GetString()!;
            string id = Read("id"), group = Read("group"), summary = Read("summary");
            var sections = row.GetProperty("sections").EnumerateArray()
                .Select(pair => (Label: pair[0].GetString()!, Text: pair[1].GetString()!)).ToArray();
            var links = row.GetProperty("links").EnumerateArray().Select(x => x.GetString()!).Distinct().ToArray();
            var info = fields(id);
            string terms = string.Join("/", info.Terms, id, group, summary,
                string.Join("/", sections.Select(part => part.Label + part.Text)),
                string.Join("/", links.Select(title)));
            Rows.Add(id, new Drop(id, group, info.Family, summary, sections, links, Read("src"), AtlasCatalog.Normalize(terms)));
            foreach (string key in row.GetProperty("products").EnumerateArray().Select(x => x.GetString()!))
            {
                if (!Sources.TryGetValue(key, out var list)) Sources[key] = list = [];
                list.Add(id);
            }
        }
        Groups = ["全部掉落", .. Rows.Values.Select(x => x.Group).Distinct()];
        Families = ["全部生物", .. Rows.Values.Select(x => x.Family).Distinct()];
    }

    public Drop[] Find(string query, int group, int family, string item)
    {
        string term = AtlasCatalog.Normalize(query);
        return Rows.Values.Where(x => (group == 0 || x.Group == Groups[group]) &&
                (family == 0 || x.Family == Families[family]) &&
                (item.Length == 0 || (Sources.TryGetValue(item, out var matches) && matches.Contains(x.Id))) &&
                x.Terms.Contains(term, StringComparison.Ordinal))
            .ToArray();
    }
}
