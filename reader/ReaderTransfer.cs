using DungeonAtlas.Catalog;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.Json;

namespace DungeonAtlas.Reader;

// External backups are untrusted. Validate every key against this build *before*
// creating a preview. Only the existing ReaderSession may commit a preview.
internal sealed class ReaderTransfer
{
    public const int MaxBytes = 4 * 1024 * 1024;
    private const string Format = "DungeonAtlas/reader";
    private const int Version = 1;
    private const string Divider = "\n\n—— 导入笔记 ——\n";
    private readonly HashSet<string> _entries;
    private readonly HashSet<string> _badges = new(StringComparer.Ordinal);
    private readonly HashSet<string> _steps = new(StringComparer.Ordinal);
    private readonly HashSet<string> _discoveries;
    private readonly HashSet<string> _pages = new(StringComparer.Ordinal);

    internal ReaderTransfer(IEnumerable<string> entries, string badges, string journal, string lore)
    {
        _entries = new HashSet<string>(entries, StringComparer.Ordinal);
        _discoveries = new JournalCatalog(journal).Ids;
        using var awards = JsonDocument.Parse(badges);
        foreach (var award in awards.RootElement.EnumerateArray())
        {
            string id = award.GetProperty("id").GetString()!;
            _badges.Add(id);
            if (award.TryGetProperty("steps", out var steps))
                foreach (var target in steps.EnumerateArray()) _steps.Add(id + ":" + target.GetString());
        }
        using var stories = JsonDocument.Parse(lore);
        foreach (var story in stories.RootElement.EnumerateArray())
        {
            string id = story.GetProperty("id").GetString()!;
            foreach (var page in story.GetProperty("pages").EnumerateArray()) _pages.Add(id + "." + page[0].GetString());
        }
        _discoveries.UnionWith(_pages);
    }

    internal sealed class Shelf
    {
        public Dictionary<string, List<string>> Lists { get; } = new(StringComparer.Ordinal);
        public Dictionary<string, string> Notes { get; } = new(StringComparer.Ordinal);

        public int Count(string key) => Lists.TryGetValue(key, out var list) ? list.Count : 0;
    }

    internal sealed record Preview(Shelf Merged, bool Changed, int Conflicts, string Summary);

    private static void CheckSize(string value)
    {
        if (value.Length > MaxBytes || Encoding.UTF8.GetByteCount(value) > MaxBytes)
            throw new FormatException("备份上限为 4 MiB，请检查文件大小与笔记内容。");
    }

    // The local payload is already serialized by the same encoder as reader.json.
    internal static string Wrap(string payload)
    {
        string content = $"{{\"format\":\"{Format}\",\"version\":{Version},\"reader\":" + payload + "}";
        CheckSize(content);
        return content;
    }

    private static void Require(bool valid)
    {
        if (!valid) throw new FormatException("书架结构异常。请选择图鉴导出的备份或完整的 reader.json。");
    }

    private static void Known(bool valid)
    {
        if (!valid) throw new FormatException("书架中有本版无法识别的条目或进度。请核对图鉴版本。");
    }

