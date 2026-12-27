using Godot;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;

namespace DungeonAtlas.UI;

// The navigation entry owns the scratchpad. Following a rule or badge link and
// returning restores it, without writing test scores to the local bookshelf.
internal sealed class ScoreView(Atlas app) : AtlasView(app)
{
    private static readonly int[] Targets = [5000, 25000, 100000, 250000, 1000000];
    private static readonly string[] Totals = ["progress", "treasure", "explore", "bosses", "quests"];
    private static string Format(int value) => value.ToString("N0", CultureInfo.InvariantCulture);
    private static string Factor(float value) => value.ToString("0.##", CultureInfo.InvariantCulture);

    private readonly List<(string Key, string Caption, int Min, int Max, LineEdit Edit)> _inputs = [];
    private Label _result = null!, _equation = null!, _gap = null!, _minimum = null!, _footer = null!;
    private Button _apply = null!;
    private int Target => Page.Int("target", 4);
    private bool Detailed => Page.Flag("details");
    private string Badge(int index) => Entries.Obj($"badge/HIGH_SCORE_{index + 1}").Str("name");

    public void Render()
    {
        var card = Box(Body, new Color("#183131"));
        var top = Row(card);
        Sprite(top, "Badge_125", 35);
        var stack = Flex(Col(top, 1));
        Lab(stack, "预计总分", 13, Mint);
        _result = Lab(stack, "", 26, Gold);
        SmallButton(top, "计分规则", () => Go("index", new Map { ["kind"] = "score" }), false, 80);
        _equation = Lab(card, "", 14);
        _gap = Lab(card, "", 15, Gold);
        _minimum = Lab(card, "", 13, Mint);

        var target = Row(Body);
        Pick(target, Enumerable.Range(0, Targets.Length).Select(i => $"{Badge(i)} · {Format(Targets[i])}"),
            Target, i => SetOption(card, "target", i));
        SmallButton(target, "看徽章", () => Go($"badge/HIGH_SCORE_{Target + 1}"), false, 76);
        var choices = Row(Body);
        Pick(choices, ["未获胜 ×1", "获胜 ×2", "返回地表 ×2.5"], Page.Int("ending"), i => SetOption(card, "ending", i));
        Pick(choices, Enumerable.Range(0, 10).Select(i => $"{i} 挑战 ×{Factor(RunScore.ChallengeFactor(i))}"),
            Page.Int("challenges"), i => SetOption(card, "challenges", i));

        var mode = Row(Body);
        Btn(mode, "录入小计", () => { if (card.IsInsideTree()) Change("details", false); }, !Detailed);
        Btn(mode, "明细估算", () => { if (card.IsInsideTree()) Change("details", true); }, Detailed);
        _inputs.Clear();
        if (Detailed) DetailedInputs();
        else
        {
            var fields = Box(Body);
            Lab(fields, "填入结算页的五项分数，空白按 0 计。", 14, Muted);
            Number(fields, "progress", "游戏进度", 50000);
            Number(fields, "treasure", "寻宝", 20000);
            Number(fields, "explore", "探索", 20000);
            Number(fields, "bosses", "首领战", 20000);
            Number(fields, "quests", "任务", 10000);
        }
        _footer = Lab(Body, "", 14, Gold);
        var controls = Row(Body);
        if (Detailed)
            _apply = Btn(controls, "将明细填入小计", () =>
            {
                if (card.IsInsideTree() && Calculate(out var score) == "")
                {
                    SetTotals(score);
                    Change("details", false);
                }
            }, true);
        else
            Btn(controls, "六挑战示例", () =>
            {
                if (!card.IsInsideTree()) return;
                App.GetViewport().GuiReleaseFocus();
                SetTotals(new RunScore(50000, 18000, 15000, 14000, 8000));
                Page["ending"] = 2;
                Page["challenges"] = 6;
                Change("target", 4);
            });
        Btn(controls, "清空分项", () =>
        {
            if (!card.IsInsideTree()) return;
            App.GetViewport().GuiReleaseFocus();
            foreach (var input in _inputs) Page.Remove(input.Key);
            Change("details", Detailed);
        });
        Lab(Body, "试算仅供规划。查看相关资料后可返回继续填写，试算结果与本机徽章记录相互独立。", 13, Muted);
        Entry(Body, "score/Overview");
        Refresh();
    }

    private void SetTotals(RunScore score)
    {
        int[] values = [score.Progress, score.Treasure, score.Exploration, score.Bosses, score.Quests];
        for (int i = 0; i < Totals.Length; i++) Page[Totals[i]] = values[i].ToString(CultureInfo.InvariantCulture);
    }

    private void DetailedInputs()
    {
        Lab(Body, "明细与小计分开填写。核对后点底部按钮，将明细结果带回小计页。", 14, Muted);
        var run = Box(Body);
        Lab(run, "进度与财富", 15, Gold);
        Number(run, "level", "英雄等级", 30, 1);
        Number(run, "depth", "主线最深层", 26, 1);
        Number(run, "gold", "累计金币", 99999999);
        Number(run, "held", "持有物价值", 99999999);
        var floors = Box(Body);
        Lab(floors, "探索  ·  按每层遗漏的房间数归类", 15, Gold);
        Lab(floors, "只统计已记录的主线普通层，合计最多 20 层。", 13, Muted);
        Number(floors, "full", "完整探索的层数", 20);
        Number(floors, "one", "漏 1 房的层数", 20);
        Number(floors, "two", "漏 2 房的层数", 20);
        Number(floors, "other", "漏 ≥3 房的层数", 20);
        var fights = Box(Body);
        Lab(fights, "首领与任务  ·  填扣分后的各项净分", 15, Gold);
        Lab(fights, "负分和未完成项留空，按 0 分处理。", 13, Muted);
        Number(fights, "goo", "粘咕", 1000);
        Number(fights, "tengu", "天狗", 2000);
        Number(fights, "dm", "DM-300", 3000);
        Number(fights, "king", "矮人国王", 4000);
        Number(fights, "yog", "Yog-Dzewa", 10000);
        Number(fights, "ghost", "幽灵", 1000);
        Number(fights, "wand", "杖匠", 2000);
        Number(fights, "smith", "铁匠", 3000);
        Number(fights, "imp", "小恶魔", 4000);
    }

