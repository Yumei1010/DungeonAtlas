using Godot;
using System;
using System.Collections.Generic;

namespace DungeonAtlas.UI;

// Scene entry point. Commands change the navigation state before views render.
// All controls, services and caches are scoped to the lifetime of this scene.
public partial class Atlas : Control
{
    internal AtlasBridge Bridge { get; private set; } = null!;
    internal AtlasData Data { get; private set; } = null!;
    internal AtlasArt Art { get; private set; } = null!;
    internal EntryCards Cards { get; private set; } = null!;
    internal CombatView Combat { get; private set; } = null!;
    internal FieldGuide Field { get; private set; } = null!;
    internal BrowseView Browse { get; private set; } = null!;
    internal DetailView Details { get; private set; } = null!;
    internal Font UiFont { get; private set; } = null!;
    internal LineEdit? SearchField { get; set; }
    internal VBoxContainer? MatchesBox { get; set; }
    internal TextEdit? NoteEditor { get; set; }
    internal ScrollContainer Scroller => _frame.Scroller;
    internal VBoxContainer Body => _frame.Body;
    internal Map Record => _session.Record;
    internal Map Page { get; private set; } = new() { ["id"] = "home" };

    private readonly List<Map> _history = [];
    private AtlasFrame _frame = null!;
    private NavigationBar _navigation = null!;
    private ReaderSession _session = null!;
    private HomeView _home = null!;
    private GuideView _guide = null!;
    private ReaderView _reader = null!;
    private int _revision;
    internal TransferView? Transfer { get; private set; }

    internal bool CommitImport(Map merged)
    {
        bool saved = _session.CommitImport(merged);
        RefreshNotice();
        return saved;
    }

    public override void _Ready()
    {
        UiFont = AtlasData.LoadFont();
        Theme = new Theme { DefaultFont = UiFont, DefaultFontSize = 15 };
        GetTree().QuitOnGoBack = false;
        Bridge = new AtlasBridge();
        AddChild(Bridge);
        Data = new AtlasData(Bridge);
        Art = new AtlasArt(Data);
        _session = new ReaderSession(this);
        _frame = new AtlasFrame(this);
        _navigation = new NavigationBar(this);
        Cards = new EntryCards(this);
        Combat = new CombatView(this);
        Browse = new BrowseView(this);
        Field = new FieldGuide(this);
        Details = new DetailView(this);
        _guide = new GuideView(this);
        _reader = new ReaderView(this);
        _home = new HomeView(this);
        RefreshNotice();
        Repaint();
    }

    public override void _ExitTree() => Art?.Release();

    public override void _Process(double delta) => _frame?.UpdateKeyboard();

    public override void _Notification(int what)
    {
        if (_frame is null) return;
        if (what == NotificationWMGoBackRequest) Back();
        else if (what == NotificationApplicationPaused || what == NotificationWMCloseRequest) SaveData();
    }

    public override void _UnhandledKeyInput(InputEvent input)
    {
        if (input.IsActionPressed("ui_cancel")) Back();
    }

    internal bool ReaderLocked() => _session.IsLocked;
    internal void RequestNoteSave() => _session.Schedule();

    private void RefreshNotice()
    {
        _frame.Notice.Text = _session.Notice;
        _frame.Notice.Visible = _frame.Notice.Text.Length > 0;
        if (IsInstanceValid(NoteEditor)) NoteEditor!.Editable = !ReaderLocked();
    }

    internal bool SaveData()
    {
        _reader.SyncDraft();
        bool saved = _session.Flush();
        RefreshNotice();
        return saved;
    }

    internal bool IsEarned(string id) => _session.IsEarned(id);

    internal bool IsStepDone(string id, string target) => _session.IsStepDone(id, target);

    internal void ToggleBadge(string id, Control source, string? target = null)
    {
        // Detached controls may still emit signals until Godot frees them.
        if (!source.IsInsideTree() || id != Page.Str("id") || ReaderLocked()) return;
        _reader.SyncDraft();
        bool saved = target is null ? _session.ToggleBadge(id) : _session.ToggleBadgeStep(id, target);
        RefreshNotice();
        if (!saved) return;
        Page["scroll"] = Scroller.ScrollVertical;
        Repaint();
    }

    internal bool HasDiscovery(string id) => _session.HasDiscovery(id);

    internal void ToggleDiscovery(string id, Control source)
    {
        if (!source.IsInsideTree() || ReaderLocked()) return;
        string route = Page.Str("id");
        bool valid = route == "journal" ? Data.Journal.Ids.Contains(id)
            : route.StartsWith("lore/", StringComparison.Ordinal) && Data.Extra.ContainsKey(route)
                && Array.IndexOf(FieldGuide.StoryKeys(Data.Extra.Obj(route)), id) >= 0;
        if (!valid) return;
        _reader.SyncDraft();
        bool saved = _session.ToggleDiscovery(id);
        RefreshNotice();
        if (saved)
        {
            Page["scroll"] = Scroller.ScrollVertical;
            Repaint();
        }
    }

