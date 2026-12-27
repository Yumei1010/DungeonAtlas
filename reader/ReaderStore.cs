using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.Json;

namespace DungeonAtlas.Reader;

/// <summary>Single-writer store for the original reader.json format.</summary>
internal sealed class ReaderStore(string path)
{
    private const string Empty = """{"stars":[],"recent":[],"notes":{}}""";
    private static readonly UTF8Encoding Utf8 = new(false, true);
    private byte[]? _snapshot;
    private bool _restoring;

    public bool IsReadOnly { get; private set; } = true;
    public string Notice { get; private set; } = "";

    public string Load()
    {
        IsReadOnly = true;
        _restoring = false;
        Notice = "";
        try
        {
            _snapshot = Read(path);
            if (Decode(_snapshot) is { } original)
            {
                IsReadOnly = false;
                return original;
            }

            var backup = Read(path + ".bak");
            if (Decode(backup) is { } recovered)
            {
                _restoring = true;
                IsReadOnly = false;
                Notice = "已从上一次备份读取书架，保存时将保留损坏的原文件。";
                return recovered;
            }

            if (_snapshot is null && backup is null)
                IsReadOnly = false;
            else
                Notice = "书架记录损坏，已保留原文件并暂停保存。";
        }
        catch (Exception ex) when (IsFileError(ex))
        {
            Notice = "书架读取失败，已暂停保存。请检查设备存储后重启图鉴。";
        }
        return Empty;
    }

    public bool Save(string json)
    {
        if (IsReadOnly) return false;
        var content = Utf8.GetBytes(json);
        if (Decode(content) is null)
        {
            Notice = "书架数据格式异常，本次修改未保存。";
            return false;
        }

        try
        {
            if (_snapshot is not null && !_restoring && content.AsSpan().SequenceEqual(_snapshot))
            {
                Notice = "";
                return true;
            }

            // Ignore duplicate timer flushes and never overwrite an unexpected on-disk change.
            var disk = Read(path);
            if ((disk is null) != (_snapshot is null) || !disk.AsSpan().SequenceEqual(_snapshot))
            {
                IsReadOnly = true;
                Notice = "书架文件已在别处修改。请复制尚未保存的笔记，再重启图鉴。";
                return false;
            }

            bool firstSave = disk is null && !_restoring;
            if (_restoring)
            {
                // Leave the known-good .bak untouched until a new primary is durable.
                if (disk is not null)
                    WriteAtomic(path + ".corrupt-" + Guid.NewGuid().ToString("N"), disk);
            }
            else if (disk is not null)
                WriteAtomic(path + ".bak", disk);

            WriteAtomic(path, content);
            _snapshot = content;
            _restoring = false;
            Notice = "";
            if (firstSave)
            {
                // A fresh shelf has no old revision. Only back up the new one
                // after commit, or a failed first mark can reappear on reload.
                try { WriteAtomic(path + ".bak", content); }
                catch (Exception ex) when (IsFileError(ex))
                {
                    Notice = "书架已保存，首次备份创建失败。请检查设备存储。";
                }
            }
            return true;
        }
        catch (Exception ex) when (IsFileError(ex))
        {
            Notice = "书架保存失败。请检查设备存储，并复制尚未保存的笔记。";
            return false;
        }
    }

    private static bool IsFileError(Exception ex) => ex is IOException or UnauthorizedAccessException;

    private static byte[]? Read(string name)
    {
        try { return File.ReadAllBytes(name); }
        catch (FileNotFoundException) { return null; }
    }

    private static void WriteAtomic(string destination, byte[] data)
    {
        var stage = destination + ".tmp";
        try
        {
            using (var stream = new FileStream(stage, FileMode.Create, FileAccess.Write, FileShare.None))
            {
                stream.Write(data);
                stream.Flush(flushToDisk: true);
            }
            File.Move(stage, destination, overwrite: true);
        }
        finally
        {
            if (File.Exists(stage)) File.Delete(stage);
        }
    }

    // Validate nested values too. A number in notes, for example, breaks the notes view.
    private static string? Decode(byte[]? data)
    {
        if (data is null) return null;
        try
        {
            var json = Utf8.GetString(data).TrimStart('\uFEFF');
            using var document = JsonDocument.Parse(json, new JsonDocumentOptions { AllowDuplicateProperties = false });
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object ||
                !root.TryGetProperty("stars", out var stars) || !ValidIds(stars) ||
                !root.TryGetProperty("recent", out var recent) || !ValidIds(recent) ||
                (root.TryGetProperty("journalSeen", out var journal) && !ValidDiscoveries(journal)) ||
                (root.TryGetProperty("badges", out var badges) && !ValidMarks(badges, steps: false)) ||
                (root.TryGetProperty("badgeSteps", out var steps) && !ValidMarks(steps, steps: true)) ||
                !root.TryGetProperty("notes", out var notes) || notes.ValueKind != JsonValueKind.Object)
                return null;
            foreach (var note in notes.EnumerateObject())
                if (note.Value.ValueKind != JsonValueKind.String || note.Value.GetString() is null)
                    return null;
            return json;
        }
        catch (Exception ex) when (ex is JsonException or DecoderFallbackException or InvalidOperationException)
        {
            return null;
        }
    }

    private static bool ValidIds(JsonElement list)
    {
        if (list.ValueKind != JsonValueKind.Array) return false;
        foreach (var id in list.EnumerateArray())
            if (id.ValueKind != JsonValueKind.String || string.IsNullOrEmpty(id.GetString()))
                return false;
        return true;
    }

    // Older saves omit these fields. Preserve valid IDs from other atlas versions
    // even if the current catalogue has no entry to display for one of them.
    private static bool ValidDiscoveries(JsonElement list)
    {
        if (!ValidIds(list)) return false;
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var element in list.EnumerateArray())
        {
            string id = element.GetString()!;
            int slash = id.IndexOf('/');
            if (slash < 1 || slash == id.Length - 1 || !seen.Add(id)) return false;
            for (int i = 0; i < id.Length; i++)
                if (i != slash && !char.IsAsciiLetterOrDigit(id[i]) && id[i] is not ('_' or '-' or '.')) return false;
        }
        return true;
    }

    private static bool ValidMarks(JsonElement list, bool steps)
    {
        if (list.ValueKind != JsonValueKind.Array) return false;
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var element in list.EnumerateArray())
        {
            if (element.ValueKind != JsonValueKind.String || element.GetString() is not { } id ||
                !seen.Add(id)) return false;
            var parts = id.Split(':', 2);
            if (parts.Length != (steps ? 2 : 1) || !ValidKey(parts[0], "badge/")) return false;
            if (steps && !ValidKey(parts[1], "hero/") && !ValidKey(parts[1], "sub/")) return false;
        }
        return true;
    }

    private static bool ValidKey(string key, string prefix)
    {
        if (!key.StartsWith(prefix, StringComparison.Ordinal) || key.Length == prefix.Length) return false;
        foreach (char c in key.AsSpan(prefix.Length))
            if (c != '_' && !char.IsAsciiLetterOrDigit(c)) return false;
        return true;
    }
}
