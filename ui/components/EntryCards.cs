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
        var row = Inset(button);
        Sprite(row, entry.Str("art"), 36);
        var lines = Flex(Col(row, 1));
        lines.Alignment = BoxContainer.AlignmentMode.Center;
        var title = entry.Str("name");
        var primary = Lab(lines, title, 16);
        primary.MaxLinesVisible = 2;
        primary.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        var secondary = Lab(lines, detail.Length == 0 ? entry.Str("sub") : detail, 12, Muted);
        secondary.MaxLinesVisible = 1;
        secondary.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        if (Record.Arr("stars").Contains(id))
        {
            var star = new Label { Text = "★" };
            star.AddThemeColorOverride("font_color", Gold);
            row.AddChild(star);
        }
        button.CustomMinimumSize = new Vector2(0, id.StartsWith("t/", StringComparison.Ordinal) && title.Length > 14 ? 92 : 67);
        Passive(row);
    }
}
