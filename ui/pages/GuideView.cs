using System;
using Godot;

namespace DungeonAtlas.UI;

internal sealed class GuideView(Atlas app) : AtlasView(app)
{
    private static readonly (string Id, string Label)[] Licenses =
    [
        ("field", "英雄、怪物与环境图集出处"),
        ("badges", "徽章图集与出处"),
        ("items", "物品图集与出处"),
        ("monsters", "怪物图集与出处"),
        ("shattered", "图鉴与上游项目  ·  GPL v3"),
        ("OFL", "Noto Sans CJK SC  ·  OFL"),
        ("dejavu", "DejaVu Sans  ·  字形补充"),
        ("godot", "Godot Engine  ·  MIT"),
        ("gframework", "GFramework  ·  Apache 2.0"),
        ("dotnet", ".NET  ·  MIT"),
        ("dotnet-notices", ".NET 第三方声明")
    ];

    public void GuidePage()
    {
        App.Field.BadgeShortcut(Body);
        App.Field.Directories(Body);
        var chapters = Book.Arr("chapters");
        Lab(Body, $"{chapters.Count} 章  /  {Topics.Count} 节     ·     支持搜索正文", 14, Muted);
        for (int i = 0; i < chapters.Count; i++)
        {
            var number = i + 1;
            var name = chapters[i].AsGodotDictionary().Str("name");
            var button = Btn(Body, $"  {number:00}    {name}", () => Go($"c/{number}"));
            Art.Icon(button, AtlasArt.Chapter(number), 26);
            button.Alignment = HorizontalAlignment.Left;
            button.CustomMinimumSize = new Vector2(button.CustomMinimumSize.X, 54);
        }
    }

    public void ChapterPage(int n)
    {
        Lab(Body, $"第 {n:00} 章", 14, Gold);
        var chapter = Book.Arr("chapters")[n - 1].AsGodotDictionary();
        Lab(Body, chapter.Str("name"), 22);
        var intro = chapter.Str("intro");
        if (intro.Length > 0) Rich(Body, intro);
        foreach (var row in Book.Arr("topics"))
        {
            var topic = row.AsGodotDictionary();
            if (topic.Int("chapter") == n) Entry(Body, "t/" + topic.Str("id"));
        }
    }

    public void TopicPage(Map topic)
    {
        var key = topic.Str("id");
        App.Details.Identity("t/" + key);
        if (key.StartsWith("topic13-", StringComparison.Ordinal) && int.TryParse(key[8..], out int number) && number is >= 1 and <= 5)
            Btn(Body, "首领战数值", () => Go("bosses", new Map { ["boss"] = number - 1 }), true);
        Rich(Body, topic.Str("html"));
        var buttons = Row(Body);
        var chapter = topic.Int("chapter");
        Btn(buttons, "本章目录", () => Go($"c/{chapter}"));

        // Follow book order across chapter boundaries, including topics with double-digit suffixes.
        var topics = Book.Arr("topics");
        for (int i = 0; i + 1 < topics.Count; i++)
        {
            if (topics[i].AsGodotDictionary().Str("id") != key) continue;
            var next = "t/" + topics[i + 1].AsGodotDictionary().Str("id");
            Btn(buttons, "下一节  ›", () => Go(next), true);
            break;
        }
        App.Details.Related(topic.Arr("refs"));
    }

    public void AboutPage()
    {
        var card = Box(Body);
        var version = ProjectSettings.GetSetting("application/config/version").AsString();
        var channel = OS.HasFeature("atlas_preview") ? " · 战斗预览 8" : "";
        Lab(card, $"地牢图鉴  {version}{channel}", 21, Gold);
        Lab(card, "《破碎的像素地牢》非官方离线中文手册。资料基准为 v4.0.4，提交 2c0f83b57a24。");
        Lab(card, "原作 Evan Debenham 与贡献者，基于 Oleg Dolya（Watabou）的 Pixel Dungeon。原版静态图集用于条目辨识。", 14, Muted);
        Lab(Body, "物品图鉴收录 344 个条目。234 个使用原版常态图，60 个随机外观条目使用识别符号，其他条目用文字说明。另有 24 种常规怪物和 5 位首领的静态插图。");
        Lab(Body, $"扩展图鉴另有 {App.Data.Extra.Count} 个条目，涵盖英雄、职业、天赋、挑战、特殊生物、陷阱、地形、动态炼金、状态效果、房间、区域事件、徽章、植物、任务、计分、环境效果、状态机制与故事页。部分变体与原型共用插图，地形展示单一环境下的静态示意。", 14, Muted);
        Lab(Body, "数据、攻略和计算均在本机读取。文内源码链接将交给外部浏览器打开。收藏、笔记和进度保存在本机。卸载前，请到「收藏 → 书架迁移」导出备份。", 14, Muted);
        Btn(Body, "访问原作 v4.0.4  ·  需联网", () => OpenSrc(RootUrl + "releases/tag/v4.0.4"));
        Heading("开源许可与署名");
        foreach (var (id, label) in Licenses)
            Btn(Body, label, () => Go("license/" + id));
    }

    public void LicensePage(string key)
    {
        if (!Array.Exists(Licenses, license => license.Id == key)) return;
        var content = key == "godot" ? Engine.GetLicenseText()
            : Godot.FileAccess.GetFileAsString($"res://licenses/{key}.txt");
        foreach (var block in content.Split("\n\n", StringSplitOptions.RemoveEmptyEntries))
            Lab(Body, block, 13, Muted);
    }
}
