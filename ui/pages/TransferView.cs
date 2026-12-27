using Godot;
using DungeonAtlas.Reader;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace DungeonAtlas.UI;

// An import proposal lives only as long as its original view. History, logs,
// navigation state, and the shelf never receive the raw external payload.
internal sealed class TransferView(Atlas app) : AtlasView(app)
{
    private VBoxContainer _status = null!;
    private string _pending = "", _snapshot = "", _manualText = "";
    private TextEdit? _input;
    private int _kind;
    private bool _picking;
    private bool Current => GodotObject.IsInstanceValid(App) && App.IsInsideTree() &&
        App.Transfer == this && GodotObject.IsInstanceValid(_status) && _status.IsInsideTree();
    private static readonly string[] Kinds = ["收藏条目", "已获得徽章", "日志发现", "已读故事页", "单条笔记"];

    public void Render()
    {
        var overview = Box(Body, Active);
        var line = Row(overview);
        Sprite(line, "LostBackpack", 32);
        Lab(line, "本机书架", 18, Mint).VerticalAlignment = VerticalAlignment.Center;
        if (ReaderLocked())
        {
            Lab(overview, "书架正处于保护状态。请检查存储或原记录后重启，再尝试迁移。", 15, Rose);
            return;
        }
        var current = Bridge.ExportReader(Record);
        if (current.Str("error") != "")
        {
            Lab(overview, current.Str("error"), 15, Rose);
            return;
        }
        Lab(overview, current.Str("summary"));
        _status = Col(Body, 5);
        bool manual = Page.Flag("manual");
        var tabs = Row(Body);
        Btn(tabs, "备份与导入", () => { if (Current && manual) Change("manual", false); }, !manual);
        Btn(tabs, "旧版补录", () => { if (Current && !manual) Change("manual", true); }, manual);
        if (manual) ManualForm();
        else
        {
            Heading("导出备份");
            var output = Row(Body);
            Btn(output, "保存文件", () => Choose(true), true);
            Btn(output, "复制备份", Copy);
            Lab(Body, "备份含笔记原文，请保存在私人位置。卸载前建议先导出，并在新版核对记录。", 14, Muted);
            Heading("导入并合并");
            var input = Row(Body);
            Btn(input, "选择文件", () => Choose(false));
            Btn(input, "从剪贴板读取", () =>
            {
                if (Current) Preview(DisplayServer.ClipboardGet());
            });
            Lab(Body, "支持图鉴备份与旧版 reader.json，最大 4 MiB。选好后先预览，确认才写入。", 14, Muted);
            var help = Box(Body);
            Lab(help, "合并规则", 15, Gold);
            Lab(help, "进度取并集。同一条目的不同笔记分段保留。最近访问优先保留本机记录，最多 40 项。", 14);
            Lab(help, "旧版没有导出按钮时，可切到「旧版补录」按名称迁移。", 14, Muted);
        }
        if (App.Page.Flag("saved"))
        {
            Page.Remove("saved");
            Report("书架已合并并保存。", Mint);
        }
    }

    private void Report(string message, Color color)
    {
        if (!Current) return;
        _pending = _snapshot = "";
        Wipe(_status);
        if (message.Length != 0) Lab(_status, message, 15, color);
        Page["scroll"] = 0;
        Scroller.ScrollVertical = 0;
    }

    private void Copy()
    {
        if (!Current) return;
        var data = Bridge.ExportReader(Record);
        string content = data.Str("content");
        if (data.Str("error") != "") { Report(data.Str("error"), Rose); return; }
        if (Encoding.UTF8.GetByteCount(content) > 128 * 1024)
        {
            Report("备份超过 128 KiB，请使用「保存文件」。", Gold);
            return;
        }
        DisplayServer.ClipboardSet(content);
        bool copied = DisplayServer.ClipboardGet() == content;
        Report(copied ? "已复制。请在目标图鉴中从剪贴板读取，完成后清理剪贴板。" : "剪贴板写入失败，请改用文件。", copied ? Mint : Rose);
    }

