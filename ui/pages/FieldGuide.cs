using Godot;
using System;
using System.Collections.Generic;
using System.Linq;

namespace DungeonAtlas.UI;

// All supplementary records share the same history, search, detail and reader paths.
internal sealed partial class FieldGuide(Atlas app) : AtlasView(app)
{
    private static readonly (string Kind, string Label, string Art)[] DirectoriesList =
    [
        ("hero", "英雄职业", "Hero_WARRIOR"), ("talent", "天赋索引", "Talent_43"),
        ("sub", "进阶专精", "TengusMask"), ("ability", "护甲技能", "KingsCrown"),
        ("challenge", "九项挑战", "ChallengeBadge"), ("encounter", "特殊生物", "MimicTooth"),
        ("trap", "陷阱图鉴", "TrapMechanism"), ("terrain", "地形图鉴", "terrain/HIGH_GRASS"),
        ("formula", "动态炼金", "AlchemistsToolkit"), ("buff", "状态效果", "Buff_37"),
        ("room", "房间图鉴", "CrystalKey"), ("areas", "区域事件", "terrain/ENTRANCE")
    ];

    private Map Extra => App.Data.Extra;
    public static string Title(string kind) => kind switch
    {
        "heroes" or "hero" => "英雄图鉴", "sub" => "进阶专精", "ability" => "护甲技能", "talent" => "英雄天赋",
        "challenge" => "挑战模式", "encounter" => "特殊生物", "trap" => "陷阱图鉴", "terrain" => "地形图鉴",
        "formula" => "动态炼金", "buff" => "状态效果", "room" => "房间图鉴", "badge" => "徽章图鉴", _ => "扩展图鉴"
    };

    public void Shortcut(Control parent, string kind, string label, string icon)
    {
        var button = Btn(parent, label, () => Open(kind));
        Art.Icon(button, icon, 22);
        button.AddThemeFontSizeOverride("font_size", 14);
    }

    private void Open(string kind, string filter = "")
    {
        if (kind == "hero") Go("heroes");
        else if (kind == "areas") Open("room", "区域与事件");
        else Go("index", new Map { ["kind"] = kind, ["filter"] = filter });
    }

    public void Directories(Control parent)
    {
        Heading("专题图鉴", parent);
        var grid = Grid(parent, 3);
        foreach (var (kind, title, key) in DirectoriesList)
        {
            var button = Btn(grid, title, () => Open(kind));
            button.CustomMinimumSize = new Vector2(0, 68);
            Art.Icon(button, key, 28, true);
            button.AddThemeFontSizeOverride("font_size", 14);
        }
    }

    public void Filters()
    {
        var kind = Page.Str("kind");
        if (kind == "badge")
        {
            BadgeFilters();
            return;
        }
        if (kind == "buff")
        {
            BuffFilters();
            return;
        }
        if (kind == "room") AreaStrip();
        var filters = Row(Body);
        var groups = new List<string> { "" };
        foreach (var pair in Extra)
        {
            if (!pair.Key.AsString().StartsWith(kind + "/", StringComparison.Ordinal)) continue;
            string group = pair.Value.AsGodotDictionary().Str("group");
            if (!groups.Contains(group)) groups.Add(group);
        }
        if (groups.Count > 2)
        {
            string first = kind is "talent" or "sub" or "ability" ? "全部英雄" : "全部分类";
            var options = groups.Select(g => g.Length == 0 ? first : g);
            Pick(filters, options, Math.Max(0, groups.IndexOf(Page.Str("filter"))), i => SetFilter("filter", groups[i]));
        }
        if (kind == "talent")
            Pick(filters, ["全部阶层", "一阶", "二阶", "三阶", "四阶"], Page.Int("tier"), i => SetFilter("tier", i));
        else if (kind is "sub" or "ability")
            Shortcut(filters, "hero", "英雄图鉴", "Hero_WARRIOR");
        else if (kind == "formula")
        {
            Btn(filters, "固定配方", () => Go("recipes"));
            var tabs = Row(Body, 6);
            string[] labels = ["全部", "合成规则", "逐项转化"];
            for (int i = 0; i < labels.Length; i++)
            {
                int slot = i;
                Btn(tabs, labels[i], () => SetFilter("style", slot), Page.Int("style") == i);
            }
        }
        else if (kind == "room")
        {
            bool events = Page.Str("filter") == "区域与事件";
            Btn(filters, events ? "查看全部房间" : "区域与事件", () => SetFilter("filter", events ? "" : "区域与事件"), events);
        }
        else if (kind == "encounter")
            Btn(filters, "常规怪物", () => Go("mobs"));
        else if (kind is "trap" or "terrain")
            Btn(filters, kind == "trap" ? "查看地形" : "查看陷阱", () => Open(kind == "trap" ? "terrain" : "trap"));
        else if (kind == "challenge")
        {
            Btn(filters, "挑战与资源分配  ›", () => Go("t/topic10-4"));
            Lab(Body, "常规模式首次获胜后解锁挑战。开局时可自由组合这九项规则。", 14, Muted);
        }
    }

