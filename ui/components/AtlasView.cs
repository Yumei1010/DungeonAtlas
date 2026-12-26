using Godot;

namespace DungeonAtlas.UI;

// Views retain the host only. Current page, store and control references are read
// on demand because navigation can replace them between two signal emissions.
internal abstract class AtlasView(Atlas app)
{
    protected Atlas App { get; } = app;
    protected AtlasBridge Bridge => App.Bridge;
    protected VBoxContainer Body => App.Body;
    protected ScrollContainer Scroller => App.Scroller;
    protected Font UiFont => App.UiFont;
    protected Map Page => App.Page;
    protected string Id => Page.Str("id");
    protected Map Items => App.Data.Items;
    protected Map Entries => App.Data.Entries;
    protected Map Mobs => App.Data.Mobs;
    protected Map Nums => App.Data.Nums;
    protected Map Book => App.Data.Book;
    protected Map Topics => App.Data.Topics;
    protected Map Tips => App.Data.Tips;
    protected Map Icons => App.Data.Icons;
    protected Map Aliases => App.Data.Aliases;
    protected GArray Shelves => App.Data.Shelves;
    protected GArray Regions => App.Data.Regions;
    protected Map Record => App.Record;

    protected void Go(string id, Map? args = null) => App.Go(id, args);
    protected void Change(string key, Variant value) => App.Change(key, value);
    protected void Expand(string key, Variant value) => App.Change(key, value, true);
    protected void Repaint() => App.Repaint();
    protected bool ReaderLocked() => App.ReaderLocked();
    protected void Sprite(Control parent, string key, int side = 42) => App.Data.Sprite(parent, key, side);
    protected void Entry(Control parent, string id, string detail = "") => App.Cards.Add(parent, id, detail);

    protected void Heading(string text, Control? parent = null)
    {
        var margin = new MarginContainer();
        (parent ?? Body).AddChild(margin);
        margin.AddThemeConstantOverride("margin_top", 7);
        Lab(margin, text, 17, Gold);
    }

    protected void Rich(Control parent, string bb)
    {
        var content = new RichTextLabel
        {
            BbcodeEnabled = true, FitContent = true, ScrollActive = false,
            SelectionEnabled = false, MouseFilter = Control.MouseFilterEnum.Pass
        };
        foreach (var style in new[] { "normal", "bold", "italics", "bold_italics", "mono" })
        {
            content.AddThemeFontOverride(style + "_font", UiFont);
            content.AddThemeFontSizeOverride(style + "_font_size", 16);
        }
        content.AddThemeColorOverride("default_color", Ink);
        content.AddThemeConstantOverride("line_separation", 5);
        content.Text = bb;
        content.MetaClicked += value => OpenSrc(value.AsString());
        parent.AddChild(content);
    }
}
