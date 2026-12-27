using System;
using Godot;
using static DungeonAtlas.UI.CombatWidgets;

namespace DungeonAtlas.UI;

/// Keeps the two tools' selections independent when navigating to and from detail pages.
internal sealed partial class CombatView(Atlas app) : AtlasView(app)
{
    public string Left { get; set; } = "Longsword";
    public string Right { get; set; } = "RunicBlade";
    public int Level { get; set; } = 3;
    public string Enemy { get; set; } = "Skeleton";
    public string Armor { get; set; } = "MailArmor";
    public int SimLevel { get; set; } = 3;

    public string TcNum(Variant value) => Number(value);

    private string NameOf(string key)
    {
        if (key == "TippedDart") return "涂药飞镖";
        if (Items.ContainsKey(key)) return Items.Obj(key).Str("name", key);
        return Mobs.ContainsKey(key) ? Mobs.Obj(key).Str("name", key) : key;
    }

    private string ChoiceLabel(string key)
    {
        if (key == "TippedDart") return "涂药飞镖（通用）";
        if (!Items.ContainsKey(key)) return NameOf(key);
        var tier = Items.Obj(key).Val("tier");
        if (tier.VariantType == Variant.Type.Nil || Text(tier).Length == 0) return NameOf(key);
        return $"{Number(tier)} 阶 · {NameOf(key)}";
    }

    private void Choose<T>(Control parent, string title, T[] keys, T selected, Color tint,
        Func<T, string> label, Action<T> update)
    {
        string icon = selected switch
        {
            "TippedDart" => "Dart",
            string key => key,
            _ => "StoneOfAugmentation"
        };
        Selector(parent, title, keys, selected, tint, label, value =>
        {
            Page.Remove("requested");
            update(value);
            Repaint();
        }, Art.Texture(icon));
    }

    public void UseGear(string k, bool armor)
    {
        var level = Page.Int("level");
        if (armor)
        {
            Armor = k;
            SimLevel = Bridge.ArmorLevel(level);
            if (SimLevel == level) Go("sim");
            else Go("sim", new Map { ["requested"] = level, ["selected"] = SimLevel });
            return;
        }

        Left = k;
        if (Left == Right) Right = k == "Longsword" ? "RunicBlade" : "Longsword";
        Level = level;
        Go("compare");
    }

    public void FaceMob(string k)
    {
        Enemy = k;
        Go("sim");
    }
}
