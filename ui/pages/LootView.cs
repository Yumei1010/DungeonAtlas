using DungeonAtlas.Catalog;
using Godot;
using System;

namespace DungeonAtlas.UI;

internal sealed class LootView(Atlas app) : AtlasView(app)
{
    private LootCatalog Catalog => App.Data.Loot;
    private VBoxContainer _results = null!;

    public static void Shortcut(Atlas host, string id)
    {
        var row = host.Data.Loot.Rows[id];
        var block = Box(host.Body, Active);
        Lab(block, row.Group, 14, Gold);
        Lab(block, row.Summary);
        Btn(block, "掉落详情", () => host.Go("loot", new Map { ["target"] = id }));
    }

    public void Render()
    {
        if (Catalog.Rows.TryGetValue(Page.Str("target"), out var drop))
        {
            Detail(drop);
            return;
        }
        if (Page.Str("item") is { Length: > 0 } item)
        {
            var bar = Row(Body);
            Lab(bar, "关联物品  ·  " + Entries.Obj(item).Str("name"), 15, Gold).VerticalAlignment = VerticalAlignment.Center;
            SmallButton(bar, "清除", () => Set("item", ""));
            Lab(Body, "仅列明示的物品与奖励，整类随机掉落请查对应规则。", 14, Muted);
        }
        var field = App.Browse.CreateSearchField("loot");
        Body.AddChild(field);
        App.SearchField = field;
        field.TextChanged += value =>
        {
            if (App.SearchField != field) return;
            Page["query"] = value;
            Page["limit"] = 24;
            Page["scroll"] = 0;
            Scroller.ScrollVertical = 0;
            Results();
        };
        var filters = Row(Body);
        Pick(filters, Catalog.Groups, Page.Int("group"), i => Set("group", i));
        Pick(filters, Catalog.Families, Page.Int("family"), i => Set("family", i));
        Lab(Body, "按基础条件列出。点「详情」查看等级限制、独立奖励和递减规则。", 14, Muted);
        _results = Col(Body, 8);
        App.MatchesBox = _results;
        Results();
    }

    private void Set(string key, Variant value)
    {
        if (!GodotObject.IsInstanceValid(_results) || App.MatchesBox != _results) return;
        Page["limit"] = 24;
        Change(key, value);
    }

    private void Results()
    {
        Wipe(_results);
        var rows = Catalog.Find(Page.Str("query"), Page.Int("group"), Page.Int("family"), Page.Str("item"));
        Lab(_results, $"找到 {rows.Length} 项", 14, Muted);
        if (rows.Length == 0) Lab(_results, "试试物品名，或清除上方筛选。");
        int count = Math.Min(rows.Length, Page.Int("limit", 24));
        for (int index = 0; index < count; ++index)
        {
            var row = rows[index];
            var card = Box(_results);
            var top = Row(card);
            Sprite(top, Art.EntryKey(row.Id), 32);
            Lab(top, Entries.Obj(row.Id).Str("name"), 17, Gold).VerticalAlignment = VerticalAlignment.Center;
            SmallButton(top, "详情", () =>
            {
                if (top.IsInsideTree()) Go("loot", new Map { ["target"] = row.Id });
            });
            Lab(card, $"{row.Family}  ·  {row.Group}", 13, Muted);
            Lab(card, row.Summary);
        }
        if (count < rows.Length)
            Btn(_results, $"继续显示  ·  还有 {rows.Length - count} 项", () => Expand("limit", count + 24));
    }

    private void Detail(LootCatalog.Drop row)
    {
        var header = Box(Body, Active);
        var top = Row(header);
        Art.Portrait(top, Art.EntryKey(row.Id), 42, Rose, row.Id);
        var captions = Flex(Col(top, 3));
        Lab(captions, $"{row.Family}  ·  {row.Group}", 14, Mint);
        Lab(captions, Entries.Obj(row.Id).Str("name"), 20, Gold);
        Lab(header, row.Summary);
        var jump = Row(Body);
        Btn(jump, "生物图鉴", () => Go(row.Id));
        Btn(jump, "全部掉落", () => Go("loot", new Map { ["limit"] = 24 }));
        foreach (var section in row.Sections)
        {
            var card = Box(Body);
            Lab(card, section.Label, 15, Gold);
            Lab(card, section.Text);
        }
        Lab(Body, "基础概率按原版默认条件列出。挑战、饰物与幸运等额外影响另计。", 14, Muted);
        if (row.Links.Length > 0)
        {
            Heading("关联条目");
            foreach (string link in row.Links) Entry(Body, link);
        }
        App.Details.Sources(new GArray { new GArray { "掉落规则", RootUrl +
            "blob/2c0f83b57a248008c7db2c54f41c8f2a39c03475/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/" + row.Source } });
    }
}