    internal void ToggleStar()
    {
        if (ReaderLocked()) return;
        _session.Toggle(Page.Str("id"));
        SaveData();
        Page["scroll"] = Scroller.ScrollVertical;
        Repaint();
    }

    internal void Go(string id, Map? args = null)
    {
        if (Page.Str("id") == id && (args is null || args.Count == 0)) return;
        Page["scroll"] = Scroller.ScrollVertical;
        _history.Add(Page);
        if (_history.Count > 40) _history.RemoveAt(0);
        Page = new Map { ["id"] = id };
        if (args is not null) Page.Merge(args);
        if (Data.Entries.ContainsKey(id))
        {
            _session.Visit(id);
            SaveData();
        }
        Repaint();
    }

    internal void SwitchTab(string id)
    {
        _history.Clear();
        if (id != "home") _history.Add(new Map { ["id"] = "home" });
        Page = new Map { ["id"] = id };
        Repaint();
    }

    internal void Back()
    {
        if (_frame.DismissKeyboard()) return;
        if (_history.Count > 0)
        {
            Page = _history[^1];
            _history.RemoveAt(_history.Count - 1);
            Repaint();
        }
        else if (Page.Str("id") != "home") SwitchTab("home");
        else
        {
            SaveData();
            GetTree().Quit();
        }
    }

    internal void Change(string key, Variant value, bool keepScroll = false)
    {
        Page[key] = value;
        Page["scroll"] = keepScroll ? Scroller.ScrollVertical : 0;
        Repaint();
    }

    internal void Repaint()
    {
        if (IsInstanceValid(NoteEditor)) SaveData();
        NoteEditor = null;
        SearchField = null;
        MatchesBox = null;
        int rev = ++_revision;
        Transfer = null;
        _frame.Clear();
        string id = Page.Str("id");
        var path = id.Split('/', 2);
        var mode = path[0];
        string arg = path.Length == 2 ? path[1] : "";
        _navigation.Render(_frame.Top, _frame.Nav, mode);
        switch (mode)
        {
            case "home": _home.Render(); break;
            case "heroes": Field.Heroes(); break;
            case "index" or "items" or "mobs" or "recipes" or "search": Browse.Listing(mode); break;
            case "i": Details.ItemPage(Data.Items.Obj(arg)); break;
            case "m": Details.MobPage(Data.Mobs.Obj(arg)); break;
            case "t": _guide.TopicPage(Data.Topics.Obj(arg)); break;
            case "c": _guide.ChapterPage(int.Parse(arg)); break;
            case "guide": _guide.GuidePage(); break;
            case "mine": _reader.MinePage(); break;
            case "transfer":
                Transfer = new TransferView(this);
                Transfer.Render();
                break;
            case "loot": new LootView(this).Render(); break;
            case "bosses": new BossView(this).Render(); break;
            case "journal": new JournalView(this).Render(); break;
            case "planner": new ScoreView(this).Render(); break;
            case "compare": Combat.ComparePage(); break;
            case "sim": Combat.SimPage(); break;
            case "floors": Browse.FloorsPage(); break;
            case "about": _guide.AboutPage(); break;
            case "license": _guide.LicensePage(arg); break;
            default:
                if (Data.Extra.ContainsKey(id)) Field.Detail(mode, Data.Extra.Obj(id));
                break;
        }
        if (Data.Entries.ContainsKey(id))
        {
            if (mode == "i" && Data.Loot.Sources.TryGetValue(id, out var drops))
                Btn(Body, $"特殊掉落来源  ·  {drops.Count}", () => Go("loot", new Map { ["item"] = id }), true);
            if (mode is "i" or "m" or "t") Field.References(id);
            _reader.NotesPage(id);
        }
        Lab(Body, "", 6);
        RestorePosition(rev, mode);
    }

    private async void RestorePosition(int revision, string mode)
    {
        var tree = GetTree();
        for (int i = 0; i < 2; i++)
        {
            await ToSignal(tree, SceneTree.SignalName.ProcessFrame);
            if (!IsInstanceValid(this) || !IsInsideTree() || revision != _revision) return;
        }
        Scroller.ScrollVertical = Page.Int("scroll");
        if (mode == "search" && Page.Str("query").Length == 0 && SearchField is { } input)
        {
            input.GrabFocus();
            if (OS.GetName() == "Android") input.Edit();
        }
    }
}
