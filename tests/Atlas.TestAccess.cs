#if DEBUG
using Godot;

namespace DungeonAtlas.UI;

// Keep the cross-version fixtures identical. This adapter is compiled only for
// the editor/test assembly and has no code or resources in the export.
public partial class Atlas
{
    public Map page { get => Page; set => Page = value; }
    public Map record { get => Record; set => _session.Record = value; }
    public Map items => Data.Items;
    public Map mobs => Data.Mobs;
    public Map topics => Data.Topics;
    public Map aliases => Data.Aliases;
    public Map book => Data.Book;
    public Map nums => Data.Nums;
    public Map art => Data.Art;
    public AtlasTexture cached_texture(string key) => Data.Textures[key];

    // The fixed-FPS runner may stop the native renderer before the managed
    // finalizer queue is drained. Run this only after the tested scene is gone.
    public void drain_managed()
    {
        System.GC.Collect();
        System.GC.WaitForPendingFinalizers();
        System.GC.Collect();
        System.GC.WaitForPendingFinalizers();
    }

    public Map extras => Data.Extra;
    public Map entries => Data.Entries;
    public GArray SHELVES => Data.Shelves;
    public GArray REGIONS => Data.Regions;
    public AtlasBridge atlas_bridge => Bridge;
    public VBoxContainer body => Body;
    public ScrollContainer scroller => Scroller;
    public LineEdit? search_field => SearchField;
    public VBoxContainer? matches_box => MatchesBox;
    public TextEdit? note_editor => NoteEditor;
    public Label reader_notice => _frame.Notice;
    public string tc_left { get => Combat.Left; set => Combat.Left = value; }
    public string tc_right { get => Combat.Right; set => Combat.Right = value; }
    public string tc_enemy { get => Combat.Enemy; set => Combat.Enemy = value; }
    public string tc_armor { get => Combat.Armor; set => Combat.Armor = value; }
    public int tc_level { get => Combat.Level; set => Combat.Level = value; }
    public int tc_sim_level { get => Combat.SimLevel; set => Combat.SimLevel = value; }
    public void go(string id) => Go(id);
    public void go(string id, Map args) => Go(id, args);
    public void back() => Back();
    public void repaint() => Repaint();
    public void transfer_selected(bool save, string path) => Transfer?.Selected(save, path);
    public int loot_sources(string id) => Data.Loot.Sources.TryGetValue(id, out var ids) ? ids.Count : 0;
    public void simulate_keyboard(int height) => _frame.ApplyKeyboardHeight(height);
    public void switch_tab(string id) => SwitchTab(id);
    public void sprite(Control parent, string key) => Data.Sprite(parent, key, 42);
    public void wipe(Node parent) => Wipe(parent);
    public Map read_json(string key) => AtlasData.Dictionary(key);
    public GArray find_results() => Browse.FindResults();
    public void query_changed(string text) => Browse.QueryChanged(text);
    public void toggle_star() => ToggleStar();
    public bool toggle_badge(string id) => _session.ToggleBadge(id);
    public bool is_earned(string id) => _session.IsEarned(id);
    public bool is_step_done(string id, string target) => _session.IsStepDone(id, target);
    public bool toggle_badge_step(string id, string target) => _session.ToggleBadgeStep(id, target);
    public bool reader_locked() => ReaderLocked();
    public void load_record() => _session.Load();
    public bool save_data() => SaveData();
    public void refresh_reader_notice() => RefreshNotice();
    public void compare_page() => Combat.ComparePage();
    public void sim_page() => Combat.SimPage();
    public void adjust_level(int delta) => Combat.AdjustLevel(delta);
    public void use_gear(string key, bool armor) => Combat.UseGear(key, armor);
    public void face_mob(string key) => Combat.FaceMob(key);
    public void gear_panel(string key, bool armor) => Combat.GearPanel(key, armor);
    public GArray tc_data(string key, int level) => Combat.TcData(key, level);
    public string tc_num(Variant value) => Combat.TcNum(value);
}
#endif
