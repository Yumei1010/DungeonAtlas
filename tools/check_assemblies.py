"""Check the actual Android payload. A signed archive may still lack managed code."""
from pathlib import Path
import json
import sys
from zipfile import ZipFile

BASE = "assets/.godot/mono/publish/arm64/"
with ZipFile(Path(sys.argv[1])) as archive:
    names = archive.namelist()
    for dll in ["DungeonAtlas", "GodotSharp", "GFramework.Core", "GFramework.Core.Abstractions",
                "GFramework.Gameplay.Common", "GFramework.Gameplay.Timing"]:
        key = BASE + dll + ".dll"
        if names.count(key) != 1 or not archive.read(key).startswith(b"MZ"):
            sys.exit("Missing or invalid assembly " + key)
    deps = json.loads(archive.read(BASE + "DungeonAtlas.deps.json"))
    if "GeWuYou.GFramework.Core/3.8.0" not in deps["libraries"]:
        sys.exit("Unexpected GFramework.Core version")
    image = archive.read(BASE + "DungeonAtlas.dll")
    for name in [b"AtlasBridge", b"AtlasCatalog", b"AtlasSearch", b"CombatCatalog", b"ReaderStore",
                 b"BossView", b"BossCombat", b"LootView", b"LootCatalog", b"TransferView", b"TransferFile", b"ReaderTransfer",
                 b"JournalView", b"JournalCatalog", b"ScoreView", b"RunScore", b"AtlasFrame", b"NavigationBar", b"EntryCards", b"HomeView", b"BrowseView",
                 b"FieldGuide", b"DetailView", b"GuideView", b"ReaderView", b"CombatView", b"CombatWidgets"]:
        if name not in image:
            sys.exit("Missing module " + name.decode())
    if b"transfer_selected" in image or b"get_tc_enemy" in image or b"simulate_keyboard" in image or b"res://ui/Atlas.cs" not in image:
        sys.exit("Release UI entry or debug adapter mismatch")
    if any(name.endswith((".gd", ".gdc", ".gd.remap")) for name in names):
        sys.exit("Unexpected GDScript in the runtime package")
    if not archive.read("lib/arm64-v8a/libmonosgen-2.0.so").startswith(b"\x7fELF"):
        sys.exit("Missing Mono runtime")
    if any(name.startswith(("assets/.github/", "assets/tests/", "assets/tools/")) or
           name.endswith((".p12", ".jks", ".keystore", ".gpg", ".pem")) for name in names):
        sys.exit("Unexpected private or development files")
    print("APK checked · C# UI · DungeonAtlas AtlasBridge · GodotSharp · GFramework.Core 3.8.0 · Mono ARM64")
