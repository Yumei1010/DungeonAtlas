global using Map = Godot.Collections.Dictionary;
global using GArray = Godot.Collections.Array;
global using static DungeonAtlas.UI.Widgets;

using Godot;

namespace DungeonAtlas.UI;

// Keep Godot's Variant conversions at the edge of the presentation layer.
internal static class UiTypes
{
    public static Variant Val(this Map source, string key) => source.TryGetValue(key, out var v) ? v : default;
    public static string Str(this Map source, string key, string fallback = "") =>
        source.TryGetValue(key, out var v) && v.VariantType != Variant.Type.Nil ? Text(v) : fallback;
    public static int Int(this Map source, string key, int fallback = 0) =>
        source.TryGetValue(key, out var v) && v.VariantType != Variant.Type.Nil ? v.AsInt32() : fallback;
    public static bool Flag(this Map source, string key, bool fallback = false) =>
        source.TryGetValue(key, out var v) ? v.AsBool() : fallback;
    public static Map Obj(this Map source, string key) => source[key].AsGodotDictionary();
    public static GArray Arr(this Map source, string key) => source[key].AsGodotArray();
}
