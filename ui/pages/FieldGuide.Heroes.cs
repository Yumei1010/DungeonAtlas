using System;
using System.Linq;
using Godot;

namespace DungeonAtlas.UI;

internal sealed partial class FieldGuide
{
    private string[] HeroIds => Bridge.FindSection("hero", "", "", 0);

    public void HeroStrip()
    {
        var strip = Col(Body, 6);
        var bar = Row(strip, 6);
        var heading = Btn(bar, "英雄职业  ›", () => Go("heroes"));
        heading.AddThemeColorOverride("font_color", Gold);
        Shortcut(bar, "talent", "天赋", "Talent_0");
        Shortcut(bar, "challenge", "挑战", "ChallengeBadge");
        var lineup = Row(strip, 4);
        foreach (string id in HeroIds)
        {
            var hero = Btn(lineup, Extra.Obj(id).Str("name"), () => Go(id));
            hero.AddThemeFontSizeOverride("font_size", 12);
            hero.CustomMinimumSize = new Vector2(0, 70);
            Art.Icon(hero, Art.EntryKey(id), 26, true);
            hero.AddThemeStyleboxOverride("normal", Shape(Tile, Edge, 5, 3, 6));
        }
    }

    private static TextureRect Splash(string id) => new()
    {
        Texture = GD.Load<Texture2D>("res://images/heroes/" + id[5..].ToLowerInvariant() + ".jpg"),
        ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
        StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered,
        TextureFilter = CanvasItem.TextureFilterEnum.Linear
    };

    public void Heroes()
    {
        var grid = Grid(Body, 2);
        foreach (string id in HeroIds)
        {
            var button = Btn(grid, "", () => Go(id));
            button.CustomMinimumSize = new Vector2(0, 154);
            var contents = Col(button, 2);
            contents.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
            contents.OffsetLeft = contents.OffsetTop = 3;
            contents.OffsetRight = contents.OffsetBottom = -3;
            var painting = Splash(id);
            painting.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
            contents.AddChild(painting);
            var caption = Lab(contents, Extra.Obj(id).Str("name"), 16, Gold);
            caption.HorizontalAlignment = HorizontalAlignment.Center;
            Passive(contents);
        }
        var row = Row(Body);
        Shortcut(row, "sub", "进阶专精", "TengusMask");
        Shortcut(row, "ability", "护甲技能", "KingsCrown");
        Shortcut(row, "talent", "天赋", "Talent_0");
        Shortcut(Body, "challenge", "挑战模式", "ChallengeBadge");
    }

    private void Hero(Map row, string[] links)
    {
        var hero = new PanelContainer { CustomMinimumSize = new Vector2(0, 192), ClipContents = true };
        hero.AddThemeStyleboxOverride("panel", Shape(Bg, Brass, 4, 2, 2));
        Body.AddChild(hero);
        hero.AddChild(Splash(Id));
        hero.AddChild(new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            Texture = new GradientTexture2D
            {
                FillFrom = new Vector2(0, 0.45f), FillTo = Vector2.Down,
                Gradient = new Gradient { Colors = [new Color(Bg, 0f), new Color(Bg, 0.94f)] }
            }
        });
        var caption = new MarginContainer { SizeFlagsVertical = Control.SizeFlags.ShrinkEnd };
        caption.AddThemeConstantOverride("margin_left", 12);
        caption.AddThemeConstantOverride("margin_bottom", 10);
        hero.AddChild(caption);
        var line = Row(caption);
        Sprite(line, row.Str("art"), 42);
        var title = Flex(Col(line, 0));
        Lab(title, row.Str("name"), 21, Gold);
        Lab(title, Id[5..], 12, Ink);
        Passive(hero);

