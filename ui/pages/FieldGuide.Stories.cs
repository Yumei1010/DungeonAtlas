using Godot;
using System.Linq;

namespace DungeonAtlas.UI;

internal sealed partial class FieldGuide
{
    internal static string[] StoryKeys(Map row) => row.Arr("pages")
        .Select(page => row.Str("id") + "." + page.AsGodotArray()[0].AsString()).ToArray();

    private void StoryPages(Map row)
    {
        var card = Box(Body);
        var keys = StoryKeys(row);
        Progress(card, keys, "本卷已读", App.HasDiscovery);
        var pages = row.Arr("pages");
        for (int i = 0; i < keys.Length; i++)
        {
            var key = keys[i];
            bool read = App.HasDiscovery(key);
            string name = pages[i].AsGodotArray()[1].AsString();
            var button = Btn(card, (read ? "✓ " : "") + $"{i + 1}  ·  {name}",
                () => App.ToggleDiscovery(key, card), read);
            button.Alignment = HorizontalAlignment.Left;
            button.Disabled = ReaderLocked();
        }
        Btn(Body, "全部故事页", () => Open("lore"));
    }
}