    private Shelf Parse(string text, bool allowBackup)
    {
        CheckSize(text);
        using var doc = JsonDocument.Parse(text.TrimStart('\uFEFF'),
            new JsonDocumentOptions { MaxDepth = 6, AllowDuplicateProperties = false });
        var root = doc.RootElement;
        Require(root.ValueKind == JsonValueKind.Object);
        if (allowBackup && root.TryGetProperty("format", out var format))
        {
            if (format.ValueKind != JsonValueKind.String || format.GetString() != Format ||
                !root.TryGetProperty("version", out var version) || version.ValueKind != JsonValueKind.Number ||
                !version.TryGetInt32(out int value) || value != Version)
                throw new FormatException("备份类型或版本与当前图鉴不兼容。请核对文件来源。");
            Require(root.EnumerateObject().Count() == 3 && root.TryGetProperty("reader", out _));
            root = root.GetProperty("reader");
        }
        Require(root.ValueKind == JsonValueKind.Object);
        var shelf = new Shelf();
        foreach (var field in root.EnumerateObject())
        {
            if (field.Name == "notes")
            {
                Require(field.Value.ValueKind == JsonValueKind.Object);
                foreach (var note in field.Value.EnumerateObject())
                {
                    Known(_entries.Contains(note.Name));
                    Require(note.Value.ValueKind == JsonValueKind.String);
                    string body = note.Value.GetString()!;
                    Require(!body.Contains('\0'));
                    shelf.Notes.Add(note.Name, body);
                }
                continue;
            }
            var allowed = field.Name switch
            {
                "stars" or "recent" => _entries,
                "badges" => _badges,
                "badgeSteps" => _steps,
                "journalSeen" => _discoveries,
                _ => throw new FormatException("书架中含有未知字段。请核对备份类型与版本。")
            };
            Require(field.Value.ValueKind == JsonValueKind.Array);
            int count = field.Value.GetArrayLength();
            Require(count <= (field.Name == "recent" ? 40 : allowed.Count));
            var list = new List<string>(count);
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in field.Value.EnumerateArray())
            {
                Require(item.ValueKind == JsonValueKind.String);
                string id = item.GetString()!;
                Known(allowed.Contains(id));
                Require(seen.Add(id));
                list.Add(id);
            }
            shelf.Lists.Add(field.Name, list);
        }
        Require(shelf.Lists.ContainsKey("stars") && shelf.Lists.ContainsKey("recent") &&
            root.TryGetProperty("notes", out _));
        return shelf;
    }

    internal string Describe(string local)
    {
        var shelf = Parse(local, false);
        int pages = shelf.Lists.GetValueOrDefault("journalSeen")?.Count(_pages.Contains) ?? 0;
        return $"收藏 {shelf.Count("stars")} · 最近 {shelf.Count("recent")} · 笔记 {shelf.Notes.Count}\n" +
            $"徽章 {shelf.Count("badges")} · 分项 {shelf.Count("badgeSteps")} · 日志 {shelf.Count("journalSeen") - pages} · 故事页 {pages}";
    }

    // Compare complete note blocks so that “门” and “锁门” both survive.
    // Two devices may each have a copy of an earlier merge, in a different order.
    private static string MergeNotes(string local, string incoming)
    {
        if (local == incoming) return local;
        var existing = new HashSet<string>(local.Split(Divider, StringSplitOptions.None), StringComparer.Ordinal);
        var additions = incoming.Split(Divider, StringSplitOptions.None)
            .Where(block => !existing.Contains(block)).ToArray();
        return additions.Length == 0 ? local : local + Divider + string.Join(Divider, additions);
    }

    internal Preview Merge(string local, string content)
    {
        // Both are private copies. No arrays, notes or state are shared with the UI.
        var merged = Parse(local, false);
        var source = Parse(content, true);
        int skipped = 0, pages = 0, added = 0, conflicts = 0;
        var counts = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var (key, items) in source.Lists)
        {
            var target = merged.Lists.GetValueOrDefault(key) ?? [];
            var seen = new HashSet<string>(target, StringComparer.Ordinal);
            int before = target.Count;
            foreach (var id in items)
            {
                if (!seen.Add(id)) continue;
                if (key == "recent" && target.Count >= 40)
                {
                    skipped++;
                    continue;
                }
                if (key == "journalSeen" && _pages.Contains(id)) pages++;
                target.Add(id);
            }
            if (target.Count != before)
            {
                counts[key] = target.Count - before;
                merged.Lists[key] = target;
            }
        }
        foreach (var (id, text) in source.Notes)
        {
            if (merged.Notes.TryAdd(id, text)) added++;
            else
            {
                string previous = merged.Notes[id];
                string combined = MergeNotes(previous, text);
                if (combined == previous) continue;
                merged.Notes[id] = combined;
                conflicts++;
            }
        }
        int Delta(string field) => counts.GetValueOrDefault(field);
        bool changed = added + conflicts + counts.Count > 0;
        string summary = changed
            ? $"新增收藏 {Delta("stars")} · 最近 {Delta("recent")} · 笔记 {added}\n" +
              $"新增徽章 {Delta("badges")} · 分项 {Delta("badgeSteps")} · 日志 {Delta("journalSeen") - pages} · 故事页 {pages}"
            : "没有可新增的记录。";
        if (conflicts > 0) summary += $"\n{conflicts} 条笔记内容有差异，将在本机原文下方追加。";
        if (skipped > 0) summary += $"\n最近访问保留 40 项，本机优先，将跳过备份中的 {skipped} 项。";
        return new Preview(merged, changed, conflicts, summary);
    }
}
