using Godot;
using System;

namespace DungeonAtlas.UI;

internal sealed class EntryCards(Atlas app) : AtlasView(app)
{
    public void Add(Control parent, string id, string detail = "")
    {
        if (!Entries.ContainsKey(id)) return;
        var entry = Entries.Obj(id);
        var button = Btn(parent, "", () => Go(id));
        var row = Inset(button, 10, 7);
        var key = Art.EntryKey(id);
        var tint = id.Split('/', 2)[0] switch
        {
            "m" or "encounter" or "trap" => Rose,
            "t" or "talent" or "ability" => Lilac,
            "buff" => App.Data.Extra.Obj(id).Str("group") switch { "减益" => Rose, "增益" => Mint, _ => Gold },
            "formula" or "terrain" => Mint,
            _ => Gold
        };
        Art.Portrait(row, key, 32, tint, id);
        var lines = Flex(Col(row, 1));
        lines.Alignment = BoxContainer.AlignmentMode.Center;
        var title = entry.Str("name");
        var primary = Lab(lines, title, 16);
        primary.MaxLinesVisible = 2;
        primary.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        bool earned = App.IsEarned(id);
        string summary = detail.Length == 0 ? entry.Str("sub") : detail;
        var secondary = Lab(lines, earned ? "已获得 · " + summary : summary, 13, earned ? Mint : Muted);
        secondary.MaxLinesVisible = 1;
        secondary.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        if (Record.Arr("stars").Contains(id))
        {
            var star = new Label { Text = "★" };
            star.AddThemeColorOverride("font_color", Gold);
            row.AddChild(star);
        }
        button.CustomMinimumSize = new Vector2(0, title.Length > 13 ? 94 : 68);
        Passive(row);
    }
}
