using System;
using Godot;

namespace DungeonAtlas.UI;

internal sealed class HomeView(Atlas app) : AtlasView(app)
{
    private static readonly (string Id, string Name)[] Tools =
    [
        ("compare", "装备对比"), ("sim", "护甲试算"), ("floors", "楼层轮换"), ("recipes", "炼金配方")
    ];

    public void Render()
    {
        Cover();
        var search = Btn(Body, "    搜索物品、怪物、机制或类名…", () => Go("search"));
        search.Alignment = HorizontalAlignment.Left;
        search.AddThemeColorOverride("font_color", Muted);

        Heading($"物品分类   ·   {Items.Count} 项");
        var tiles = Grid(Body, 4);
        var shelves = Shelves;
        for (int i = 0; i < shelves.Count; i++)
        {
            var shelf = shelves[i].AsGodotArray();
            ShelfTile(tiles, i + 1, shelf[0].AsString(), shelf[1].AsString());
        }

        Heading("改版工具");
        var tools = Grid(Body, 2);
        foreach (var (id, name) in Tools)
            Btn(tools, name, () => Go(id), true);

        Recent();
        Btn(Body, "资料来源与开源许可", () => Go("about"));
    }

    private void Cover()
    {
        var hero = new PanelContainer { ClipContents = true, CustomMinimumSize = new Vector2(0, 119) };
        hero.AddThemeStyleboxOverride("panel", new StyleBoxEmpty());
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
        Lab(caption, "破碎的像素地牢", 21);
        Lab(caption, "v4.0.4   /   离线手册", 13, Gold);
    }

    private void ShelfTile(Control parent, int shelf, string title, string icon)
    {
        var button = Btn(parent, "", () => Go("items", new Map { ["shelf"] = shelf }));
        button.CustomMinimumSize = new Vector2(0, 76);
        var content = Col(button, 1);
        content.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        content.Alignment = BoxContainer.AlignmentMode.Center;
        var center = new CenterContainer();
        content.AddChild(center);
        Sprite(center, icon, Icons.ContainsKey(icon) ? 26 : 32);
        Lab(content, title, 14).HorizontalAlignment = HorizontalAlignment.Center;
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
