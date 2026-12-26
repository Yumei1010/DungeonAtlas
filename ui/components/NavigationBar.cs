using Godot;
using System.Collections.Generic;

namespace DungeonAtlas.UI;

internal sealed class NavigationBar(Atlas app) : AtlasView(app)
{
    private static readonly (string Id, string Title)[] Tabs =
        [("home","首页"), ("items","物品"), ("mobs","怪物"), ("guide","机制"), ("mine","收藏")];

    private static readonly Dictionary<string, string> Titles = new()
    {
        ["home"]="地牢图鉴", ["items"]="物品图鉴", ["mobs"]="怪物图鉴", ["guide"]="机制手册",
        ["mine"]="我的书架", ["compare"]="装备对比", ["sim"]="护甲试算", ["floors"]="楼层轮换",
        ["recipes"]="炼金配方", ["about"]="关于图鉴", ["search"]="全局搜索", ["i"]="物品详情",
        ["m"]="怪物详情", ["t"]="机制详解", ["c"]="章节目录", ["license"]="开源许可"
    };

    public void Render(HBoxContainer top, HBoxContainer nav, string mode)
    {
        if (mode == "home") Sprite(top, "Amulet", 32);
        else SmallButton(top, "‹ 返回", App.Back, false, 62);
        var title = Lab(top, Titles[mode], mode == "home" ? 20 : 17);
        title.VerticalAlignment = VerticalAlignment.Center;
        if (Entries.ContainsKey(Id))
        {
            var liked = Record.Arr("stars").Contains(Id);
            SmallButton(top, liked ? "★ 已藏" : "☆ 收藏", App.ToggleStar, liked, 74).Disabled = ReaderLocked();
        }
        else if (mode == "home") SmallButton(top, "关于", () => Go("about"));
        if (mode is not ("home" or "search" or "recipes")) SmallButton(top, "搜索", () => Go("search"));

        var current = mode switch { "i" => "items", "m" => "mobs", "t" or "c" => "guide", _ => mode };
        foreach (var (key, label) in Tabs)
            Btn(nav, label, () => App.SwitchTab(key), key == current);
    }
}
