using System;
using Godot;

namespace DungeonAtlas.UI;

internal sealed class ReaderView(Atlas app) : AtlasView(app)
{
    private static readonly string[] Sections = ["收藏", "最近", "笔记"];

    private string _editingId = "";
    private string _syncedText = "";

    // TextEdit can defer TextChanged until the next frame. A pause or navigation
    // flush must still read the displayed text and keep its original entry ID.
    public bool SyncDraft()
    {
        var editor = App.NoteEditor;
        if (!GodotObject.IsInstanceValid(editor) || ReaderLocked()) return false;
        string text = editor!.Text;
        if (text == _syncedText) return false;
        var notes = Record.Obj("notes");
        if (string.IsNullOrWhiteSpace(text)) notes.Remove(_editingId);
        else notes[_editingId] = text;
        _syncedText = text;
        return true;
    }

    public void NotesPage(string id)
    {
        Heading("我的笔记");
        var locked = ReaderLocked();
        var editor = new TextEdit
        {
            WrapMode = TextEdit.LineWrappingMode.Boundary,
            Editable = !locked,
            PlaceholderText = locked ? "书架处于只读状态" : "记录想法，自动保存在这台设备上",
            Text = Record.Obj("notes").Str(id),
            CustomMinimumSize = new Vector2(0, 125)
        };
        editor.AddThemeStyleboxOverride("normal", Shape(Tile));
        editor.AddThemeStyleboxOverride("focus", Shape(Tile, Mint));
        _editingId = id;
        _syncedText = editor.Text;
        App.NoteEditor = editor;
        editor.TextChanged += () =>
        {
            if (App.NoteEditor == editor && SyncDraft()) App.RequestNoteSave();
        };
        Body.AddChild(editor);
    }

    public void MinePage()
    {
        var mode = Page.Int("mode");
        var bar = Row(Body);
        for (int i = 0; i < Sections.Length; i++)
        {
            var index = i;
            Btn(bar, Sections[i], () => Change("mode", index), mode == i);
        }

        Btn(Body, "书架迁移", () => Go("transfer"), true);
        var notes = Record.Obj("notes");
        var ids = mode switch
        {
            1 => Record.Arr("recent"),
            2 => new GArray(notes.Keys),
            _ => Record.Arr("stars")
        };
        Lab(Body, $"本机记录  ·  {ids.Count} 项", 14, Muted);
        if (ids.Count == 0)
        {
            var empty = Box(Body);
            var center = new CenterContainer();
            empty.AddChild(center);
            Sprite(center, mode switch { 0 => "GoldenKey", 1 => "TimekeepersHourglass", _ => "GuidePage" }, 44);
            Lab(empty, "在物品、怪物或机制详情页点右上角的「收藏」，或在文末记下你的改版想法。");
        }
        foreach (var value in ids)
        {
            var id = value.AsString();
            Entry(Body, id, mode == 2 ? notes.Str(id).Replace("\n", " ") : "");
        }
    }
}