    private void Choose(bool save)
    {
        if (!Current || _picking) return;
        Report("", Mint);
        _picking = true;
        var callback = Callable.From<bool, string[], int>((ok, paths, _) =>
        {
            if (!Current || !_picking) return;
            _picking = false;
            if (ok && paths.Length == 1 && paths[0].Length > 0) Selected(save, paths[0]);
        });
        var mode = save ? DisplayServer.FileDialogMode.SaveFile : DisplayServer.FileDialogMode.OpenFile;
        string name = save ? $"DungeonAtlas-{DateTime.Now:yyyyMMdd-HHmmss}.json" : "";
        string[] filters = save ? ["*.json;JSON;application/json"] : ["*.json;JSON;application/json", "*;全部文件;*/*"];
        var result = DisplayServer.FileDialogShow(save ? "保存书架备份" : "读取书架备份", "", name, false, mode, filters, callback);
        if (result != Error.Ok)
        {
            _picking = false;
            Report("系统文件选择器暂不可用，请使用剪贴板。", Gold);
        }
    }

    internal void Selected(bool save, string path)
    {
        if (!Current || ReaderLocked()) return;
        if (save)
        {
            var data = Bridge.ExportReader(Record);
            string issue = data.Str("error");
            if (issue == "") issue = TransferFile.Write(path, data.Str("content"));
            Report(issue == "" ? "备份已保存，回读校验通过。" : issue, issue == "" ? Mint : Rose);
        }
        else
        {
            string issue = TransferFile.Read(path, out string content);
            if (issue == "") Preview(content);
            else Report(issue, Rose);
        }
    }

    internal void Preview(string content)
    {
        if (!Current || ReaderLocked()) return;
        if (string.IsNullOrWhiteSpace(content)) { Report("请先选择备份或复制完整的备份文本。", Gold); return; }
        var proposal = Bridge.PreviewReader(Record, content);
        if (proposal.Str("error") != "") { Report(proposal.Str("error"), Rose); return; }
        if (!proposal.Flag("changed")) { Report(proposal.Str("summary"), Mint); return; }
        Report("", Mint);
        _pending = content;
        _manualText = _input?.Text ?? "";
        _snapshot = Json.Stringify(Record, "", false);
        var card = Box(_status);
        Lab(card, "合并预览", 16, Gold);
        Lab(card, proposal.Str("summary"), 14);
        var actions = Row(card);
        Btn(actions, "取消", () => { if (card.IsInsideTree()) Report("已取消，原记录保持不变。", Muted); });
        Btn(actions, "确认合并", () => { if (card.IsInsideTree()) Commit(); }, true);
    }

    private void Commit()
    {
        if (!Current || ReaderLocked() || _pending == "") return;
        if (_input != null && _input.Text != _manualText)
        {
            Report("内容已修改，请重新预览。", Gold);
            return;
        }
        if (_snapshot != Json.Stringify(Record, "", false))
        {
            Report("书架内容已变动，请重新预览。", Gold);
            return;
        }
        var fresh = Bridge.PreviewReader(Record, _pending);
        if (fresh.Str("error") != "" || !fresh.Flag("changed") || !App.CommitImport(fresh.Obj("merged")))
        {
            Report("合并未写入，已保留原记录。请检查书架状态后重试。", Rose);
            return;
        }
        _pending = _snapshot = "";
        Change("saved", true);
    }