        int part = Page.Int("part");
        var tabs = Row(Body, 5);
        string[] labels = ["开局", "专精", "天赋", "护甲技"];
        for (int i = 0; i < labels.Length; i++)
        {
            int slot = i;
            Btn(tabs, labels[i], () => Change("part", slot), slot == part);
        }
        string[] Of(string prefix) => links.Where(k => k.StartsWith(prefix + "/", StringComparison.Ordinal)).ToArray();
        switch (part)
        {
            case 1:
                Heading("专精方向");
                foreach (string key in Of("sub")) Entry(Body, key);
                Entry(Body, "i/TengusMask");
                break;
            case 2:
                var talents = Of("talent");
                for (int n = 1; n <= 3; n++)
                    TalentGrid(talents.Where(k => Extra.Obj(k).Int("tier") == n).ToArray(),
                        n switch { 1 => "一阶 · 2–6 级", 2 => "二阶 · 7–12 级", _ => "三阶 · 职业共通" });
                Heading("三阶专精与四阶护甲技能");
                foreach (string branch in Of("sub").Concat(Of("ability")))
                    TalentGrid(Links(Extra.Obj(branch)).Where(k => k.StartsWith("talent/", StringComparison.Ordinal)).ToArray(),
                        Extra.Obj(branch).Str("name"), branch);
                break;
            case 3:
                Heading("职业护甲技能与特殊分支");
                foreach (string key in Of("ability")) Entry(Body, key);
                Entry(Body, "i/KingsCrown");
                break;
            default:
                Lab(Body, row.Str("desc"), 16);
                Sections(row);
                ReferenceList("开局与进阶关联物品", Of("i"), "moreOut");
                if (App.Data.Backlinks.TryGetValue(Id, out var related))
                {
                    ReferenceList("相关徽章", related.Where(id => id.StartsWith("badge/", StringComparison.Ordinal)).ToArray(), "moreBadges");
                    ReferenceList("另见专题", related.Where(IsGuide).ToArray(), "moreGuide");
                }
                break;
        }
    }

    private void EquipmentLinks(Control card, GArray keys)
    {
        var row = Row(card, 6);
        foreach (var value in keys)
        {
            string key = value.AsString();
            var button = Btn(row, Entries.Obj("i/" + key).Str("name"), () => Go("i/" + key));
            button.AddThemeFontSizeOverride("font_size", 12);
            button.CustomMinimumSize = new Vector2(0, 66);
            Art.Icon(button, key, 24, true);
        }
    }

    // The original shares one talent ID across all armor abilities. Keep one
    // note and favorite, while retaining the icon and title for the selected branch.
    private (string Key, string Name) TalentIdentity(string id, string source)
    {
        string name = Extra.Obj(id).Str("name");
        if (id == "talent/HEROIC_ENERGY" && Extra.ContainsKey(source))
        {
            if (source == "ability/RATMOGRIFY") return ("Talent_218", "阴勇能量");
            int n = Array.FindIndex(HeroIds, owner => Extra.Obj(owner).Str("name") == Extra.Obj(source).Str("group"));
            if (n >= 0) return ($"Talent_{26 + 32 * n}", name);
        }
        return (Art.EntryKey(id), name);
    }

    private void TalentGrid(string[] ids, string title, string? branch = null)
    {
        if (ids.Length == 0) return;
        if (branch is null) Heading(title);
        else
        {
            var jump = Btn(Body, title + "  ›", () => Go(branch));
            Art.Icon(jump, Art.EntryKey(branch));
        }
        var grid = Grid(Body, 2);
        foreach (string id in ids)
        {
            var talent = Extra.Obj(id);
            var source = branch ?? Id;
            var (key, displayName) = TalentIdentity(id, source);
            var button = Btn(grid, "", () => Go(id, new Map { ["origin"] = source }));
            button.CustomMinimumSize = new Vector2(0, 65);
            var line = Inset(button, 8, 5);
            Sprite(line, key, 28);
            var words = Flex(Col(line, 1));
            words.Alignment = BoxContainer.AlignmentMode.Center;
            var name = Lab(words, displayName, 14);
            name.MaxLinesVisible = 2;
            name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
            Lab(words, "上限 +" + talent.Int("maxPoints"), 12, Mint);
            Passive(line);
        }
    }
}
