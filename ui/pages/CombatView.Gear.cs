using System;
using Godot;
using static DungeonAtlas.UI.CombatWidgets;

namespace DungeonAtlas.UI;

internal sealed partial class CombatView
{
    public void GearPanel(string k, bool isArmor)
    {
        var limits = Bridge.GearLimits(k);
        if (limits.Length != 2) return;
        var (start, last) = (limits[0], limits[1]);
        var bow = start == 1;
        var value = Math.Clamp(Page.Int("level", start), start, last);
        var panel = Box(Body);
        var bar = Row(panel);
        Lab(bar, bow ? "英雄等级" : "强化等级", 15, Muted).VerticalAlignment = VerticalAlignment.Center;
        var less = SmallButton(bar, "−", () => AdjustLevel(-1), false, 44);
        var label = Lab(bar, "", 17, Gold);
        label.HorizontalAlignment = HorizontalAlignment.Center;
        label.VerticalAlignment = VerticalAlignment.Center;
        var more = SmallButton(bar, "＋", () => AdjustLevel(1), false, 44);
        var slider = new HSlider
        {
            MinValue = start, MaxValue = last, Step = 1, Value = value,
            CustomMinimumSize = new Vector2(0, 33), Scrollable = false
        };
        slider.TextureFilter = CanvasItem.TextureFilterEnum.Nearest;
        var handle = Art.Texture("EnergyCrystal");
        slider.AddThemeIconOverride("grabber", handle);
        slider.AddThemeIconOverride("grabber_highlight", handle);
        slider.AddThemeStyleboxOverride("slider", Shape(Bg, Edge, 2, 0, 3));
        slider.AddThemeStyleboxOverride("grabber_area", Shape(new Color("#488d97"), Mint, 2, 0, 3));
        slider.AddThemeStyleboxOverride("grabber_area_highlight", Shape(Mint, Ink, 2, 0, 3));
        panel.AddChild(slider);
        var details = Col(panel);
        void UpdateLevel(int current)
        {
            label.Text = (bow ? "Lv. " : "+") + current;
            less.Disabled = current == start;
            more.Disabled = current == last;
            GearData(details, k, isArmor, current);
        }
        UpdateLevel(value);
        // Keep the slider alive during a drag and rebuild only its value labels.
        slider.ValueChanged += next =>
        {
            Page["level"] = (int)next;
            UpdateLevel((int)next);
        };
        if (!bow)
            Btn(panel, isArmor ? "用这件护甲试算" : "与其他武器对比", () => UseGear(k, isArmor), true);
    }

    public void AdjustLevel(int delta)
    {
        var limits = Bridge.GearLimits(Id[(Id.IndexOf('/') + 1)..]);
        if (limits.Length == 2)
            Expand("level", Math.Clamp(Page.Int("level", limits[0]) + delta, limits[0], limits[1]));
    }

    private void GearData(Control parent, string key, bool isArmor, int level)
    {
        Wipe(parent);
        var g = Bridge.GearStats(key, level);
        if (g.Count == 0) return;
        string? Raw(string field) => g[field].VariantType == Variant.Type.Nil ? null : Text(g[field]);
        Stats(parent,
            (isArmor ? "减伤" : "伤害", Interval(g["min"], g["max"])),
            ("区间中点", Number(g["midpoint"])),
            ("力量需求", Raw("strength")),
            ("伏击伤害", Interval(g["surprise"], g["max"])),
            ("武器格挡", Interval(g["block_min"], g["block_max"])),
            ("命中倍率", Raw("acc") is { } acc ? "×" + acc : null),
            ("攻击耗时", Raw("delay")), ("触及格数", Raw("reach")),
            ("基础耐久", Raw("uses")), ("武技", Raw("skill")));
        Lab(parent, "按基础属性计算，未计倾向、额外力量和戒指加成。" + Raw("note"), 13, Muted);
    }
}
