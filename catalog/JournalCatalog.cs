using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace DungeonAtlas.Catalog;

// Keep the game's journal denominator independent of the guide's search index.
// Several journal slots refer to chapters, not one-to-one monster records.
internal sealed class JournalCatalog
{
    internal sealed record Slot(string Id, string Title, string Search, string Target);
    internal sealed record Section(string Key, string Name, string Group, Slot[] Slots)
    {
        internal bool EquipmentGoal => Group == "装备" && Key is not ("ENCHANTMENTS" or "GLYPHS");
    }

    internal Section[] Sections { get; }
    internal HashSet<string> Ids { get; } = new(StringComparer.Ordinal);

    public JournalCatalog(string source)
    {
        using var file = JsonDocument.Parse(source);
        Sections = file.RootElement.EnumerateArray().Select(section =>
        {
            string name = section.GetProperty("name").GetString()!;
            var rows = section.GetProperty("rows").EnumerateArray().Select(pair =>
            {
                string id = pair[0].GetString()!, title = pair[1].GetString()!;
                if (!Ids.Add(id)) throw new JsonException("Duplicate journal slot " + id);
                return new Slot(id, title, AtlasCatalog.Normalize(title + "/" + name + "/" + id),
                    pair.GetArrayLength() == 3 ? pair[2].GetString()! : id);
            });
            return new Section(section.GetProperty("key").GetString()!, name,
                section.GetProperty("group").GetString()!, rows.ToArray());
        }).ToArray();
    }
}