    private void ManualForm()
    {
        Lab(Body, "适用于尚无导出入口的旧预览版。保留旧应用，对照书架输入或粘贴名称。", 14, Muted);
        Pick(Body, Kinds, 0, i =>
        {
            if (!Current || _input == null) return;
            _kind = i;
            _input.PlaceholderText = Hint(i);
            Report("", Mint);
        });
        _input = new TextEdit
        {
            PlaceholderText = Hint(0), WrapMode = TextEdit.LineWrappingMode.Boundary,
            CustomMinimumSize = new Vector2(0, 140)
        };
        _input.AddThemeStyleboxOverride("normal", Shape(Bg, Edge));
        _input.AddThemeStyleboxOverride("focus", Shape(Tile, Mint));
        _input.TextChanged += () =>
        {
            if (Current && _pending != "" && _manualText != _input.Text) Report("内容已修改，请重新预览。", Gold);
        };
        Body.AddChild(_input);
        Btn(Body, "预览补录", PrepareManual, true);
        Lab(Body, "每行一个完整名称或条目 ID。笔记请在首行写条目名，第二行起粘贴原文。遇到同名项时可改填 ID。", 14, Muted);
        Lab(Body, "勾选分项可在徽章详情中继续补录。", 14, Muted);
    }

    private static string Hint(int kind) => kind switch
    {
        1 => "解锁法师！", 2 => "白化老鼠", 3 => "拒斥", 4 => "长剑\n在这里粘贴旧版笔记",
        _ => "长剑\n骷髅"
    };

    private void PrepareManual()
    {
        if (!Current || _input == null || ReaderLocked()) return;
        string text = _input.Text.Replace("\r\n", "\n");
        _input.ReleaseFocus();
        DisplayServer.VirtualKeyboardHide();
        if (text.Length > 65536) { Report("请分批补录，每批最多 65,536 个字符。", Gold); return; }
        string[] lines = text.Split('\n', _kind == 4 ? 2 : int.MaxValue);
        if (_kind == 4 && (lines.Length < 2 || string.IsNullOrWhiteSpace(lines[1])))
        { Report("请在条目名称下方填写笔记原文。", Gold); return; }
        var keys = new Dictionary<string, string>(StringComparer.Ordinal);
        void Include(string title, string id)
        {
            if (!keys.TryAdd(title, id) && keys[title] != id) keys[title] = "";
            keys[id] = id;
        }
        if (_kind == 2)
        {
            foreach (var group in App.Data.Journal.Sections)
                foreach (var slot in group.Slots) Include(slot.Title, slot.Id);
        }
        else if (_kind == 3)
        {
            foreach (var record in App.Data.Extra)
            {
                if (!record.Key.AsString().StartsWith("lore/", StringComparison.Ordinal)) continue;
                var story = record.Value.AsGodotDictionary();
                var ids = FieldGuide.StoryKeys(story);
                var pages = story.Arr("pages");
                for (int i = 0; i < ids.Length; i++) Include(pages[i].AsGodotArray()[1].AsString(), ids[i]);
            }
        }
        else foreach (var pair in Entries)
        {
            string id = pair.Key.AsString();
            if (_kind != 1 || id.StartsWith("badge/", StringComparison.Ordinal))
                Include(pair.Value.AsGodotDictionary().Str("name"), id);
        }
        var shelf = new Map { ["stars"] = new GArray(), ["recent"] = new GArray(), ["notes"] = new Map() };
        string field = _kind switch { 1 => "badges", 2 or 3 => "journalSeen", _ => "stars" };
        var values = new GArray();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        int line = 0;
        foreach (string raw in lines)
        {
            line++;
            string name = raw.Trim();
            if (name.Length == 0 && _kind != 4) continue;
            if (!keys.TryGetValue(name, out string? id) || id == "")
            { Report($"第 {line} 行名称缺失、重名或未匹配。请核对后再预览。", Rose); return; }
            if (_kind == 4) { shelf.Obj("notes")[id] = lines[1]; break; }
            if (seen.Add(id)) values.Add(id);
        }
        if (_kind != 4)
        {
            if (values.Count == 0) { Report("请输入至少一个名称。", Gold); return; }
            shelf[field] = values;
        }
        Preview(Json.Stringify(shelf, "", false));
    }
}
