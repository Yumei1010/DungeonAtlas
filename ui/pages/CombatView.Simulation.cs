using System.Linq;
using Godot;
using static DungeonAtlas.UI.CombatWidgets;

namespace DungeonAtlas.UI;

internal sealed partial class CombatView
{
    public void SimPage()
    {
        if (Page.ContainsKey("requested") && SimLevel == Page.Int("selected"))
            Lab(Body, $"试算仅收录 6 个强化档位。已从 +{Page.Int("requested")} 切到相邻的 +{SimLevel}，可在下方切换。", 14, Gold);
        var enemies = Bridge.SimulationEnemies();
        var armors = Bridge.SimulationArmors();
        var levels = Bridge.SimulationLevels();
        if (enemies.Length == 0 || armors.Length == 0 || levels.Length == 0)
        {
            Lab(Body, "本地试算表暂无可用记录。", 15, Muted);
            return;
        }
        if (!enemies.Contains(Enemy)) Enemy = enemies.Contains("Skeleton") ? "Skeleton" : enemies[0];
        if (!armors.Contains(Armor)) Armor = armors.Contains("MailArmor") ? "MailArmor" : armors[0];
        if (!levels.Contains(SimLevel)) SimLevel = levels[0];

        var controls = Box(Body);
        Choose(controls, "攻击方", enemies, Enemy, Gold, ChoiceLabel, value => Enemy = value);
        Choose(controls, "护甲", armors, Armor, Mint, ChoiceLabel, value => Armor = value);
        Choose(controls, "强化等级", levels, SimLevel, Muted, n => "+" + n, value => SimLevel = value);

        var results = Bridge.ArmorSeries(Enemy, Armor);
        if (!results.TryGetValue(SimLevel, out var chosen))
        {
            Lab(Body, "当前组合缺少预计算结果，请改选其他等级。", 14, Muted);
            return;
        }
        RenderDamage(chosen.AsFloat64Array());
        RenderArmorGrowth(results, levels);
        Entry(Body, "m/" + Enemy);
        Entry(Body, "i/" + Armor);
    }

    private void RenderDamage(double[] chosen)
    {
        var mob = Mobs.Obj(Enemy);
        var gear = Bridge.GearStats(Armor, SimLevel);
        var panel = Box(Body);
        Lab(panel, "普通物理攻击命中后 · 平均扣血", 14, Muted);
        Lab(panel, Number(chosen[1]) + " 点", 28, Ink);
        Meter(panel, "完全抵消", chosen[0], Mint);
        Meter(panel, "至少扣 10 点生命", chosen[2], Gold);
        panel.AddChild(new HSeparator());
        Columns(panel, "伤害区间", "减伤区间", "力量需求");
        Columns(panel, Interval(mob.Val("min"), mob.Val("max")), Interval(gear["min"], gear["max"]),
            gear["strength"], true);
        Lab(Body, "按攻击已命中、力量达标计算。伤害与护甲减伤分别取样，已计入完全抵消的情况。未计闪避、武器格挡、技能、护盾和特殊攻击。", 13, Muted);
        if (Enemy == "Skeleton")
            Lab(Body, "骷髅死亡时的骨片爆炸另算，会独立掷两次减伤。", 13, Gold);
    }

    private void RenderArmorGrowth(Map results, int[] levels)
    {
        Lab(Body, "继续强化能减少多少扣血", 17, Gold);
        var growth = Box(Body);
        Columns(growth, "等级", "平均扣血", "完全抵消", true);
        foreach (var level in levels)
        {
            if (!results.TryGetValue(level, out var values)) continue;
            var row = values.AsFloat64Array();
            Columns(growth, "+" + level, row[1], Percent(row[0]), level == SimLevel);
        }
    }
}
