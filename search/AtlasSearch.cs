using System;
using System.Collections.Generic;

namespace DungeonAtlas.Search;

// Search text is normalized during catalog loading. A zero filter
// means "all". Positive regions include the five matching boss articles.
internal sealed record SearchEntry(
    string Id, string Name, string Key, string Quick, string Full,
    int Shelf, int Tier, int Region, string Title, string Subtitle, string Art, string Group = "");

internal readonly record struct SearchQuery(string Mode, string Text, int Shelf, int Tier, int Region, string Group = "");

internal sealed class AtlasSearch(SearchEntry[] entries)
{
    public string[] Find(SearchQuery query)
    {
        var exact = new List<string>();
        var partial = new List<string>();
        var descriptions = new List<string>();
        foreach (var entry in entries)
        {
            if (!Accepts(entry, query)) continue;
            if (query.Text.Length == 0 || query.Text == entry.Name || query.Text == entry.Key)
                exact.Add(entry.Id);
            else if (entry.Quick.Contains(query.Text, StringComparison.Ordinal))
                partial.Add(entry.Id);
            else if (entry.Full.Contains(query.Text, StringComparison.Ordinal))
                descriptions.Add(entry.Id);
        }

        // Preserve insertion order inside each band, including ties.
        exact.AddRange(partial);
        exact.AddRange(descriptions);
        return exact.ToArray();
    }

    private static bool Accepts(SearchEntry entry, SearchQuery query) => query.Mode switch
    {
        "items" => entry.Id.StartsWith("i/", StringComparison.Ordinal)
            && (query.Shelf == 0 || entry.Shelf == query.Shelf)
            && (query.Tier == 0 || entry.Tier == query.Tier),
        "mobs" => entry.Region > 0 && (query.Region == 0 || entry.Region == query.Region),
        "search" => true,
        _ => entry.Id.StartsWith(query.Mode + "/", StringComparison.Ordinal)
            && (query.Group.Length == 0 || query.Group == entry.Group
                || (query.Mode is "talent" or "ability" && entry.Group == "通用"))
            && (query.Tier == 0 || query.Tier == entry.Tier)
    };
}
