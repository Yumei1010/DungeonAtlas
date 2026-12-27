using Godot;
using System;
using FileAccess = Godot.FileAccess;

namespace DungeonAtlas.UI;

// This projection keeps the rich text and image fields required only for rendering.
internal sealed class AtlasData
{
    public Catalog.JournalCatalog Journal { get; } = new(Source("journal"));
    public Catalog.LootCatalog Loot { get; }
    public Map Items { get; } = new();
    public Map Entries { get; }
    public Map Mobs { get; } = new();
    public Map Nums { get; }
    public Map Book { get; }
    public Map Topics { get; } = new();
    public Map Tips { get; }
    public Map Icons { get; }
    public Map Aliases { get; }
    public Map Extra { get; } = new();
    public System.Collections.Generic.Dictionary<string, System.Collections.Generic.List<string>> Backlinks { get; } = new();
    public Map Art { get; } = new();
    // Retain one wrapper per sprite, without temporary native Variant copies on lookup or release.
    public System.Collections.Generic.Dictionary<string, AtlasTexture> Textures { get; } = new();
    public GArray Shelves { get; }
    public GArray Regions { get; }

    private static string Source(string name) => FileAccess.GetFileAsString($"res://data/{name}.json");
    public static Map Dictionary(string key) => Json.ParseString(Source(key)).AsGodotDictionary();

    public AtlasData(AtlasBridge bridge)
    {
        string items = Source("items"), numbers = Source("numbers"), guide = Source("guide"),
            tips = Source("wiki-mobs"), aliases = Source("aliases"), groups = Source("categories");
        string[] supplements = [Source("heroes"), Source("challenges"), Source("encounters"), Source("world"), Source("alchemy"),
            Source("buffs"), Source("room-guides"), Source("rooms"), Source("badges"),
            Source("plants"), Source("quests"), Source("scoring"), Source("hazards"), Source("effects"), Source("lore")];
        Entries = bridge.OpenCatalog(items, numbers, guide, tips, aliases, groups, supplements);
        foreach (string source in supplements)
            Index(Json.ParseString(source).AsGodotArray(), Extra, "id");
        Loot = new Catalog.LootCatalog(Source("loot"), id =>
        {
            var item = Extra.Obj(id);
            return (item.Str("group"), string.Join("/", item.Str("name"), item.Str("sub"), item.Str("tags")));
        }, id => Entries.Obj(id).Str("name"));
        var categories = Json.ParseString(groups).AsGodotDictionary();
        Shelves = categories.Arr("SHELVES");
        Regions = categories.Arr("REGIONS");
        Nums = Json.ParseString(numbers).AsGodotDictionary();
        Book = Json.ParseString(guide).AsGodotDictionary();
        Tips = Json.ParseString(tips).AsGodotDictionary();
        Aliases = Json.ParseString(aliases).AsGodotDictionary();
        Index(Json.ParseString(items).AsGodotArray(), Items, "key");
        Index(Nums.Arr("mobs"), Mobs, "key");
        Index(Book.Arr("topics"), Topics, "id");
        Icons = Dictionary("icons");
        AddRegions(Dictionary("items-art"), "items/items.png");
        AddRegions(Icons, "items/icons.png");
        AddRegions(Dictionary("monsters-art"), null);
        AddRegions(Dictionary("encounter-art"), null);
        foreach (var pair in Extra)
        {
            string id = pair.Key.AsString();
            var row = pair.Value.AsGodotDictionary();
            if (!row.ContainsKey("links")) continue;
            foreach (var value in row.Arr("links"))
            {
                string target = value.AsString();
                if (!Backlinks.TryGetValue(target, out var list)) Backlinks[target] = list = [];
                if (!list.Contains(id)) list.Add(id);
            }
        }
        foreach (var pair in Dictionary("field-art"))
        {
            var p = pair.Value.AsGodotArray();
            Art[pair.Key] = new GArray { p[0], new Rect2(p[1].AsSingle(), p[2].AsSingle(), p[3].AsSingle(), p[4].AsSingle()) };
        }
    }

    private static void Index(GArray rows, Map index, string key)
    {
        foreach (var row in rows)
            index[row.AsGodotDictionary()[key]] = row;
    }

    private void AddRegions(Map atlas, string? filename)
    {
        foreach (var pair in atlas)
        {
            var p = pair.Value.AsGodotArray();
            int i = filename is null ? 1 : 0;
            var name = filename ?? "monsters/" + p[0].AsString();
            var rect = new Rect2(p[i].AsSingle(), p[i+1].AsSingle(), p[i+2].AsSingle(), p[i+3].AsSingle());
            Art[pair.Key] = new GArray { name, rect };
        }
    }

    public Texture2D Texture(string key)
    {
        if (!Textures.TryGetValue(key, out var sprite))
        {
            var image = Art.Arr(key);
            Textures[key] = sprite = new AtlasTexture
            {
                Atlas = GD.Load<Texture2D>("res://images/" + image[0].AsString()),
                Region = image[1].AsRect2(), FilterClip = true
            };
        }
        return sprite;
    }

    public void Sprite(Control parent, string key, int side, string? entryId = null)
    {
        // Several status effects use one shape with different RGB multipliers.
        // Apply them to each view, keeping the shared AtlasTexture unchanged.
        var color = Colors.White;
        if (entryId != null && Extra.ContainsKey(entryId) && Extra.Obj(entryId).ContainsKey("tint"))
        {
            var tint = Extra.Obj(entryId).Arr("tint");
            color = new Color(tint[0].AsSingle(), tint[1].AsSingle(), tint[2].AsSingle());
        }
        parent.AddChild(new TextureRect
        {
            Texture = Texture(key), SelfModulate = color,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            SizeFlagsVertical = Control.SizeFlags.ShrinkCenter,
            CustomMinimumSize = new Vector2(side, side)
        });
    }

    public static FontFile LoadFont()
    {
        var first = FileAccess.GetFileAsBytes("res://fonts/noto.1.bin");
        var second = FileAccess.GetFileAsBytes("res://fonts/noto.2.bin");
        var bytes = new byte[first.Length + second.Length];
        first.CopyTo(bytes, 0);
        second.CopyTo(bytes, first.Length);
        return new FontFile { Data = bytes, Fallbacks = new Godot.Collections.Array<Font> { GD.Load<Font>("res://fonts/symbols.ttf") } };
    }
}
