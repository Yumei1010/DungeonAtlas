using DungeonAtlas.Catalog;
using Godot;
using System;
using System.Collections.Generic;
using System.Linq;

namespace DungeonAtlas.UI;

// A separate checklist, because game discovery, obtaining a badge, and
// favouriting a guide article are three independent reader actions.
internal sealed class JournalView(Atlas app) : AtlasView(app)
{
    private JournalCatalog Catalog => App.Data.Journal;
    private readonly HashSet<string> _seen = new(StringComparer.Ordinal);
    private JournalCatalog.Section[] _sections = [];
    private VBoxContainer _results = null!;

    public void Render()
    {
        if (Record.ContainsKey("journalSeen"))
            foreach (var mark in Record.Arr("journalSeen"))
                if (Catalog.Ids.Contains(mark.AsString())) _seen.Add(mark.AsString());

        int all = Catalog.Ids.Count, done = _seen.Count;
        int next = new[] { 40, 80, 160, 320, all }.FirstOrDefault(n => n > done);
        var status = Box(Body);
        var top = Row(status);
        Sprite(top, "Guidebook", 36);
        var texts = Flex(Col(top, 2));
        Lab(texts, $"调查员  ·  {done} / {all}", 18, Gold);
        Lab(texts, next == 0 ? "日志已集齐" : $"下一档 {next} 项，还差 {next - done} 项", 14, Mint);
        var bar = new ProgressBar { MaxValue = all, Value = done, ShowPercentage = false, CustomMinimumSize = new Vector2(0, 7) };
        bar.AddThemeStyleboxOverride("background", Shape(Bg, Edge, 2, 0, 0));
        bar.AddThemeStyleboxOverride("fill", Shape(Mint, Mint, 2, 0, 0));
        status.AddChild(bar);
        var goals = Row(status);
        var gear = Catalog.Sections.Where(s => s.EquipmentGoal).ToArray();
        int equipped = gear.Count(s => Count(s) > 0);
        int rare = Count(Catalog.Sections.Single(s => s.Key == "RARE"));
        Btn(goals, $"百武精通 {equipped}/{gear.Length}", () => Go("badge/CATALOG_ONE_EQUIPMENT"), equipped == gear.Length)
            .AddThemeFontSizeOverride("font_size", 14);
        Btn(goals, $"王牌猎人 {Math.Min(rare, 10)}/10", () => Go("badge/ALL_RARE_ENEMIES"), rare >= 10)
            .AddThemeFontSizeOverride("font_size", 14);
        Lab(status, "按游戏日志手动勾选。指南页可跳到相关阅读，故事页另行记录。", 13, Muted);
        Btn(status, "故事页收集  ›", () => Go("index", new Map { ["kind"] = "lore" }));

        var line = Row(Body, 6);
        string[] groups = ["", .. Catalog.Sections.Select(s => s.Group).Distinct()];
        string scope = Page.Str("scope"), section = Page.Str("section");
        _sections = Catalog.Sections.Where(s => scope == "" || s.Group == scope).ToArray();
        var major = Pick(line, groups.Select(s => s == "" ? "全部分组" : s),
            Math.Max(0, Array.IndexOf(groups, scope)), i =>
            {
                if (!line.IsInsideTree()) return;
                Page["section"] = "";
                Filter("scope", groups[i]);
            });
        major.SizeFlagsStretchRatio = 0.7f;
        var choices = _sections.Select(s => $"{s.Name} {Count(s)}/{s.Slots.Length}");
        Pick(line, choices.Prepend("全部分类"), Array.FindIndex(_sections, s => s.Key == section) + 1, i =>
        {
            if (line.IsInsideTree()) Filter("section", i == 0 ? "" : _sections[i - 1].Key);
        });
        var search = App.Browse.CreateSearchField("journal");
        App.SearchField = search;
        Body.AddChild(search);
        search.TextChanged += text =>
        {
            if (App.SearchField != search) return;
            Page["query"] = text;
            Page["limit"] = 24;
            Scroller.ScrollVertical = 0;
            Results();
        };
        var tabs = Row(Body, 6);
        string[] labels = ["全部", "未发现", "已发现"];
        for (int i = 0; i < labels.Length; i++)
        {
            int filter = i;
            Btn(tabs, labels[i], () => { if (tabs.IsInsideTree()) Filter("view", filter); }, Page.Int("view") == i);
        }
        _results = Col(Body, 6);
        App.MatchesBox = _results;
        Results();
    }

    private int Count(JournalCatalog.Section section) => section.Slots.Count(slot => _seen.Contains(slot.Id));

    private void Filter(string name, Variant value)
    {
        Page["limit"] = 24;
        Change(name, value);
    }

    private void Results()
    {
        Wipe(_results);
        string section = Page.Str("section"), term = AtlasCatalog.Normalize(Page.Str("query"));
        int mode = Page.Int("view");
        int shown = 0, limit = Page.Int("limit", 24);
        var count = Lab(_results, "", 14, Muted);
        foreach (var group in _sections)
        {
            if (section != "" && group.Key != section) continue;
            bool first = true;
            foreach (var item in group.Slots)
            {
                bool marked = _seen.Contains(item.Id);
                if ((mode == 1 && marked) || (mode == 2 && !marked) ||
                    !item.Search.Contains(term, StringComparison.Ordinal)) continue;
                if (++shown > limit) continue;
                if (first)
                {
                    Lab(_results, $"{group.Name}  ·  {Count(group)} / {group.Slots.Length}", 15, Gold);
                    first = false;
                }
                var row = Row(_results, 6);
                var mark = SmallButton(row, marked ? "✓ 已见" : "标记", () => App.ToggleDiscovery(item.Id, row), marked, 72);
                mark.Disabled = ReaderLocked();
                if (Entries.ContainsKey(item.Target))
                {
                    var entry = Btn(row, item.Title, () => Go(item.Target));
                    entry.Alignment = HorizontalAlignment.Left;
                    Art.Icon(entry, Art.EntryKey(item.Target), 24);
                }
                else Lab(row, item.Title, 15).VerticalAlignment = VerticalAlignment.Center;
            }
        }
        count.Text = $"符合条件 {shown} 项";
        if (shown == 0) Lab(_results, "当前筛选下没有条目，可切换分类或清除搜索词。", 14, Muted);
        if (shown > limit) Btn(_results, $"继续显示  ·  还有 {shown - limit} 项", () => Expand("limit", limit + 24));
    }
}
