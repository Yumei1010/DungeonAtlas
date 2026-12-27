using System;
using System.Collections.Generic;
using Godot;

namespace DungeonAtlas.UI;

internal sealed class BrowseView(Atlas app) : AtlasView(app)
{
    private const int PageSize = 24;
    private static readonly string[] Suggested =
        ["i/PotionOfHealing", "i/ScrollOfUpgrade", "t/topic2-5", "m/Skeleton", "i/RunicBlade"];

    public void Listing(string mode)
    {
        var field = CreateSearchField(mode);
        App.SearchField = field;
        Body.AddChild(field);
        Filters(mode);
        App.MatchesBox = Col(Body, 7);
        field.TextChanged += text =>
        {
            if (App.SearchField == field) QueryChanged(text);
        };
        ShowResults();
    }

    internal LineEdit CreateSearchField(string mode)
    {
        var field = new LineEdit
        {
            Text = Page.Str("query"),
            PlaceholderText = mode switch
            {
                "loot" => "查生物、战利品、获得条件或类名",
                "journal" => "查日志条目、分类或英文代号",
                "index" when Page.Str("kind") == "badge" => "查徽章、获得条件或英文代号",
                "index" => "查名称、效果或原版类名",
                "items" => "搜物品名、用途或类名",
                "mobs" => "搜怪物、掉落或首领",
                "recipes" => "查产物或材料",
                _ => "例如 伏击、血瓶、Longsword"
            },
            ClearButtonEnabled = true,
            VirtualKeyboardEnabled = true,
            VirtualKeyboardType = LineEdit.VirtualKeyboardTypeEnum.Default,
            CustomMinimumSize = new Vector2(0, 48)
        };
        field.AddThemeFontSizeOverride("font_size", 16);
        field.AddThemeStyleboxOverride("normal", Shape(Bg, Edge));
        field.AddThemeColorOverride("font_color", Ink);
        field.AddThemeColorOverride("caret_color", Gold);
        field.AddThemeStyleboxOverride("focus", Shape(Tile, Mint));
        field.AddThemeColorOverride("font_placeholder_color", Muted);
        field.TextSubmitted += _ =>
        {
            if (App.SearchField != field) return;
            field.ReleaseFocus();
            DisplayServer.VirtualKeyboardHide();
        };
        return field;
    }

    private void Filters(string mode)
    {
        if (mode == "index") App.Field.Filters();
        else if (mode == "items")
        {
            var filters = Row(Body);
            var categories = new List<string> { "全部分类" };
            foreach (var shelf in Shelves) categories.Add(shelf.AsGodotArray()[0].AsString());
            Pick(filters, categories, Page.Int("shelf"), i => Change("shelf", i));
            Pick(filters, ["全部阶级", "T1", "T2", "T3", "T4", "T5"], Page.Int("tier"), i => Change("tier", i));
        }
        else if (mode == "mobs")
        {
            var filters = Row(Body);
            var areas = new List<string> { "全部区域" };
            foreach (var region in Regions) areas.Add(region.AsString());
            Pick(filters, areas, Page.Int("region"), i => Change("region", i));
            Art.Icon(Btn(filters, "按楼层查", () => Go("floors")), "Torch", 21);
            var shortcuts = Row(Body);
            Art.Icon(Btn(shortcuts, "首领战数值", () => Go("bosses")), "Goo", 21);
            Art.Icon(Btn(shortcuts, "特殊掉落", () => Go("loot")), "GoldenKey", 21);
            App.Field.Shortcut(Body, "encounter", "特殊怪物、稀有变体与召唤物", "MimicTooth");
        }
        else if (mode == "recipes")
        {
            App.Field.Shortcut(Body, "formula", "动态配方与转化", "AlchemyPage");
            Btn(Body, "更多炼金规则与转化  ›", () => Go("c/6"));
        }
    }

    public void QueryChanged(string text)
    {
        Page["query"] = text;
        Page["scroll"] = 0;
        Page["limit"] = PageSize;
        Scroller.ScrollVertical = 0;
        ShowResults();
    }

    private string[] ResultIds() => Id == "index"
        ? App.Field.Results()
        : Bridge.Find(Id, Page.Str("query"), Page.Int("shelf"), Page.Int("tier"), Page.Int("region"));

    public GArray FindResults()
    {
        var results = new GArray();
        results.AddRange(ResultIds());
        return results;
    }

    private async void MoreRows()
    {
        if (App.MatchesBox is not { } results) return;
        int scroll = Scroller.ScrollVertical;
        Page["limit"] = Page.Int("limit", PageSize) + PageSize;
        ShowResults();
        await App.ToSignal(App.GetTree(), SceneTree.SignalName.ProcessFrame);
        // A navigation or a fresh query during layout must keep its own scroll position.
        if (GodotObject.IsInstanceValid(results) && results.IsInsideTree() &&
            App.MatchesBox == results && Page.Int("limit", PageSize) > PageSize)
            Scroller.ScrollVertical = scroll;
    }

