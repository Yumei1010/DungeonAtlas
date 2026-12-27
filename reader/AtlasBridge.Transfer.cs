using DungeonAtlas.Catalog;
using DungeonAtlas.Reader;
using Godot;
using System;
using System.Linq;
using System.Text.Json;
using FileAccess = Godot.FileAccess;

namespace DungeonAtlas;

public partial class AtlasBridge
{
    public const int TransferMaxBytes = ReaderTransfer.MaxBytes;
    private ReaderTransfer? _transfer;
    private ReaderTransfer Transfer => _transfer ??= new ReaderTransfer(
        Host.Resolve<AtlasCatalog>().Entries.Select(entry => entry.Id),
        FileAccess.GetFileAsString("res://data/badges.json"),
        FileAccess.GetFileAsString("res://data/journal.json"),
        FileAccess.GetFileAsString("res://data/lore.json"));

    private static Map TransferFailure(Exception ex) => new()
    {
        ["error"] = ex is FormatException ? ex.Message : "备份内容损坏或格式异常。请使用完整的 JSON 文件。",
        ["changed"] = false, ["summary"] = "", ["content"] = "", ["conflicts"] = 0
    };

    public Map ExportReader(Map record)
    {
        try
        {
            string local = Json.Stringify(record, "", false);
            string summary = Transfer.Describe(local);
            return new Map { ["error"] = "", ["summary"] = summary, ["content"] = ReaderTransfer.Wrap(local) };
        }
        catch (Exception ex) when (ex is FormatException or JsonException or InvalidOperationException or ArgumentException)
        {
            return TransferFailure(ex);
        }
    }

    public Map PreviewReader(Map record, string content)
    {
        try
        {
            var result = Transfer.Merge(Json.Stringify(record, "", false), content);
            var merged = new Map();
            foreach (var (key, ids) in result.Merged.Lists)
            {
                var list = new GArray();
                foreach (string id in ids) list.Add(id);
                merged[key] = list;
            }
            var notes = new Map();
            foreach (var (id, text) in result.Merged.Notes) notes[id] = text;
            merged["notes"] = notes;
            // A successful merge must fit in a new backup as well.
            ReaderTransfer.Wrap(Json.Stringify(merged, "", false));
            return new Map
            {
                ["error"] = "", ["merged"] = merged, ["summary"] = result.Summary,
                ["changed"] = result.Changed, ["conflicts"] = result.Conflicts
            };
        }
        catch (Exception ex) when (ex is FormatException or JsonException or InvalidOperationException or ArgumentException)
        {
            return TransferFailure(ex);
        }
    }
}
