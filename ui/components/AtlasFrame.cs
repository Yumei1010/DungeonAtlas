using Godot;
using System;

namespace DungeonAtlas.UI;

// Persistent shell shared by every route. Only the three slot contents are rebuilt.
internal sealed class AtlasFrame
{
    private readonly MarginContainer _frame = new();
    private readonly Atlas _app;
    private readonly bool _android = OS.GetName() == "Android";
    private int _keyboard;
    public HBoxContainer Top { get; }
    public HBoxContainer Nav { get; }
    public Label Notice { get; }
    public ScrollContainer Scroller { get; }
    public VBoxContainer Body { get; }

    public AtlasFrame(Atlas app)
    {
        _app = app;
        var backdrop = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Texture = new GradientTexture2D
            {
                FillTo = Vector2.Down,
                Gradient = new Gradient
                {
                    Colors = [new Color("#20243b"), Bg, new Color("#141725")],
                    Offsets = [0, 0.33f, 1]
                }
            }
        };
        app.AddChild(backdrop);
        backdrop.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        app.AddChild(_frame);
        _frame.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        _frame.AddThemeConstantOverride("margin_left", 14);
        _frame.AddThemeConstantOverride("margin_right", 14);
        var shell = Col(_frame, 8);
        Top = Row(shell, 6);
        Notice = Lab(shell, "", 14, Gold);
        Scroller = new ScrollContainer
        {
            SizeFlagsVertical = Control.SizeFlags.ExpandFill, ScrollDeadzone = 8,
            HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled
        };
        shell.AddChild(Scroller);
        var scroll = Scroller.GetVScrollBar();
        scroll.CustomMinimumSize = new Vector2(8, 0);
        scroll.AddThemeStyleboxOverride("scroll", new StyleBoxEmpty { ContentMarginLeft = 4, ContentMarginRight = 4 });
        foreach (string state in new[] { "grabber", "grabber_highlight", "grabber_pressed" })
        {
            var thumb = Shape(state == "grabber" ? Edge : Brass, Bg, 1, 4, 4);
            thumb.SetBorderWidthAll(0);
            thumb.ExpandMarginLeft = -5;
            scroll.AddThemeStyleboxOverride(state, thumb);
        }
        Body = Flex(Col(Scroller, 8));
        Nav = Row(shell, 4);
        app.Resized += SafeLayout;
        SafeLayout();
    }

    private float ScreenScale => _app.Size.Y / Math.Max(1, DisplayServer.ScreenGetSize().Y);

    private void SafeLayout()
    {
        int top = 0, bottom = 0;
        if (_android)
        {
            var safe = DisplayServer.GetDisplaySafeArea();
            top = (int)(safe.Position.Y * ScreenScale);
            bottom = (int)(Math.Max(0, DisplayServer.ScreenGetSize().Y - safe.End.Y) * ScreenScale);
        }
        _frame.AddThemeConstantOverride("margin_top", top + 7);
        _frame.AddThemeConstantOverride("margin_bottom", Math.Max(_keyboard, bottom) + 9);
    }

    public void UpdateKeyboard()
    {
        if (!_android) return;
        ApplyKeyboardHeight(Mathf.RoundToInt(DisplayServer.VirtualKeyboardGetHeight() * ScreenScale));
    }

    internal void ApplyKeyboardHeight(int height)
    {
        if (height == _keyboard) return;
        _keyboard = height;
        Nav.Visible = height <= 0;
        SafeLayout();
        if (height > 0 && _app.GetViewport().GuiGetFocusOwner() is { } editor && Scroller.IsAncestorOf(editor))
            RevealEditor(editor, height);
    }

    // A single deferred call precedes the resized containers' final layout.
    private async void RevealEditor(Control editor, int expectedHeight)
    {
        var tree = _app.GetTree();
        for (int i = 0; i < 2; i++)
        {
            await _app.ToSignal(tree, SceneTree.SignalName.ProcessFrame);
            if (!GodotObject.IsInstanceValid(_app) || !_app.IsInsideTree() || _keyboard != expectedHeight ||
                !GodotObject.IsInstanceValid(editor) || !editor.IsInsideTree() || !editor.HasFocus()) return;
        }
        Scroller.EnsureControlVisible(editor);
    }

    public bool DismissKeyboard()
    {
        if (_keyboard <= 0) return false;
        DisplayServer.VirtualKeyboardHide();
        _app.GetViewport().GuiReleaseFocus();
        return true;
    }

    public void Clear()
    {
        _app.GetViewport().GuiReleaseFocus();
        if (_android) DisplayServer.VirtualKeyboardHide();
        Wipe(Top);
        Wipe(Body);
        Wipe(Nav);
        Scroller.ScrollVertical = 0;
    }
}