    private void ShowResults()
    {
        if (App.MatchesBox is not { } box || !GodotObject.IsInstanceValid(box)) return;
        Wipe(box);
        string query = Page.Str("query");
        if (Id == "recipes")
        {
            var indices = Bridge.FindRecipes(query);
            var recipes = Nums.Arr("recipes");
            Lab(box, $"固定配方  ·  {indices.Length} 条", 14, Muted);
            foreach (int index in indices) Recipe(box, recipes[index].AsGodotDictionary(), Bridge.Ingredients(index));
            if (indices.Length == 0) Lab(box, "没有匹配的固定配方，可以查上方的转化规则。");
            return;
        }
        if (Id == "search" && Bridge.IsEmptyQuery(query))
        {
            Lab(box, "常查内容", 14, Muted);
            foreach (string id in Suggested) Entry(box, id);
            return;
        }
        var ids = ResultIds();
        int drops = Id == "search" ? App.Data.Loot.Find(query, 0, 0, "").Length : 0;
        if (drops > 0)
        {
            var line = Row(box);
            Lab(line, $"找到 {ids.Length} 项", 14, Muted).VerticalAlignment = VerticalAlignment.Center;
            Btn(line, $"特殊掉落  ·  {drops}", () => Go("loot", new Map { ["query"] = query }));
        }
        else Lab(box, $"找到 {ids.Length} 项", 14, Muted);
        if (Id == "index" && Page.Str("kind") == "badge")
        {
            if (ids.Length == 0 && Page.Int("earned") == 2 && Bridge.IsEmptyQuery(query))
            {
                Lab(box, "当前分类还没有记录。打开徽章详情，点「标记为已获得」。");
                return;
            }
            if (ids.Length > 0 && !Page.Flag("list"))
            {
                App.Field.BadgeGrid(box, ids);
                return;
            }
        }
        if (ids.Length == 0 && drops == 0) Lab(box, "试试更短的关键词，或清除筛选条件。");
        if (Id == "index" && Page.Str("kind") == "buff" && Page.Flag("compact"))
        {
            App.Field.BuffIcons(box, ids);
            return;
        }
        if (Id == "index" && Page.Str("kind") == "plant" && Page.Flag("warden"))
        {
            foreach (var id in ids) App.Field.PlantNotes(box, id);
            return;
        }
        int limit = Page.Int("limit", PageSize);
        for (int i = 0; i < Math.Min(limit, ids.Length); i++) Entry(box, ids[i]);
        if (ids.Length > limit) Btn(box, $"继续显示  ·  还有 {ids.Length - limit} 项", MoreRows);
    }

    public void Recipe(Control parent, Map recipe, string[] ingredients)
    {
        var card = Box(parent);
        var bar = Row(card);
        string key = recipe.Str("key");
        Art.Portrait(bar, key, 30, Mint);
        Lab(bar, $"{recipe.Str("name")} ×{recipe.Int("count")}", 16, Gold).VerticalAlignment = VerticalAlignment.Center;
        SmallButton(bar, "详情", () => Go("i/" + key));
        var components = Row(card, 6);
        foreach (string ingredient in ingredients)
            Sprite(components, Art.EntryKey("i/" + ingredient), 20);
        Lab(components, recipe.Str("materials")).VerticalAlignment = VerticalAlignment.Center;
        var energy = Row(card, 6);
        Sprite(energy, "EnergyCrystal", 18);
        Lab(energy, "炼金能量  " + Text(recipe.Val("cost")), 13, Mint).VerticalAlignment = VerticalAlignment.Center;
    }

    public void FloorsPage()
    {
        int index = Page.Int("floor");
        var floors = Nums.Arr("floors");
        var labels = new List<string>(floors.Count);
        foreach (var entry in floors)
        {
            var level = entry.AsGodotDictionary();
            labels.Add($"{level.Str("region")}    ·    第 {level.Int("floor")} 层");
        }
        Pick(Body, labels, index, i => Change("floor", i));
        var floor = floors[index].AsGodotDictionary();
        var rotation = floor.Arr("list");
        int count = 0;
        foreach (var pair in rotation) count += pair.AsGodotArray()[1].AsInt32();
        Heading($"标准轮换  ·  每轮 {count} 个名额");
        foreach (var pair in rotation)
        {
            var row = pair.AsGodotArray();
            Entry(Body, "m/" + row[0].AsString(), $"每轮 ×{row[1].AsInt32()}");
        }
        Lab(Body, "轮换表还会尝试加入稀有怪物和替换变体，再随机打乱。实际刷新数量随楼层与房间变化。", 14, Muted);
        App.Field.AreaLink(floor.Int("floor"));
        Heading("区域首领");
        Entry(Body, $"t/topic13-{floor.Int("floor") / 5 + 1}");
        Entry(Body, "t/topic12-2");
    }
}
