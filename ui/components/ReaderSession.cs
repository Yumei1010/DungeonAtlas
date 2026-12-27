using System;
using Godot;

namespace DungeonAtlas.UI;

// The view updates in memory while typing. All writes pass through the same
// timer and synchronous flush path on navigation, closing, and Android pause.
internal sealed class ReaderSession
{
    private readonly AtlasBridge _bridge;
    private readonly Godot.Timer _timer;
    private readonly Map _extra;
    private bool _decoded;

    public Map Record { get; set; } = new() { ["stars"] = new GArray(), ["recent"] = new GArray(), ["notes"] = new Map() };
    public bool IsLocked => !_decoded || _bridge.ReaderReadOnly();
    public string Notice => _decoded ? _bridge.ReaderNotice() : "书架读取失败，已保留原文件并暂停保存。";

    public ReaderSession(Atlas app)
    {
        _bridge = app.Bridge;
        _extra = app.Data.Extra;
        _timer = new Godot.Timer { WaitTime = 0.4, OneShot = true };
        _timer.Timeout += () => app.SaveData();
        app.AddChild(_timer);
        Load();
    }

    public void Load()
    {
        var data = Json.ParseString(_bridge.LoadReader());
        _decoded = data.VariantType == Variant.Type.Dictionary;
        if (_decoded) Record = data.AsGodotDictionary();
    }

    public void Schedule() => _timer.Start();

    public bool Flush()
    {
        _timer.Stop();
        return !IsLocked && _bridge.SaveReader(Json.Stringify(Record, "", false));
    }

    // Publish the preview to the live shelf only after the existing single-writer
    // store has durably committed the entire merge.
    public bool CommitImport(Map merged)
    {
        if (IsLocked) return false;
        _timer.Stop();
        if (!_bridge.SaveReader(Json.Stringify(merged, "", false))) return false;
        Record = merged;
        return true;
    }

    public void Visit(string id)
    {
        if (IsLocked) return;
        var recent = Record.Arr("recent");
        recent.Remove(id);
        recent.Insert(0, id);
        while (recent.Count > 40) recent.RemoveAt(recent.Count - 1);
    }

    public void Toggle(string id)
    {
        if (IsLocked) return;
        var stars = Record.Arr("stars");
        if (stars.Contains(id)) stars.Remove(id);
        else stars.Insert(0, id);
    }

    private bool IsBadge(string id) =>
        id.StartsWith("badge/", StringComparison.Ordinal) && _extra.ContainsKey(id);

    private bool IsBadgeStep(string id, string target) =>
        IsBadge(id) && _extra.Obj(id).TryGetValue("steps", out var steps) &&
        steps.AsGodotArray().Contains(target);

    private bool HasMark(string field, string key) =>
        Record.TryGetValue(field, out var marks) && marks.AsGodotArray().Contains(key);

    public bool IsEarned(string id) => IsBadge(id) && HasMark("badges", id);
    public bool ToggleBadge(string id) => IsBadge(id) && ToggleMark("badges", id);

    // The same hero can count toward several badges, each with an independent checklist.
    public bool IsStepDone(string id, string target) =>
        IsBadgeStep(id, target) && HasMark("badgeSteps", id + ":" + target);

    public bool ToggleBadgeStep(string id, string target) =>
        IsBadgeStep(id, target) && ToggleMark("badgeSteps", id + ":" + target);

    internal bool HasDiscovery(string id) => HasMark("journalSeen", id);

    internal bool ToggleDiscovery(string id) => ToggleMark("journalSeen", id);

    private bool ToggleMark(string field, string key)
    {
        if (IsLocked) return false;
        // Create the field lazily so untouched legacy shelves retain their exact shape.
        bool existed = Record.TryGetValue(field, out var previous);
        var next = existed ? previous.AsGodotArray().Duplicate() : new GArray();
        if (next.Contains(key)) next.Remove(key);
        else next.Add(key);
        Record[field] = next;
        if (Flush()) return true;

        // Roll back this change only. Preserve pending note edits for a later retry.
        if (existed) Record[field] = previous;
        else Record.Remove(field);
        return false;
    }
}
