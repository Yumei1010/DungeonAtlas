using System;
using System.Linq;
using Godot;
using static DungeonAtlas.UI.CombatWidgets;

namespace DungeonAtlas.UI;

internal sealed partial class CombatView
{
    private static readonly int[] Upgrades = Enumerable.Range(0, 21).ToArray();
    private static readonly string[] ComparisonTitles =
    [
        "基础伤害", "区间均值", "力量需求", "命中倍率", "回合／击", "攻击／回合",
        "触及格数", "伏击下限", "武器格挡", "武技", "基础耐久"
    ];

    public GArray TcData(string key, int upgrade)
    {
        var g = Bridge.GearStats(key, upgrade);
        if (g.Count == 0) return new GArray();
        var surprise = g["surprise"].VariantType == Variant.Type.Nil ? g["min"] : g["surprise"];
        if (!g.Flag("can_ambush")) surprise = "无伏击";
        Variant accuracy = default;
        if (g["acc"].VariantType != Variant.Type.Nil) accuracy = "×" + Number(g["acc"]);
        return new GArray
        {
            Interval(g["min"], g["max"]), g["midpoint"], g["strength"], accuracy,
            g["delay"], g["rate"], g["reach"], surprise, Interval(g["block_min"], g["block_max"]),
            g["skill"], g["uses"]
        };
    }

    public void ComparePage()
    {
        var choices = Bridge.WeaponChoices(Items);
        if (!choices.Contains(Left)) Left = "Longsword";
        if (!choices.Contains(Right)) Right = "RunicBlade";
        Level = Math.Clamp(Level, 0, 20);

        var controls = Box(Body);
        Choose(controls, "武器一", choices, Left, Gold, ChoiceLabel, value => Left = value);
        Choose(controls, "武器二", choices, Right, Mint, ChoiceLabel, value => Right = value);
        Choose(controls, "强化等级", Upgrades, Level, Muted, n => "+" + n, value => Level = value);

        var a = TcData(Left, Level);
        var b = TcData(Right, Level);
        var panel = Box(Body);
        Columns(panel, "+" + Level, NameOf(Left), NameOf(Right), true);
        panel.AddChild(new HSeparator());
        for (var i = 0; i < ComparisonTitles.Length; i++)
        {
            if (i > 5 && a[i].VariantType == Variant.Type.Nil && b[i].VariantType == Variant.Type.Nil) continue;
            Columns(panel, ComparisonTitles[i], a[i], b[i]);
        }
        RenderComparisonNotes();
        RenderGrowth();
        RenderEquipmentLinks();
    }

    private bool HasWeapon(string key) => Left == key || Right == key;

    private void RenderComparisonNotes()
    {
        var details = "按相同有效等级比较，未计力量盈余、超重、附魔、倾向及额外特效。破折号表示该项不适用或数据缺失。";
        if (HasWeapon("Dart") || HasWeapon("TippedDart"))
            details += " 飞镖按无弩时的有效伤害加成计算，涂药效果另算。";
        if (HasWeapon("Crossbow") || HasWeapon("MagesStaff"))
            details += " 十字弩和法师魔杖只列近战伤害。";
        if (HasWeapon("Shuriken"))
            details += " 手里剑的瞬投另有冷却。";
        Lab(Body, details, 13, Muted);
    }

    private void RenderGrowth()
    {
        Lab(Body, "各强化等级的伤害上限", 17, Gold);
        var growth = Box(Body);
        Columns(growth, "等级", NameOf(Left), NameOf(Right), true);
        var leftGrowth = Bridge.GrowthCaps(Left);
        var rightGrowth = Bridge.GrowthCaps(Right);
        foreach (int level in Upgrades)
        {
            if (level is 0 or 1 or 3 or 5 or 6 or 10 or 15 or 20 || level == Level)
                Columns(growth, "+" + level, leftGrowth[level], rightGrowth[level], level == Level);
        }
    }

    private void RenderEquipmentLinks()
    {
        Lab(Body, "查看装备", 17, Gold);
        if (Items.ContainsKey(Left)) Entry(Body, "i/" + Left);
        if (Right != Left && Items.ContainsKey(Right)) Entry(Body, "i/" + Right);
        if (HasWeapon("TippedDart") && !HasWeapon("Dart") && Items.ContainsKey("Dart"))
            Entry(Body, "i/Dart");
        if (Items.ContainsKey("SpiritBow"))
        {
            Lab(Body, "灵能弓按英雄等级成长，可在详情中单独查询。", 13, Muted);
            Entry(Body, "i/SpiritBow");
        }
    }
}
