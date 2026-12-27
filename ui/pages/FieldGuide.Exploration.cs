using Godot;

namespace DungeonAtlas.UI;

internal sealed partial class FieldGuide
{
    private static readonly (string Name, string Area)[] Areas =
    [
        ("下水道", "Sewers"), ("监狱", "Prison"), ("矿洞", "Caves"),
        ("矮人城", "City"), ("恶魔大厅", "Halls")
    ];

    public void ExploreStrip()
    {
        var strip = Row(Body, 6);
        Shortcut(strip, "buff", "状态效果", "Buff_37");
        Shortcut(strip, "room", "房间图鉴", "CrystalKey");
        Shortcut(strip, "areas", "区域事件", "terrain/ENTRANCE");
    }

    private void BuffFilters()
    {
        var layout = Row(Body, 6);
        Btn(layout, "按图标找", () => SetFilter("compact", true), Page.Flag("compact"));
        Btn(layout, "状态列表", () => SetFilter("compact", false), !Page.Flag("compact"));
        var tabs = Row(Body, 5);
        foreach (string group in new[] { "", "增益", "减益", "中性" })
        {
            var tab = Btn(tabs, group.Length == 0 ? "全部" : group,
                () => SetFilter("filter", group), Page.Str("filter") == group);
            tab.AddThemeFontSizeOverride("font_size", 14);
        }
    }

    public void BuffIcons(Control box, string[] ids)
    {
        var grid = Grid(box, 4);
        foreach (string id in ids)
        {
            var button = Btn(grid, "", () => Go(id));
            button.CustomMinimumSize = new Vector2(0, 86);
            var content = Col(button, 1);
            content.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
            content.OffsetLeft = content.OffsetTop = 4;
            content.OffsetRight = content.OffsetBottom = -4;
            content.Alignment = BoxContainer.AlignmentMode.Center;
            App.Data.Sprite(content, Art.EntryKey(id), 32, id);
            var caption = Lab(content, Extra.Obj(id).Str("name"), 12);
            caption.MaxLinesVisible = 2;
            caption.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
            caption.HorizontalAlignment = HorizontalAlignment.Center;
            Passive(content);
        }
    }

    private static TextureRect SceneImage(string area) => new()
    {
        Texture = GD.Load<Texture2D>("res://images/world/" + area.ToLowerInvariant() + ".jpg"),
        ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
        StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered,
        TextureFilter = CanvasItem.TextureFilterEnum.Linear,
        MouseFilter = Control.MouseFilterEnum.Ignore
    };

    private void AreaStrip()
    {
        var strip = Row(Body, 5);
        foreach (var (name, area) in Areas)
        {
            var button = Btn(strip, "", () => Go("room/Guide" + area));
            button.CustomMinimumSize = new Vector2(0, 86);
            var column = Col(button, 2);
            column.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
            column.OffsetLeft = column.OffsetTop = 3;
            column.OffsetRight = column.OffsetBottom = -3;
            var picture = SceneImage(area);
            picture.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
            column.AddChild(picture);
            var label = Lab(column, name, 13, Gold);
            label.HorizontalAlignment = HorizontalAlignment.Center;
            Passive(column);
        }
    }

    private void AreaIllustration()
    {
        foreach (var (_, area) in Areas)
        {
            if (Id != "room/Guide" + area) continue;
            var picture = SceneImage(area);
            picture.CustomMinimumSize = new Vector2(0, 160);
            Body.AddChild(picture);
            return;
        }
    }

    public void AreaLink(int floor)
    {
        int index = (floor - 1) / 5;
        if (floor > 0 && index < Areas.Length)
            Entry(Body, "room/Guide" + Areas[index].Area, "本区房间与事件");
    }
}
