using Godot;
using System;
using System.Collections.Generic;
using System.Globalization;

namespace DungeonAtlas.UI;

// Shared palette and control builders. Event handlers are owned by their controls.
internal static class Widgets
{
    public static readonly Color Ink = new("#f7f2e7"), Muted = new("#b4bed6"),
        Mint = new("#80e3c6"), Gold = new("#ffcf78"), Bg = new("#10121e"),
        Tile = new("#202539"), Edge = new("#414961"), Active = new("#163c3c"),
        Brass = new("#9c7847"), Rose = new("#f49b86"), Lilac = new("#bea6ff");
    public const string RootUrl = "https://github.com/00-Evan/shattered-pixel-dungeon/";

    public static string Text(Variant value)
    {
        if (value.VariantType == Variant.Type.Nil) return "<null>";
        if (value.VariantType == Variant.Type.Float)
        {
            double number = value.AsDouble();
            return number.ToString(number == Math.Truncate(number) ? "0.0" : "G14", CultureInfo.InvariantCulture);
        }
        return value.AsString();
    }

    public static void Wipe(Node parent)
    {
        foreach (var node in parent.GetChildren())
        {
            parent.RemoveChild(node);
            node.QueueFree();
        }
    }

    public static T Flex<T>(T n) where T : Control
    {
        n.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        return n;
    }

    public static StyleBoxFlat Shape(Color bg, Color? border = null, int radius = 5, int px = 12, int py = 10)
    {
        var style = new StyleBoxFlat
        {
            AntiAliasing = false, CornerDetail = 1, BgColor = bg, BorderColor = border ?? Edge, ContentMarginLeft = px,
            ContentMarginRight = px, ContentMarginTop = py, ContentMarginBottom = py
        };
        style.SetBorderWidthAll(1);
        style.SetCornerRadiusAll(radius);
        return style;
    }

    private static T Stack<T>(Control parent, T stack, int sep) where T : BoxContainer
    {
        stack.AddThemeConstantOverride("separation", sep);
        parent.AddChild(stack);
        return stack;
    }

    public static VBoxContainer Col(Control parent, int sep = 9) => Stack(parent, new VBoxContainer(), sep);
    public static HBoxContainer Row(Control parent, int sep = 8) => Stack(parent, new HBoxContainer(), sep);

    public static GridContainer Grid(Control parent, int n)
    {
        var grid = new GridContainer { Columns = n };
        grid.AddThemeConstantOverride("h_separation", 8);
        grid.AddThemeConstantOverride("v_separation", 8);
        parent.AddChild(grid);
        return grid;
    }

    public static VBoxContainer Box(Control parent, Color? bg = null)
    {
        var panel = new PanelContainer();
        panel.AddThemeStyleboxOverride("panel", Shape(bg ?? Tile));
        parent.AddChild(panel);
        return Col(panel, 7);
    }

    public static Label Lab(Control parent, string text, int size = 15, Color? color = null)
    {
        var label = new Label { Text = text, AutowrapMode = TextServer.AutowrapMode.WordSmart };
        label.AddThemeFontSizeOverride("font_size", size);
        label.AddThemeColorOverride("font_color", color ?? Ink);
        label.AddThemeConstantOverride("line_spacing", 3);
        parent.AddChild(label);
        return Flex(label);
    }

    public static void ThemeButton(Button b, bool on = false)
    {
        b.AddThemeStyleboxOverride("normal", Shape(on ? Active : Tile, on ? new Color("#4e9381") : Edge, 5, 7, 7));
        b.AddThemeStyleboxOverride("pressed", Shape(new Color("#2c5552"), Mint, 5, 7, 7));
        b.AddThemeStyleboxOverride("hover", Shape(new Color("#31374b"), new Color("#817458"), 5, 7, 7));
        b.AddThemeStyleboxOverride("focus", new StyleBoxEmpty());
        b.AddThemeColorOverride("font_color", on ? Mint : Ink);
        b.AddThemeColorOverride("font_hover_color", Gold);
        b.AddThemeStyleboxOverride("disabled", Shape(Bg, Tile, 5, 7, 7));
        b.AddThemeColorOverride("font_disabled_color", Muted.Darkened(0.23f));
        b.AddThemeColorOverride("font_pressed_color", Mint);
        b.AddThemeFontSizeOverride("font_size", 15);
        b.CustomMinimumSize = new Vector2(0, 45);
        b.FocusMode = Control.FocusModeEnum.None;
        b.ClipText = true;
        b.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        Flex(b);
    }

    public static Button Btn(Control parent, string text, Action action, bool on = false)
    {
        var button = new Button { Text = text };
        parent.AddChild(button);
        button.Pressed += action;
        ThemeButton(button, on);
        return button;
    }

    public static Button SmallButton(Control parent, string text, Action action, bool active = false, int w = 54)
    {
        var button = Btn(parent, text, action, active);
        button.SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter;
        button.CustomMinimumSize = new Vector2(w, 45);
        button.AddThemeFontSizeOverride("font_size", 14);
        return button;
    }

    public static OptionButton Pick(Control parent, IEnumerable<string> labels, int index, Action<int> callback)
    {
        var button = new OptionButton { FitToLongestItem = false };
        foreach (string option in labels) button.AddItem(option);
        parent.AddChild(button);
        ThemeButton(button);
        button.Select(index);
        button.ItemSelected += i => callback((int)i);
        var popup = button.GetPopup();
        popup.AddThemeFontSizeOverride("font_size", 16);
        popup.AddThemeConstantOverride("v_separation", 18);
        return button;
    }

    public static void Passive(Control n)
    {
        n.MouseFilter = Control.MouseFilterEnum.Ignore;
        foreach (var child in n.GetChildren())
            if (child is Control nested) Passive(nested);
    }

    public static HBoxContainer Inset(Control b, int px = 12, int py = 8)
    {
        var row = Row(b, 11);
        row.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        row.OffsetLeft = px;
        row.OffsetTop = py;
        row.OffsetRight = -px;
        row.OffsetBottom = -py;
        return row;
    }

    public static void Stats(Control parent, params (string Name, string? Value)[] pairs)
    {
        var rows = Grid(parent, 2);
        foreach (var (title, value) in pairs)
        {
            if (value is null or "—") continue;
            var panel = Flex(new PanelContainer());
            panel.AddThemeStyleboxOverride("panel", Shape(new Color("#161b2b"), new Color("#34394e"), 3, 9, 5));
            rows.AddChild(panel);
            var cell = Col(panel, 0);
            Lab(cell, title, 12, Muted);
            var tint = title switch
            {
                "伤害" or "普通伤害" or "单件价值" or "伏击伤害" => Gold,
                "生命" or "力量需求" => Rose,
                "基础减伤" or "减伤" or "分解能量" or "武器格挡" => Mint,
                _ => Ink
            };
            Lab(cell, value, 17, tint);
        }
    }

    public static void OpenSrc(string url)
    {
        if (url.StartsWith(RootUrl, StringComparison.Ordinal)) OS.ShellOpen(url);
    }
}
