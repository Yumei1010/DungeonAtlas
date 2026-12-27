using Godot;
using System;
using System.Linq;

namespace DungeonAtlas.UI;

// Progress belongs to the local bookshelf, independent of game saves and stars.
internal sealed partial class FieldGuide
{
    private static readonly (string Name, Color Tint)[] Metals =
    [
        ("青铜", new("#eea475")), ("白银", new("#d2d8ee")), ("黄金", Gold),
        ("铂金", Mint), ("钻石", new("#80d6ff"))
    ];

    private string[] BadgeIds => Bridge.FindSection("badge", "", "", 0);

    private void Progress(Control parent, string[] ids, string label, Func<string, bool>? completed = null)
    {
        int done = ids.Count(completed ?? App.IsEarned);
        var line = Row(parent, 4);
        Lab(line, label, 15, Gold);
        var counter = Lab(line, $"{done} / {ids.Length}", 14, Mint);
        counter.HorizontalAlignment = HorizontalAlignment.Right;
        counter.AutowrapMode = TextServer.AutowrapMode.Off;
        counter.SizeFlagsHorizontal = Control.SizeFlags.ShrinkEnd;
        var bar = new ProgressBar
        {
            MaxValue = ids.Length, Value = done, ShowPercentage = false,
            CustomMinimumSize = new Vector2(0, 7)
        };
        bar.AddThemeStyleboxOverride("background", Shape(Bg, Edge, 2, 0, 0));
        bar.AddThemeStyleboxOverride("fill", Shape(Mint, Mint, 2, 0, 0));
        parent.AddChild(bar);
    }

    public void BadgeShortcut(Control parent)
    {
        var strip = Row(parent, 6);
        var button = Btn(strip, "", () => Open("badge"));
        button.CustomMinimumSize = new Vector2(0, 60);
        button.AddThemeStyleboxOverride("normal", Art.Frame(new Color("#322b28"), Brass, true));
        var row = Inset(button, 9, 6);
        row.AddThemeConstantOverride("separation", 8);
        Sprite(row, "Badge_122", 36);
        var column = Flex(Col(row, 4));
        column.Alignment = BoxContainer.AlignmentMode.Center;
        Progress(column, BadgeIds, "徽章图鉴");
        var arrow = Lab(row, "›", 22, Gold);
        arrow.SizeFlagsHorizontal = Control.SizeFlags.ShrinkEnd;
        arrow.AutowrapMode = TextServer.AutowrapMode.Off;
        arrow.VerticalAlignment = VerticalAlignment.Center;
        Passive(row);
        var journal = SmallButton(strip, "日志查漏", () => Go("journal"), false, 106);
        Art.Icon(journal, "Guidebook", 20);
        journal.CustomMinimumSize = new Vector2(106, 60);
    }

    private void BadgeFilters()
    {
        string group = Page.Str("filter");
        var tiers = Row(Body, 4);
        var all = Btn(tiers, "全部", () => SetFilter("filter", ""), group.Length == 0);
        all.AddThemeFontSizeOverride("font_size", 13);
        foreach (var (name, tint) in Metals)
        {
            var tab = Btn(tiers, name, () => SetFilter("filter", name), group == name);
            tab.AddThemeColorOverride("font_color", tint);
            tab.AddThemeFontSizeOverride("font_size", 13);
        }
        var progress = Col(Body, 5);
        Progress(progress, Bridge.FindSection("badge", "", group, 0),
            group.Length == 0 ? "本机收集进度" : group + "徽章进度");
        var filters = Row(Body, 5);
        string[] captions = ["不限", "未获得", "已获得"];
        for (int i = 0; i < captions.Length; ++i)
        {
            int slot = i;
            Btn(filters, captions[i], () => SetFilter("earned", slot), Page.Int("earned") == slot);
        }
        bool list = Page.Flag("list");
        var mode = Btn(filters, list ? "看图标" : "看列表", () => SetFilter("list", !list));
        mode.AddThemeColorOverride("font_color", Gold);
    }

    private string[] BadgeResults(string[] hits) => Page.Int("earned") switch
    {
        1 => hits.Where(id => !App.IsEarned(id)).ToArray(),
        2 => hits.Where(App.IsEarned).ToArray(),
        _ => hits
    };

