using Godot;
using System;
using System.Linq;
using static DungeonAtlas.UI.CombatWidgets;

namespace DungeonAtlas.UI;

// All choices belong to this history entry. The two calculations deliberately
// separate hero armor from a boss's own damage reduction and phase constraints.
internal sealed class BossView(Atlas app) : AtlasView(app)
{
    private static Map[] Rows(Map row, string key) =>
        row.Arr(key).Select(v => v.AsGodotDictionary()).ToArray();

    private static string RangeText(int low, int high) => low == high ? low.ToString() : $"{low}～{high}";

    public void Render()
    {
        var bosses = Rows(AtlasData.Dictionary("bosses"), "bosses");
        int index = Math.Clamp(Page.Int("boss"), 0, bosses.Length - 1);
        var boss = bosses[index];
        bool hard = Page.Flag("hard");
        var mode = Rows(boss, "modes")[hard ? 1 : 0];
        var stages = Rows(mode, "stages");
        int phase = Math.Clamp(Page.Int("phase"), 0, stages.Length - 1);
        var stage = stages[phase];
        var selector = Row(Body);
        Sprite(selector, boss.Str("id"), 42);
        Pick(selector, bosses.Select(b => $"第 {b.Int("depth")} 层  ·  {b.Str("name")}"), index,
            i => ChooseFight(selector, i, hard, 0));
        var difficulty = Row(Body, 6);
        Btn(difficulty, "常规", () => ChooseFight(selector, index, false, phase), !hard);
        Btn(difficulty, "绝命头目", () => ChooseFight(selector, index, true, phase), hard);
        Pick(Body, stages.Select(s => $"{s.Str("name")}  ·  生命 {RangeText(s.Int("low"), s.Int("high"))}"), phase,
            i => ChooseFight(selector, index, hard, i));

        var panel = Box(Body, new Color("#183131"));
        bool guarded = stage.Str("rule") == "guard";
        Columns(panel, "生命上限", "基础闪避", "基础减伤");
        Columns(panel, mode.Int("hp").ToString(), stage.Int("evasion"), RangeText(0, stage.Int("dr")), true);
        Lab(panel, stage.Str("note"), 14, guarded ? Gold : Ink);

        Incoming(stage);
        Outgoing(boss, stage, mode.Int("hp"), guarded);
        Heading("打法、计分与关联条目");
        foreach (var id in boss.Arr("links")) Entry(Body, id.AsString());
        App.Details.Sources(new GArray { new GArray { "首领面板与阶段",
            RootUrl + "blob/2c0f83b57a248008c7db2c54f41c8f2a39c03475/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/" + boss.Str("src") } });
    }

    private void ChooseFight(Control owner, int index, bool hard, int phase)
    {
        if (!owner.IsInsideTree()) return;
        // The extra DM-300 charge adds two stages. Map the finishing stage by
        // meaning when switching difficulty and map the extra cycle to the last.
        if (index == 2 && hard != Page.Flag("hard"))
            phase = hard ? (phase == 4 ? 6 : phase) : (phase switch { 4 => 2, 5 => 3, 6 => 4, _ => phase });
        // The same move is available in both modes, so keep it for comparisons.
        if (hard == Page.Flag("hard")) Page.Remove("move");
        Page["boss"] = index;
        Page["hard"] = hard;
        Page.Remove("hp");
        Page.Remove("subjects");
        Page.Remove("sources");
        Change("phase", phase);
    }

    private void Incoming(Map stage)
    {
        Heading("英雄承伤  ·  单次命中");
        var box = Box(Body);
        var moves = Rows(stage, "moves");
        int choice = Math.Clamp(Page.Int("move"), 0, moves.Length - 1);
        var attack = moves[choice];
        Pick(box, moves.Select(m => m.Str("name") + "  ·  " + RangeText(m.Int("low"), m.Int("high"))), choice,
            i => { if (box.IsInsideTree()) Expand("move", i); });
        string accuracy = attack.Str("accuracy") switch
        {
            "陷阱" => "陷阱直伤", "范围" => "范围伤害", "法术" => "法术攻击", "无限" => "无限命中",
            var skill => $"命中 {skill}"
        };
        bool armored = attack.Flag("armor");
        int low = 0, high = 0;
        if (armored)
        {
            var armors = Bridge.SimulationArmors();
            string selected = Page.Str("armor", "MailArmor");
            if (!armors.Contains(selected)) selected = armors[0];
            int last = Bridge.GearLimits(selected)[1];
            int level = Math.Clamp(Page.Int("level", 3), 0, last);
            var gear = Bridge.GearStats(selected, level);
            low = gear.Int("min");
            high = gear.Int("max");
            var controls = Row(box, 6);
            Sprite(controls, selected, 34);
            Pick(controls, armors.Select(a => Items.Obj(a).Str("name")), Array.IndexOf(armors, selected),
                i => { if (box.IsInsideTree()) Expand("armor", armors[i]); });
            Pick(controls, Enumerable.Range(0, last + 1).Select(i => "+" + i), level,
                i => { if (box.IsInsideTree()) Expand("level", i); });
            Lab(box, $"{accuracy}  ·  减伤 {RangeText(low, high)}  ·  力量需求 {gear.Int("strength")}", 14, Muted);
        }
        else
            Lab(box, $"{accuracy}  ·  跳过普通护甲减伤", 14, Muted);

        var result = BossCombat.Incoming(attack.Int("low"), attack.Int("high"), low, high);
        Lab(box, $"平均扣血 {Number(result.Average)} 点", 21, Gold);
        Meter(box, "完全抵消", result.Blocked, Mint);
        Meter(box, "至少扣 10 点生命", result.Heavy, Rose);
        Lab(Body, "按基础值、力量达标计算。伤害与减伤分别按三角分布估算。闪避、抗性、武器格挡、护盾、持续效果与其他增减伤另计。", 13, Muted);
    }