    public string[] Results()
    {
        var kind = Page.Str("kind");
        var text = Page.Str("query");
        var hits = Bridge.FindSection(kind, text, Page.Str("filter"), Page.Int("tier"));
        if (kind == "badge") return BadgeResults(hits);
        if (kind != "formula") return hits;
        // Conversion keys have a source suffix, e.g. SeedToPotion-Sungrass.
        // In an unfiltered directory show every rule first. Keep relevance order on search.
        return Page.Int("style") switch
        {
            1 => hits.Where(id => !id.Contains('-')).ToArray(),
            2 => hits.Where(id => id.Contains('-')).ToArray(),
            _ => Bridge.IsEmptyQuery(text) ? hits.OrderBy(id => id.Contains('-')).ToArray() : hits
        };
    }

    private void SetFilter(string field, Variant value)
    {
        Page["limit"] = 24;
        Change(field, value);
    }

    private static string[] Links(Map row) => row.ContainsKey("links")
        ? row.Arr("links").Select(v => v.AsString()).Distinct().ToArray() : [];

    private void Sections(Map row)
    {
        if (!row.ContainsKey("sections")) return;
        foreach (var section in row.Arr("sections"))
        {
            var pair = section.AsGodotArray();
            string title = pair[0].AsString(), text = pair[1].AsString();
            var card = Box(Body);
            if (title.StartsWith('+'))
            {
                var line = Row(card);
                var rank = Lab(line, title, 17, Gold);
                rank.SizeFlagsHorizontal = Control.SizeFlags.ShrinkBegin;
                rank.CustomMinimumSize = new Vector2(32, 0);
                rank.AutowrapMode = TextServer.AutowrapMode.Off;
                Lab(line, text, 15);
            }
            else
            {
                Lab(card, title, 14, Gold);
                Lab(card, text, 15);
                if (title == "开局装备" && row.ContainsKey("kit")) EquipmentLinks(card, row.Arr("kit"));
                if (title == "开局已鉴定" && row.ContainsKey("identified")) EquipmentLinks(card, row.Arr("identified"));
            }
        }
    }

    private void ReferenceList(string title, string[] ids, string expansion)
    {
        if (ids.Length == 0) return;
        Heading($"{title}  ·  {ids.Length}");
        int shown = Page.Flag(expansion) ? ids.Length : Math.Min(4, ids.Length);
        for (int i = 0; i < shown; i++) Entry(Body, ids[i]);
        if (ids.Length > shown)
            Btn(Body, $"展开其余 {ids.Length - shown} 项", () => Expand(expansion, true));
    }

    public void References(string id)
    {
        if (App.Data.Backlinks.TryGetValue(id, out var links))
            ReferenceList("相关专题", links.ToArray(), "moreIn");
    }

    public void Detail(string kind, Map row)
    {
        var links = Links(row);
        if (kind == "hero") Hero(row, links);
        else
        {
            if (kind == "room") AreaIllustration();
            var (key, title) = TalentIdentity(Id, Page.Str("origin"));
            var header = App.Details.Identity(Id, key, title);
            Lab(header, row.Str("desc"), 15);
            if (kind == "badge") BadgeActions(row, links);
            if (kind is "ability" or "sub")
            {
                var talents = links.Where(k => k.StartsWith("talent/", StringComparison.Ordinal)).ToArray();
                TalentGrid(talents, kind == "ability" ? "四阶天赋" : "三阶专精天赋");
                links = links.Except(talents).ToArray();
            }
            Sections(row);
            ReferenceList("相关条目", links, "moreOut");
            if (App.Data.Backlinks.TryGetValue(Id, out var incoming))
            {
                // Keep the reverse route to a source or a counter without repeating two-way links.
                var related = incoming.Except(links).Where(k => kind is "buff" or "room" or "badge" ||
                    k.StartsWith("badge/", StringComparison.Ordinal) ||
                    k.StartsWith("buff/", StringComparison.Ordinal) || k.StartsWith("room/", StringComparison.Ordinal));
                ReferenceList("另见专题", related.ToArray(), "moreIn");
            }
        }
        App.Details.Sources(new GArray { new GArray { "原版实现",
            RootUrl + "blob/2c0f83b57a248008c7db2c54f41c8f2a39c03475/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/" + row.Str("src") } });
    }
}