    public void BadgeGrid(Control parent, string[] ids)
    {
        var grid = Grid(parent, 4);
        foreach (string id in ids)
        {
            var row = Extra.Obj(id);
            bool done = App.IsEarned(id);
            Color tint = Metals.First(m => m.Name == row.Str("group")).Tint;
            var button = Btn(grid, "", () => Go(id), done);
            button.CustomMinimumSize = new Vector2(0, 96);
            button.AddThemeStyleboxOverride("normal", Art.Frame(
                done ? Active : Tile.Lerp(tint, 0.05f), done ? Mint : Edge.Lerp(tint, 0.31f), done));
            button.TextureFilter = CanvasItem.TextureFilterEnum.Nearest;
            var stack = Col(button, 2);
            stack.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
            stack.OffsetLeft = stack.OffsetTop = 4;
            stack.OffsetRight = stack.OffsetBottom = -4;
            stack.Alignment = BoxContainer.AlignmentMode.Center;
            Sprite(stack, Art.EntryKey(id), 36);
            var name = Lab(stack, row.Str("name"), 12, done ? Mint : Ink);
            name.HorizontalAlignment = HorizontalAlignment.Center;
            name.MaxLinesVisible = 2;
            name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
            if (done)
            {
                var tick = Lab(button, "✓", 14, Mint);
                tick.AutowrapMode = TextServer.AutowrapMode.Off;
                tick.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopRight);
                tick.OffsetLeft = -18;
                tick.OffsetTop = 2;
                tick.MouseFilter = Control.MouseFilterEnum.Ignore;
            }
            Passive(stack);
            button.TooltipText = row.Str("name") + (done ? " · 已获得" : " · 未获得");
        }
    }

    // Keep the three multi-run checklists separate. One win with a hero may
    // satisfy different goals, but the reader chooses which ones to record.
    private void Checklist(Map row)
    {
        string id = Id;
        string[] steps = row.Arr("steps").Select(value => value.AsString()).ToArray();
        bool Completed(string target) => App.IsStepDone(id, target);
        var card = Box(Body);
        Progress(card, steps, steps[0].StartsWith("sub/", StringComparison.Ordinal)
            ? "专精记录" : "职业记录", Completed);
        var buttons = Grid(card, 2);
        foreach (var target in steps)
        {
            bool marked = Completed(target);
            var title = Extra.Obj(target).Str("name");
            var button = Btn(buttons, marked ? "✓ " + title : title, () => App.ToggleBadge(id, buttons, target), marked);
            button.Disabled = ReaderLocked();
            button.AddThemeFontSizeOverride("font_size", 14);
            Art.Icon(button, Art.EntryKey(target), 22);
        }
        Lab(card, "点按可勾选或撤销。集齐后，点上方按钮记录整枚徽章。", 13, Muted);
    }

    private void BadgeActions(Map row, string[] links)
    {
        string id = Id;
        bool done = App.IsEarned(id);
        var actions = Row(Body);
        var mark = Btn(actions, done ? "已获得 · 撤销" : "标记为已获得", () => App.ToggleBadge(id, actions), done);
        mark.Disabled = ReaderLocked();
        Btn(actions, "全部徽章", () => Open("badge"));
        Lab(Body, "进度由你手动记录，保存在本机，独立于游戏存档。", 13, Muted);
        if (id.StartsWith("badge/RESEARCHER_", StringComparison.Ordinal))
            Btn(Body, "打开日志查漏", () => Go("journal"));
        else if (id == "badge/RODNEY")
            Btn(Body, "查看终幕收集方法", () => Go("lore/HALLS_KING"));
        else if (id == "badge/ALL_RARE_ENEMIES")
            Btn(Body, "查看稀有生物清单", () => Go("journal", new Map { ["section"] = "RARE" }));
        else if (id == "badge/CATALOG_ONE_EQUIPMENT")
            Btn(Body, "查看装备清单", () => Go("journal", new Map { ["scope"] = "装备" }));
        if (row.ContainsKey("steps")) Checklist(row);
        else if (Id == "badge/DEATH_FROM_ALL")
        {
            var card = Box(Body);
            Progress(card, links, "已记录的死因徽章");
            Lab(card, "打开下方关联徽章并标记为已获得，返回这里查看进度。", 13, Muted);
        }
    }
}