    private void Outgoing(Map boss, Map stage, int total, bool guarded)
    {
        Heading("攻击首领  ·  单次命中");
        var box = Box(Body);
        if (guarded)
        {
            Lab(box, "本体免伤  ·  直接扣血 0 点", 17, Gold);
            if (boss.Str("id") == "DwarfKing")
            {
                var shield = Lab(box, "", 15, Mint);
                Adjust(box, "已解除标记", "subjects", 0, total / 25, 0, count =>
                    shield.Text = $"剩余护盾 {total - count * 25} 点  ·  还需 {total / 25 - count} 个标记");
            }
            else if (boss.Str("id") == "DM300")
            {
                var tower = Lab(box, "", 15, Mint);
                Adjust(box, "打塔伤害", "tower", 0, 120, 36, value =>
                    tower.Text = $"能量塔压缩后承伤 {BossCombat.PylonDamage(value)} 点");
            }
            else Lab(box, "消灭当前轮次的全部拳头后，再切换到下一阶段。", 14, Muted);
            return;
        }

        int current = stage.Int("high"), raw = 36;
        bool defer = stage.Str("rule") == "defer";
        int width = stage.Str("rule") == "bracket" ? total / 8 : 0;
        var readout = Lab(box, "", 16, Mint);
        var outcome = Lab(box, "", 14, Ink);
        void Update()
        {
            var roll = BossCombat.Strike(raw, stage.Int("dr"), current, stage.Int("floor"), width, defer);
            string action = defer ? "新增延迟伤害" : "直接扣血";
            readout.Text = $"{action} {RangeText(roll.Min, roll.Max)} 点  ·  平均 {Number(roll.Average)}";
            outcome.Text = defer
                ? $"本次即时扣血 0 点。延迟池原本为空时，首跳 {RangeText(First(roll.Min), First(roll.Max))} 点。"
                : $"命中后剩余生命 {RangeText(current - roll.Max, current - roll.Min)} 点";
        }
        Adjust(box, "当前生命", "hp", stage.Int("low"), current, current, value => { current = value; Update(); });
        Adjust(box, "减伤前伤害", "raw", 0, 120, 36, value => { raw = value; Update(); });
        Lab(box, "给定一次物理伤害，计入首领基础减伤和阶段锁血。额外护盾、生命链接及其他状态另计。", 13, Muted);
        static int First(int pool) => pool == 0 ? 0 : Math.Max(1, pool / 10);
    }

    private void Adjust(Control parent, string title, string key, int low, int high, int fallback, Action<int> update)
    {
        var row = Row(parent, 5);
        Lab(row, title, 14, Muted).VerticalAlignment = VerticalAlignment.Center;
        var slider = new HSlider
        {
            MaxValue = high, MinValue = low, Step = 1, Scrollable = false,
            Value = Math.Clamp(Page.Int(key, fallback), low, high),
            CustomMinimumSize = new Vector2(0, 38)
        };
        var less = SmallButton(row, "−", () => { if (row.IsInsideTree()) slider.Value--; }, false, 44);
        var label = Lab(row, "", 17, Gold);
        label.HorizontalAlignment = HorizontalAlignment.Center;
        label.VerticalAlignment = VerticalAlignment.Center;
        var more = SmallButton(row, "＋", () => { if (row.IsInsideTree()) slider.Value++; }, false, 44);
        parent.AddChild(slider);
        void Refresh(int value)
        {
            label.Text = value.ToString();
            less.Disabled = value <= low;
            more.Disabled = value >= high;
            update(value);
        }
        slider.ValueChanged += next =>
        {
            if (!row.IsInsideTree()) return;
            Page[key] = (int)next;
            Refresh((int)next);
        };
        Refresh((int)slider.Value);
    }
}
