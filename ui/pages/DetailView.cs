using System;
using System.Collections.Generic;
using Godot;

namespace DungeonAtlas.UI;

internal sealed class DetailView(Atlas app) : AtlasView(app)
{
    public VBoxContainer Identity(string id, string? artKey = null, string? name = null)
    {
        var entry = Entries.Obj(id);
        var panel = Box(Body);
        var header = Row(panel, 15);
        var accent = id.Split('/', 2)[0] switch
        {
            "m" or "encounter" or "trap" => Rose,
            "t" or "talent" or "ability" => Lilac,
            "buff" => App.Data.Extra.Obj(id).Str("group") switch { "减益" => Rose, "增益" => Mint, _ => Gold },
            "formula" or "terrain" => Mint,
            _ => Gold
        };
        Art.Portrait(header, artKey ?? Art.EntryKey(id), 52, accent, id);
        var right = Flex(Col(header, 2));
        Lab(right, entry.Str("sub"), 13, Mint);
        Lab(right, name ?? entry.Str("name"), 21, accent);
        if (!id.StartsWith("t/", StringComparison.Ordinal))
            Lab(right, id[(id.IndexOf('/') + 1)..], 13, Muted);
        return panel;
    }

    public void Related(GArray arr)
    {
        // References occur in reading order and the same item may appear more than once.
        var seen = new HashSet<string>(StringComparer.Ordinal);
        var keys = new List<string>();
        foreach (var value in arr)
        {
            var key = value.AsString();
            if (Items.ContainsKey(key) && "i/" + key != Id && seen.Add(key)) keys.Add(key);
        }
        if (keys.Count == 0) return;

        Heading($"关联物品  ·  {keys.Count}");
        var limit = Math.Min(Page.Int("refs", 5), keys.Count);
        for (int i = 0; i < limit; i++) Entry(Body, "i/" + keys[i]);
        if (keys.Count > limit)
            Btn(Body, "展开全部关联", () => Expand("refs", keys.Count));
    }

    public void Sources(GArray links)
    {
        if (!Page.Flag("sources"))
        {
            Btn(Body, "查看源码位置  ·  外部链接", () => Expand("sources", true));
            return;
        }

        Heading("源码定位");
        Lab(Body, "点选后使用外部浏览器访问 GitHub，需联网。", 13, Muted);
        foreach (var value in links)
        {
            var pair = value.AsGodotArray();
            var url = pair[1].AsString();
            if (url.StartsWith(RootUrl, StringComparison.Ordinal))
                Btn(Body, pair[0].AsString() + "    ↗", () => OpenSrc(url));
        }
    }

    public void ItemPage(Map v)
    {
        var key = v.Str("key");
        var first = Identity("i/" + key);
        Lab(first, v.Str("desc"));
        if (Icons.ContainsKey(key)) Lab(first, "外观随对局变化，图中为原版识别符号。", 12, Muted);
        if (Bridge.HasGear(key)) App.Combat.GearPanel(key, v.Str("group") == "护甲");
        ItemSummary(v);

        var links = new GArray { new GArray { "类定义", v["src"] } };
        links.AddRange(v.Arr("methods"));
        links.Add(new GArray { "初始牌组", v["deck"] });
        links.Add(new GArray { "物品价值", v["vl"] });
        links.Add(new GArray { "分解能量", v["el"] });

        var refs = new GArray();
        var count = 0;
        foreach (var index in Bridge.RelatedRecipes(key))
        {
            if (count == 0) Heading("关联配方");
            var recipe = Nums.Arr("recipes")[index].AsGodotDictionary();
            var ingredients = Bridge.Ingredients(index);
            App.Browse.Recipe(Body, recipe, ingredients);
            links.Add(new GArray { $"配方 {++count}", recipe["src"] });
            foreach (var ingredient in ingredients) refs.Add(ingredient);
        }

        var more = Book.Obj("more");
        if (more.ContainsKey(key))
        {
            foreach (var value in more.Arr(key))
            {
                var article = value.AsGodotDictionary();
                var card = Box(Body);
                Lab(card, article.Str("label"), 15, Gold);
                Rich(card, article.Str("html"));
                var topic = "t/" + article.Str("topic");
                Btn(card, "阅读相关章节  ›", () => Go(topic));
                refs.AddRange(article.Arr("refs"));
            }
        }
        Related(refs);
        Sources(links);
    }

    private void ItemSummary(Map v)
    {
        var card = Box(Body);
        var price = v.Str("v");
        var energy = v.Str("e");
        Stats(card, ("单件价值", price), ("分解能量", energy));
        if (price == "条件" || energy == "条件")
            Lab(card, "数值会随物品状态变化。", 13, Muted);
        if (v.Str("w").Length > 0)
        {
            Lab(card, v.Str("cat") + "初始牌数    " + v.Str("w"), 14, Mint);
            Btn(card, "查看牌组与权重", () => Go("t/topic5-3"));
        }
        if (card.GetChildCount() == 1 && card.GetChild(0).GetChildCount() == 0)
            card.GetParent<PanelContainer>().Hide();
    }

    public void MobPage(Map v)
    {
        var key = v.Str("key");
        var tip = Tips.Obj(key);
        var card = Identity("m/" + key);
        var canAttack = v["min"].VariantType != Variant.Type.Nil;
        Stats(card, ("生命", Text(v["hp"])),
            ("普通伤害", canAttack ? Range(v["min"], v["max"]) : "召唤"),
            ("基础减伤", Range(v["drMin"], v["drMax"])),
            ("经验", Text(v["xp"])), ("命中", v["atk"].VariantType == Variant.Type.Nil ? null : Text(v["atk"])),
            ("闪避", Text(v["def"])));
        Heading("关键机制");
        Lab(Body, tip.Str("rule"), 16);
        var advice = Box(Body, new Color("#183131"));
        Lab(advice, "实战建议", 14, Mint);
        Lab(advice, tip.Str("tip"), 16);
        if (canAttack)
            Btn(Body, "试算这只怪物的普通攻击", () => App.Combat.FaceMob(key), true);

        Heading("掉落与经验");
        var loot = v.Str("loot");
        Lab(Body, loot, 16);
        if (loot.Contains('n'))
            Lab(Body, "n 为本局此类限定掉落的已生成次数。" +
                (key == "Swarm" ? "g 为蝇群分裂代数，原始群为 0。" : ""), 13, Muted);
        Lab(Body, $"英雄等级 ≤ {v.Int("cap")} 可获得普通经验，≤ {v.Int("dropCap")} 可进入普通掉落判定。", 14, Muted);
        FloorsFor(key);
        Entry(Body, "t/topic12-4");
        Sources(new GArray { new GArray { "基础数据", v["src"] }, new GArray { "掉落规则", v["dropSrc"] } });
    }

    private string Range(Variant lo, Variant hi) => App.Combat.TcNum(lo) + "～" + App.Combat.TcNum(hi);

    private void FloorsFor(string key)
    {
        Heading("常规出没楼层");
        var grid = Grid(Body, 3);
        var floors = Nums.Arr("floors");
        for (int i = 0; i < floors.Count; i++)
        {
            var floor = floors[i].AsGodotDictionary();
            foreach (var row in floor.Arr("list"))
            {
                if (row.AsGodotArray()[0].AsString() != key) continue;
                var index = i;
                Btn(grid, $"第 {floor.Int("floor")} 层", () => Go("floors", new Map { ["floor"] = index }));
            }
        }
    }
}
