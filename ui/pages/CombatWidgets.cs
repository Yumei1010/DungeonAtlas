using System;
using System.Globalization;
using System.Linq;
using Godot;

namespace DungeonAtlas.UI;

/// Shared stat formatting, selectors, comparison rows and probability meters.
internal static class CombatWidgets
{
    public static string Number(Variant value) => value.VariantType switch
    {
        Variant.Type.Nil => "—",
        Variant.Type.Int or Variant.Type.Float =>
            value.AsDouble().ToString("F4", CultureInfo.InvariantCulture).TrimEnd('0').TrimEnd('.'),
        _ => Text(value)
    };

    public static string Interval(Variant low, Variant high) =>
        low.VariantType == Variant.Type.Nil || high.VariantType == Variant.Type.Nil
            ? "—" : $"{Number(low)}～{Number(high)}";

    public static string Percent(double value) => Number(value) + "%";

    public static void Selector<T>(Control parent, string title, T[] options, T selected,
        Color tint, Func<T, string> format, Action<T> change, Texture2D? sprite = null)
    {
        var bar = Row(parent);
        if (sprite != null)
        {
            bar.AddChild(new TextureRect
            {
                Texture = sprite, CustomMinimumSize = new Vector2(24, 24),
                TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
                StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
                ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
                SizeFlagsVertical = Control.SizeFlags.ShrinkCenter
            });
        }
        var caption = Lab(bar, title, 14, tint);
        caption.SizeFlagsHorizontal = Control.SizeFlags.ShrinkBegin;
        caption.CustomMinimumSize = new Vector2(62, caption.CustomMinimumSize.Y);
        caption.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
        Pick(bar, options.Select(format), Math.Max(0, Array.IndexOf(options, selected)), index =>
        {
            if ((uint)index < (uint)options.Length) change(options[index]);
        });
    }

    public static void Columns(Control parent, string title, Variant first, Variant second, bool accent = false)
    {
        var bar = Row(parent);
        void Cell(string text, Color color, HorizontalAlignment alignment)
        {
            var label = Lab(bar, text, accent ? 15 : 14, color);
            label.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
            label.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
            label.HorizontalAlignment = alignment;
        }
        Cell(title, accent ? Ink : Muted, HorizontalAlignment.Left);
        Cell(Number(first), accent ? Gold : Ink, HorizontalAlignment.Center);
        Cell(Number(second), accent ? Mint : Ink, HorizontalAlignment.Center);
    }

    public static void Meter(Control parent, string title, double percent, Color tint)
    {
        var line = Row(parent);
        Lab(line, title, 14, Ink);
        Lab(line, Percent(percent), 15, tint).HorizontalAlignment = HorizontalAlignment.Right;
        var gauge = new ProgressBar
        {
            ShowPercentage = false,
            Step = 0.0001,
            Value = Math.Clamp(percent, 0, 100),
            CustomMinimumSize = new Vector2(0, 6)
        };
        static StyleBoxFlat Rounded(Color color)
        {
            var style = new StyleBoxFlat { BgColor = color };
            style.SetCornerRadiusAll(3);
            return style;
        }
        gauge.AddThemeStyleboxOverride("background", Rounded(new Color(Muted, 0.2f)));
        gauge.AddThemeStyleboxOverride("fill", Rounded(tint));
        parent.AddChild(gauge);
    }
}