    private void Number(Control box, string key, string caption, int max, int min = 0)
    {
        var row = Row(box);
        Lab(row, caption, 15).VerticalAlignment = VerticalAlignment.Center;
        var edit = new LineEdit
        {
            Text = Page.Str(key, min == 0 ? "" : "1"),
            PlaceholderText = max > 50000 ? "0" : $"{min}～{max}",
            Alignment = HorizontalAlignment.Right, VirtualKeyboardEnabled = true,
            VirtualKeyboardType = LineEdit.VirtualKeyboardTypeEnum.Number,
            CustomMinimumSize = new Vector2(130, 44)
        };
        edit.AddThemeStyleboxOverride("normal", Shape(Bg, Edge, 4, 9, 6));
        edit.AddThemeStyleboxOverride("focus", Shape(Bg, Mint, 4, 9, 6));
        edit.AddThemeColorOverride("font_placeholder_color", Muted);
        row.AddChild(edit);
        _inputs.Add((key, caption, min, max, edit));
        // A typed digit may reach the widget before the deferred TextChanged signal.
        // Capture this navigation entry rather than whichever one is current on blur.
        var owner = Page;
        edit.FocusExited += () => { if (edit.IsInsideTree()) owner[key] = edit.Text; };
        edit.TextChanged += value =>
        {
            if (!edit.IsInsideTree()) return;
            Page[key] = value;
            Refresh();
        };
        edit.FocusEntered += () => { if (edit.IsInsideTree()) Scroller.EnsureControlVisible(edit); };
        edit.TextSubmitted += _ =>
        {
            if (!edit.IsInsideTree()) return;
            edit.ReleaseFocus();
            DisplayServer.VirtualKeyboardHide();
        };
    }

    private void SetOption(Control source, string key, int value)
    {
        if (!source.IsInsideTree()) return;
        Page[key] = value;
        Refresh();
    }

    private string Calculate(out RunScore points)
    {
        points = default;
        var n = new Dictionary<string, int>();
        string error = "";
        foreach (var (key, caption, min, max, edit) in _inputs)
        {
            string value = edit.Text.Trim().Replace('，', ',');
            if (value.Length <= 12 && Regex.IsMatch(value, @"^[0-9]{1,3}(,[0-9]{3})+$"))
                value = value.Replace(",", "");
            bool ok = int.TryParse(value == "" ? "0" : value, NumberStyles.None, CultureInfo.InvariantCulture,
                out int amount) && amount >= min && amount <= max;
            edit.AddThemeColorOverride("font_color", ok ? Ink : Rose);
            if (!ok && error.Length == 0) error = $"{caption}请填 {min}～{max} 的整数";
            n[key] = amount;
        }
        if (error.Length > 0) return error;
        if (!Detailed)
            points = new(n["progress"], n["treasure"], n["explore"], n["bosses"], n["quests"]);
        else
        {
            int floors = n["full"] + n["one"] + n["two"] + n["other"];
            int possible = Math.Min(20, n["depth"] - n["depth"] / 5);
            if (floors > possible) return $"普通层合计超过 {possible} 层";
            points = new(RunScore.ProgressPoints(n["level"], n["depth"]), RunScore.TreasurePoints(n["gold"], n["held"]),
                RunScore.ExplorePoints(n["full"], n["one"], n["two"], n["other"]),
                n["goo"] + n["tengu"] + n["dm"] + n["king"] + n["yog"],
                n["ghost"] + n["wand"] + n["smith"] + n["imp"]);
        }
        return "";
    }

    private void Refresh()
    {
        string error = Calculate(out var points);
        if (Detailed) _apply.Disabled = error.Length != 0;
        if (error.Length > 0)
        {
            _result.Text = "待核对";
            _equation.Text = _minimum.Text = "";
            _gap.Text = _footer.Text = error;
            return;
        }
        int ending = Page.Int("ending"), challenges = Page.Int("challenges");
        int total = points.Total(ending, challenges), target = Targets[Target];
        int minimum = points.MinimumChallenges(ending, target);
        _result.Text = Format(total);
        _equation.Text = $"基础 {Format(points.Base)} × 结局 {Factor(RunScore.EndingFactor(ending))} × 挑战 {Factor(RunScore.ChallengeFactor(challenges))}";
        _gap.Text = total >= target ? $"已达到「{Badge(Target)}」分数线" : $"距「{Badge(Target)}」还差 {Format(target - total)} 分";
        _minimum.Text = minimum switch
        {
            -1 => "保持当前基础分和结局，九挑战仍有差距。",
            0 => "保持当前基础分和结局，零挑战即可达标。",
            _ => $"保持当前基础分和结局，至少需要 {minimum} 项挑战。"
        };
        _footer.Text = Detailed
            ? $"进度 {points.Progress}  ·  财富 {points.Treasure}  ·  探索 {points.Exploration}\n首领 {points.Bosses}  ·  任务 {points.Quests}  ·  总分 {Format(total)}"
            : $"基础分 {Format(points.Base)}  ·  总分 {Format(total)}";
    }
}
