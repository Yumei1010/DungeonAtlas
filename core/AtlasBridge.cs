using DungeonAtlas.Catalog;
using DungeonAtlas.Combat;
using DungeonAtlas.Reader;
using DungeonAtlas.Search;
using Godot;
using System;
using Row = Godot.Collections.Dictionary;

namespace DungeonAtlas;

public partial class AtlasBridge : Node
{
    private AtlasArchitecture? _host;
    private AtlasArchitecture Host => _host ?? throw new InvalidOperationException("Atlas is not initialized.");
    private CombatCatalog Combat => Host.Resolve<CombatCatalog>();
    private ReaderStore Reader => Host.Resolve<ReaderStore>();

    public Row OpenCatalog(string items, string numbers, string guide, string tips, string aliases, string groups, string[] supplements)
    {
        if (_host is not null) throw new InvalidOperationException("Atlas is already initialized.");
        var catalog = new AtlasCatalog(items, numbers, guide, tips, aliases, groups, supplements);
        _host = new AtlasArchitecture(catalog, new CombatCatalog(numbers),
            ProjectSettings.GlobalizePath("user://reader.json"));
        _host.Initialize();
        var cards = new Row();
        foreach (var e in Host.Resolve<AtlasCatalog>().Entries)
            cards[e.Id] = new Row { ["name"] = e.Title, ["sub"] = e.Subtitle, ["art"] = e.Art };
        return cards;
    }

    public string[] Find(string mode, string text, int shelf, int tier, int region) =>
        Host.Resolve<AtlasSearch>().Find(new SearchQuery(mode, AtlasCatalog.Normalize(text), shelf, tier, region));

    public string[] FindSection(string kind, string text, string group, int tier) =>
        Host.Resolve<AtlasSearch>().Find(new SearchQuery(kind, AtlasCatalog.Normalize(text), 0, tier, 0, group));

    public int[] FindRecipes(string text) => Host.Resolve<AtlasCatalog>().FindRecipes(text);
    public int[] RelatedRecipes(string itemKey) => Host.Resolve<AtlasCatalog>().RelatedRecipes(itemKey);
    public string[] Ingredients(int recipe) => Host.Resolve<AtlasCatalog>().Ingredients(recipe);
    public bool IsEmptyQuery(string text) => AtlasCatalog.Normalize(text).Length == 0;

    public override async void _ExitTree()
    {
        var host = _host;
        _host = null;
        if (host is null) return;
        try { await host.DestroyAsync(); }
        catch (Exception ex) { GD.PushError(ex.ToString()); }
    }
}
