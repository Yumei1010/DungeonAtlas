using Godot;
using System;
using System.Collections.Generic;

namespace DungeonAtlas.UI;

// Decorations never enter the item index. Only use randomized appearances on
// category buttons. Individual potions, scrolls and rings keep their glyph.
internal sealed class AtlasArt(AtlasData data)
{
    private readonly Map _topics = AtlasData.Dictionary("topic-icons");
    private readonly Dictionary<string, AtlasTexture> _decor = new();
    private readonly Dictionary<(Color, Color, bool), StyleBoxTexture> _frames = new();
    private static readonly Dictionary<string, Rect2> Props = new()
    {
        ["@chest"] = new(80, 32, 16, 14),
        ["@potion"] = new(0, 352, 12, 14),
        ["@scroll"] = new(32, 304, 15, 14),
        ["@ring"] = new(32, 224, 8, 10),
    };

    private static readonly string[] Chapters =
    [
        "Guidebook", "AssassinsBlade", "LostBackpack", "PlateArmor", "Torch",
        "AlchemistsToolkit", "AlchemyPage", "WandOfFrost", "StoneOfEnchantment",
        "Gold", "TrapMechanism", "Skeleton", "KingsCrown", "Stylus"
    ];

    public static string Chapter(int number) =>
        number > 0 && number <= Chapters.Length ? Chapters[number - 1] : "GuidePage";

    public string EntryKey(string id)
    {
        if (id.StartsWith("t/", StringComparison.Ordinal)) return _topics.Str(id[2..], "GuidePage");
        if (data.Art.ContainsKey(id)) return id;
        var key = data.Entries.Obj(id).Str("art");
        if (data.Art.ContainsKey(key)) return key;
        // Shared emblems for effects and abstract classes without a sprite.
        return key switch
        {
            "Bag" => "VelvetPouch",
            "BlandfruitBush.Seed" => "PetrifiedSeed",
            _ => data.Items.Obj(key).Str("group") switch
            {
                "武器诅咒" or "护甲诅咒" => "CurseInfusion",
                "护甲刻印" => "Stylus",
                _ => "StoneOfEnchantment"
            }
        };
    }

    public Texture2D Texture(string key)
    {
        if (!Props.TryGetValue(key, out var region)) return data.Texture(key);
        if (!_decor.TryGetValue(key, out var texture))
            _decor[key] = texture = new AtlasTexture
            {
                Atlas = GD.Load<Texture2D>("res://images/items/items.png"),
                Region = region, FilterClip = true
            };
        return texture;
    }

    // Drop only the wrappers and generated textures owned by this scene.
    // Loaded source sheets can still be in use by another Atlas instance.
    public void Release()
    {
        foreach (var frame in _frames.Values)
        {
            frame.Texture?.Dispose();
            frame.Dispose();
        }
        _frames.Clear();
        foreach (var image in _decor.Values) image.Dispose();
        _decor.Clear();
        foreach (var image in data.Textures.Values) image.As<AtlasTexture>()?.Dispose();
        data.Textures.Clear();
    }

    public void Icon(Button button, string key, int width = 24, bool above = false)
    {
        button.TextureFilter = CanvasItem.TextureFilterEnum.Nearest;
        button.Icon = Texture(key);
        button.ExpandIcon = true;
        button.IconAlignment = above ? HorizontalAlignment.Center : HorizontalAlignment.Left;
        button.VerticalIconAlignment = above ? VerticalAlignment.Top : VerticalAlignment.Center;
        button.AddThemeConstantOverride("icon_max_width", width);
        button.AddThemeConstantOverride("h_separation", above ? 2 : 8);
    }

    public void Portrait(Control parent, string key, int side, Color accent, string? entryId = null)
    {
        var well = new PanelContainer
        {
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            SizeFlagsVertical = Control.SizeFlags.ShrinkCenter
        };
        var rim = Edge.Lerp(accent, 0.35f);
        well.AddThemeStyleboxOverride("panel", Frame(Bg.Lerp(accent, 0.06f), rim, side >= 48));
        parent.AddChild(well);
        var center = new CenterContainer { CustomMinimumSize = new Vector2(side + 12, side + 12) };
        well.AddChild(center);
        data.Sprite(center, key, data.Icons.ContainsKey(key) ? side * 3 / 4 : side, entryId);
    }

    // A tiny nine-patch keeps the stair-step corners and bevels at fixed
    // pixel widths, including on wide screens. Reuse within this Atlas scene.
    public StyleBoxTexture Frame(Color fill, Color rim, bool gilded = false)
    {
        if (_frames.TryGetValue((fill, rim, gilded), out var cached)) return cached;
        using var pixels = Image.CreateEmpty(17, 17, false, Image.Format.Rgba8);
        for (int y = 0; y <= 16; ++y)
        for (int x = 0; x <= 16; ++x)
        {
            int u = Math.Min(x, 16 - x), v = Math.Min(y, 16 - y);
            if (u + v < 4 && (u < 2 || v < 2)) continue;
            Color ink = fill;
            if (u == 0 || v == 0 || (u < 2 || v < 2) && u + v < 6 || u == 2 && v == 2)
                ink = y < 8 ? rim : rim.Darkened(0.16f);
            else if (y == 1) ink = fill.Lerp(rim, 0.43f);
            else if (y >= 14) ink = fill.Darkened(0.3f);
            else if (u == 1) ink = fill.Lerp(rim, 0.18f);
            if (gilded && u + v == 4 && u is >= 1 and <= 3) ink = Gold;
            pixels.SetPixel(x, y, ink);
        }
        return _frames[(fill, rim, gilded)] = new StyleBoxTexture
        {
            Texture = ImageTexture.CreateFromImage(pixels),
            TextureMarginLeft = 7, TextureMarginTop = 7, TextureMarginRight = 7, TextureMarginBottom = 7,
            ContentMarginLeft = 0, ContentMarginTop = 0, ContentMarginRight = 0, ContentMarginBottom = 0
        };
    }
}
