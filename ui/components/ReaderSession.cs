using Godot;

namespace DungeonAtlas.UI;

// The view updates in memory while typing. All writes pass through the same
// timer and synchronous flush path on navigation, closing, and Android pause.
internal sealed class ReaderSession
{
    private readonly AtlasBridge _bridge;
    private readonly Godot.Timer _timer;
    private bool _decoded;

    public Map Record { get; set; } = new() { ["stars"] = new GArray(), ["recent"] = new GArray(), ["notes"] = new Map() };
    public bool IsLocked => !_decoded || _bridge.ReaderReadOnly();
    public string Notice => _decoded ? _bridge.ReaderNotice() : "书架读取失败，已保留原文件并暂停保存。";

    public ReaderSession(Atlas app)
    {
        _bridge = app.Bridge;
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
}
