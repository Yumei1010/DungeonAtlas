using System;
using Godot;

namespace DungeonAtlas.UI;

internal sealed class HomeView(Atlas app) : AtlasView(app)
{
    private static readonly (string Id, string Name, string Icon)[] Tools =
    [
        ("compare", "装备对比", "RunicBlade"), ("sim", "护甲试算", "RoundShield"),
        ("floors", "楼层轮换", "SkeletonKey"), ("recipes", "炼金配方", "AlchemistsToolkit"),
        ("bosses", "首领战数值", "Goo"), ("loot", "特殊掉落", "GoldenKey")
    ];

    private static readonly Color[] ShelfAccents = [Gold, new("#91bfff"), Rose, Mint];

    public void Render()
    {
        Cover();
        var search = Btn(Body, "搜索物品、天赋、状态、房间或类名…", () => Go("search"));
        search.Alignment = HorizontalAlignment.Left;
        Art.Icon(search, "LloydsBeacon", 22);
        search.AddThemeStyleboxOverride("normal", Shape(new Color("#181d30"), Edge, 5, 13, 7));
        search.AddThemeColorOverride("font_color", Muted);

        App.Field.HeroStrip();
        App.Field.ExploreStrip();
        var quick = Row(Body, 6);
        App.Field.Shortcut(quick, "plant", "植物图鉴", "Sungrass.Seed");
        App.Field.Shortcut(quick, "quest", "任务攻略", "DarkGold");
        App.Field.Shortcut(quick, "planner", "得分试算", "Badge_125");
        App.Field.BadgeShortcut(Body);
        Heading($"物品分类   ·   {Items.Count} 项");
        var tiles = Grid(Body, 4);
        var shelves = Shelves;
        for (int i = 0; i < shelves.Count; i++)
        {
            var shelf = shelves[i].AsGodotArray();
            ShelfTile(tiles, i + 1, shelf[0].AsString(), shelf[1].AsString());
        }

        Heading("实用工具");
        var tools = Grid(Body, 2);
        foreach (var (id, name, icon) in Tools)
        {
            var tool = Btn(tools, name, () => Go(id));
            tool.CustomMinimumSize = new Vector2(0, 48);
            tool.Alignment = HorizontalAlignment.Left;
            tool.AddThemeStyleboxOverride("normal", Shape(new Color("#1b3139"), new Color("#396365"), 5, 24, 10));
            tool.AddThemeStyleboxOverride("hover", Shape(Active, Mint, 5, 24, 10));
            tool.AddThemeStyleboxOverride("pressed", Shape(Active, Gold, 5, 24, 10));
            tool.AddThemeColorOverride("font_color", Mint);
            Art.Icon(tool, icon, 26);
            tool.AddThemeConstantOverride("h_separation", 14);
        }

        App.Field.Directories(Body);
        Recent();
        Btn(Body, "资料来源与开源许可", () => Go("about"));
    }

    private void Cover()
    {
        var hero = new PanelContainer { ClipContents = true, CustomMinimumSize = new Vector2(0, 113) };
        hero.AddThemeStyleboxOverride("panel", Shape(Bg, Brass, 4, 2, 2));
        Body.AddChild(hero);
        hero.AddChild(new TextureRect
        {
            Texture = GD.Load<Texture2D>("res://images/library.webp"),
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered
        });
        hero.AddChild(new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            Texture = new GradientTexture2D
            {
                FillTo = Vector2.Right,
                Gradient = new Gradient
                {
                    Colors = [new Color(0.05f, 0.085f, 0.14f, 0.96f), new Color(0.05f, 0.085f, 0.14f, 0)],
                    Offsets = [0, 0.80f]
                }
            }
        });
        var margin = new MarginContainer();
        margin.AddThemeConstantOverride("margin_left", 14);
        hero.AddChild(margin);
        var caption = Col(margin, 4);
        caption.Alignment = BoxContainer.AlignmentMode.Center;
        var title = Lab(caption, "破碎的像素地牢", 22);
        title.AddThemeConstantOverride("shadow_offset_y", 2);
        title.AddThemeColorOverride("font_shadow_color", Colors.Black);
        Lab(caption, "v4.0.4   /   离线手册", 14, Gold);
    }

    private void ShelfTile(Control parent, int shelf, string title, string icon)
    {
        var button = Btn(parent, "", () => Go("items", new Map { ["shelf"] = shelf }));
        button.CustomMinimumSize = new Vector2(0, 74);
        var tint = ShelfAccents[(shelf - 1) % ShelfAccents.Length];
        button.TextureFilter = CanvasItem.TextureFilterEnum.Nearest;
        button.AddThemeStyleboxOverride("normal", Art.Frame(Tile.Lerp(tint, 0.045f), Edge.Lerp(tint, 0.23f)));
        button.AddThemeStyleboxOverride("pressed", Art.Frame(Active, Mint, true));
        var content = Col(button, 4);
        content.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        content.Alignment = BoxContainer.AlignmentMode.Center;
        var center = new CenterContainer();
        content.AddChild(center);
        var illustration = icon switch
        {
            "PotionOfHealing" => "@potion", "ScrollOfUpgrade" => "@scroll",
            "RingOfHaste" => "@ring", "DriedRose" => "TimekeepersHourglass",
            _ => icon
        };
        center.AddChild(new TextureRect
        {
            Texture = Art.Texture(illustration),
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            CustomMinimumSize = new Vector2(32, 32)
        });
        Lab(content, title, 14, Ink).HorizontalAlignment = HorizontalAlignment.Center;
        Passive(content);
    }

    private void Recent()
    {
        var recent = Record.Arr("recent");
        if (recent.Count == 0)
        {
            Heading("从这里开始");
            Entry(Body, "t/topic2-5");
            Entry(Body, "i/Longsword");
            Entry(Body, "m/Skeleton");
            return;
        }
        Heading("上次读到");
        for (int i = 0; i < Math.Min(recent.Count, 3); i++)
            Entry(Body, recent[i].AsString());
    }
}
