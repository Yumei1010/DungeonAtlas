using Godot;
using System.Collections.Generic;

namespace DungeonAtlas.UI;

internal sealed class NavigationBar(Atlas app) : AtlasView(app)
{
    private static readonly (string Id, string Title, string Sprite)[] Tabs =
        [("home","首页","Torch"), ("items","物品","LostBackpack"), ("mobs","怪物","Skeleton"),
         ("guide","机制","Guidebook"), ("mine","收藏","@chest")];

    private static readonly Dictionary<string, string> Titles = new()
    {
        ["home"]="地牢图鉴", ["items"]="物品图鉴", ["mobs"]="怪物图鉴", ["guide"]="机制手册",
        ["mine"]="我的书架", ["compare"]="装备对比", ["sim"]="护甲试算", ["floors"]="楼层轮换",
        ["recipes"]="炼金配方", ["about"]="关于图鉴", ["search"]="全局搜索", ["i"]="物品详情",
        ["m"]="怪物详情", ["t"]="机制详解", ["c"]="章节目录", ["license"]="开源许可",
        ["planner"]="得分试算", ["journal"]="日志查漏",
        ["bosses"]="首领战数值", ["loot"]="特殊掉落", ["transfer"]="书架迁移"
    };

    public void Render(HBoxContainer top, HBoxContainer nav, string mode)
    {
        if (mode == "home") Sprite(top, "Amulet", 32);
        else SmallButton(top, "‹ 返回", App.Back, false, 62);
        string kind = mode == "index" ? Page.Str("kind") : mode;
        string caption = Titles.TryGetValue(mode, out var heading) ? heading : FieldGuide.Title(kind);
        var title = Lab(top, caption, mode == "home" ? 21 : 17, mode == "home" ? Gold : Ink);
        title.VerticalAlignment = VerticalAlignment.Center;
        if (Entries.ContainsKey(Id))
        {
            var liked = Record.Arr("stars").Contains(Id);
            SmallButton(top, liked ? "★ 已藏" : "☆ 收藏", App.ToggleStar, liked, 74).Disabled = ReaderLocked();
        }
        else if (mode == "home") SmallButton(top, "关于", () => Go("about"));
        if (mode is not ("home" or "search" or "recipes")) SmallButton(top, "搜索", () => Go("search"));

        var current = mode switch { "i" => "items", "m" or "encounter" or "bosses" or "loot" => "mobs", "transfer" => "mine", "t" or "c" or "index" or "room" or "buff" or "badge"
                or "quest" or "plant" or "score" or "hazard" or "effect" or "lore" or "planner" or "journal" => "guide",
            "hero" or "heroes" or "sub" or "ability" or "talent" => "home", _ => mode };
        foreach (var (key, label, icon) in Tabs)
        {
            bool selected = key == current;
            var tab = Btn(nav, label, () => App.SwitchTab(key), selected);
            tab.CustomMinimumSize = new Vector2(0, 58);
            tab.AddThemeFontSizeOverride("font_size", 13);
            Art.Icon(tab, icon, 24, true);
            StyleBox face = selected
                ? (StyleBox)Art.Frame(new Color("#392e27"), Brass, true).Duplicate() : new StyleBoxEmpty();
            face.ContentMarginTop = 5;
            face.ContentMarginBottom = 3;
            tab.AddThemeStyleboxOverride("normal", face);
            tab.AddThemeColorOverride("font_color", selected ? Gold : Muted);
            tab.AddThemeColorOverride("icon_normal_color", selected ? Colors.White : new Color("#c1c5d7"));
        }
    }
}
