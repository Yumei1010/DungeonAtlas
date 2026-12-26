# DungeonAtlas · 地牢图鉴

**Android ARM64** · **应用 1.0.0** · **资料基准 v4.0.4** · **Godot 4.8**

[**手机下载最新 APK**](https://github.com/Yumei1010/DungeonAtlas/releases/latest/download/DungeonAtlas-arm64.apk) · [历史测试版](https://github.com/Yumei1010/DungeonAtlas/releases) · [自动构建](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/android.yml)

![地牢图鉴](images/library.webp)

这是一份《破碎的像素地牢》v4.0.4 的非官方中文资料库。用 Godot 4.8 正式版与 GDScript 编写。运行时只读取随包内容和本机笔记，点击源码链接时交给外部浏览器。包名为 io.github.yumei1010.dungeon.atlas，独立于游戏工程和游戏存档。

字体文件按原字节顺序存为 `fonts/noto.1.bin` 和 `fonts/noto.2.bin`。Godot 在本地将两段直接读入 FontFile，保留原字体全部字形。首次使用无需下载或手动合并。可用下列命令验证合并结果的 SHA-256。

~~~sh
cat fonts/noto.1.bin fonts/noto.2.bin | sha256sum
# e3cd2a65d3aab738c6aa9b1122928fa4595fc8c1bdffe9ccfffa8902a288b2fd
~~~

## 使用

- 安卓 ARM64 设备可直接点顶部的下载链接，打开 APK 安装。后续可用同一个链接覆盖更新。最低 API 24，目标 API 36，使用 OpenGL ES 兼容渲染。
- 首页可查物品、怪物、机制章节和四个工具。全局搜索支持中文、常用别名、英文类名及正文。物品页额外提供分类和阶级筛选。
- 打开长剑，调到 +3 后点「与其他武器对比」。长剑与符文之刃的上限在 +5 时均为 50，+6 时分别为 55 和 56。用同一等级检查两个成长曲线的交点。
- 怪物页可进入伤害试算。默认骷髅对 +3 链甲，普通物理攻击命中后，平均扣血 0.3087，完全抵消概率 85.3021%。骨片爆炸另算。试算仅列 +0、+1、+3、+6、+10、+15 档位。
- 收藏、最近记录和笔记写入 user://reader.json。安卓已关闭数据备份。卸载应用会删除本机数据。升级安装需使用相同包名和相同签名，后续自行构建请使用自己长期保管的签名。当前测试签名的私钥未随源码分发。

## 数据范围与结构

基准为 [上游 v4.0.4](https://github.com/00-Evan/shattered-pixel-dungeon/tree/2c0f83b57a248008c7db2c54f41c8f2a39c03475)。文内有关数值、原作实现和技巧的内容按此版本整理。

| 文件 | 条目与用法 |
| --- | --- |
| data/items.json | 344 项物品及装备效果，含类名、初始抽取牌数、价值、分解能量和源码位置 |
| data/numbers.json | 56 组装备数值、24 种常规怪物、20 层轮换、25 条固定配方和 690 组减伤试算 |
| data/guide.json | 14 章 74 节，另有 261 项物品的补充段落。html 字段保存 Godot BBCode，plain 用于检索，refs 保存物品键 |
| data/wiki-mobs.json | 常规怪物机制与实战建议，5 位首领的战斗攻略在第 13 章 |
| data/items-art.json 与 icons.json | 234 项常态图与 60 项识别符号，矩形按 x、y、宽、高排列 |
| data/monsters-art.json | 24 种怪物和 5 位首领，分别记录原图文件名与首帧矩形 |
| data/aliases.json | 别名补充，查找时会忽略空格、点、下划线和连字符 |

范围说明见机制手册第一章。48 项附魔、刻印和诅咒及 2 个特殊条目使用文字标记。外观随机的类别使用固定识别符号。物品名、牌组和配方规则以相应版本为准。区间中点适合先比较装备面板，试算关注已命中的普通物理攻击。特殊敌人、稀有变体和动态配方的覆盖范围以手册各节为准。

## 维护与测试

应用、数据、测试和安卓导出预设均由本仓库维护。游戏工程可以独立迭代。应用版本使用 v1.0.0 这类 Git 标签，资料版本记录在上游链接、图集出处和应用内「关于」页面。

| Linux 命令 | 用途 |
| --- | --- |
| `python3 tools/check_data.py` | Python 3 标准库检查条目、图块边界、引用、配方、装备成长和试算组合 |
| `bash tools/check.sh` | 运行数据检查、Godot 资源导入、页面和交互测试。需要 Godot 4.8 与 GNU coreutils，运行时自动隔离测试存档 |
| `bash tools/export_android.sh` | 使用已有签名环境导出 ARM64 安装包，并验证签名、对齐、包名、权限和内置数据 |

打包前请将 Android Build Tools 和 Godot 加入 PATH，安装 unzip，并按下文设置签名环境变量。产物为 `build/DungeonAtlas-arm64.apk` 与对应的 SHA-256 校验文件。明文密钥、口令和构建结果保留在版本库外。

维护时可从 main 建短期分支，修改后运行检查再合并。更新原版资料时，核对提交号与图集矩形，再核对物品名称、牌数、伤害区间和脚本中的对照用例。发新版前同步 project.godot 的 config/version、export_presets.cfg 的 version/name，递增 version/code，并在真机验证覆盖安装、中文输入和收藏保留情况。

## GitHub Actions

每次推送到 `main` 后，Android APK 工作流会自动构建。也可以在 [Actions](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/android.yml) 中选中 **Android APK**，点击 **Run workflow**，选择 `main` 手动运行。外部拉取请求不触发签名。

工作流先核验固定版本的引擎与导出模板，再运行数据、布局和交互测试，最后验证 APK 包名、签名证书、ARM64 架构、对齐和随包数据。版本码等于 1000 加工作流运行编号。首次发布的测试包版本码为 1，同签名升级可以保留本机收藏和笔记。

发布任务从构建产物单独下载并校验 SHA-256，只在构建提交仍是主分支最新提交时创建 GitHub Release。每版提供直接下载的 APK 及同名 .sha256 校验文件。Actions 中的构建产物另保留 14 天。下载入口指向最近一次成功发布的版本。

### 测试签名

仓库的 `.github/signing/android-test.gpg` 是按 [GitHub 加密文件方案](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets#storing-large-secrets) 生成的 AES-256 密文。独立随机口令保存在仓库的 Actions Secret `ATLAS_SIGNING_PASSPHRASE`，只传给主分支构建任务的签名步骤。缺少口令或证书指纹不一致会终止发布。排查失败时请避免输出解密内容。

- 签名证书 SHA-256 为 `6fa713c09f6dbda88166bbdd65d37a0969add4c4115e131f45c19df169de4bac`。
- 维护者应审查合入主分支的工作流与脚本。独立分叉请改用自有签名、对应指纹和独立包名。

## 工程与复现

在 Godot 项目管理器中导入本目录的 project.godot，等待首次资源导入完成后按 F6 运行 main.tscn，或用 F5 启动主场景。工程自带数据、字体、插图及全部应用脚本。根脚本 atlas.gd 负责页面路由、搜索、试算和个人记录。修改资料时注意保持 key 与原版类名相同。

构建环境使用 Godot 4.8.stable.official.6b1d9928d，配套 4.8.stable 标准导出模板、OpenJDK 17、Android SDK Platform 36、Build Tools 36.1.0、Platform Tools 和 Command-line Tools。先在编辑器设置 Android SDK、Java 路径与签名，再选择预设 Android ARM64。也可在工程根目录使用以下命令。发布签名需事先设置环境变量 GODOT_ANDROID_KEYSTORE_RELEASE_PATH、GODOT_ANDROID_KEYSTORE_RELEASE_USER 和 GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD。

~~~sh
godot --headless --import
godot --headless --export-release "Android ARM64" ../Atlas.apk
apksigner verify --verbose ../Atlas.apk
zipalign -c -P 16 4 ../Atlas.apk
aapt dump permissions ../Atlas.apk
~~~

Linux 下可用独立测试目录运行无头检查。先完成上方的导入，再按顺序执行。测试会读写自己的 user:// 记录。

~~~sh
export XDG_DATA_HOME="$(mktemp -d)"
godot --headless --fixed-fps 60 --script res://tests/check.gd
godot --headless --script res://tests/actions.gd
~~~

首个脚本按 390 × 844 视口检查页面布局、资源位置与数据。第二个脚本验证导航、检索、装备成长、收藏和笔记存储。这些检查在桌面无头引擎完成。安卓真机上仍需确认输入法、长列表滚动、系统返回手势和状态栏留白。

## 来源与许可

- 本资料库和应用代码按 GPL-3.0-or-later 发布，许可证原文见 LICENSE.txt。图鉴配套的书本启动图标和封面沿用本项目网页版本的自制素材。
- 原作 Shattered Pixel Dungeon © 2014–2026 Evan Debenham 与贡献者，基于 Pixel Dungeon © 2012–2015 Oleg Dolya（Watabou）。图集中使用原版静态图块。详细映射、文件路径与版权记录见 licenses/items.txt 和 licenses/monsters.txt。图鉴和上游为独立项目。
- Noto Sans CJK SC Regular © 2014–2021 Adobe，取自 Noto CJK 的 SC 字体面，按 SIL OFL 1.1 发布。数学符号补充字体 DejaVu Sans 的授权见 licenses/dejavu.txt。
- Godot Engine 按 MIT 许可发布。应用内「关于」中可查阅授权。引擎源码与标准模板可在 [Godot 4.8 源码](https://github.com/godotengine/godot/tree/4.8-stable) 与 [导出模板](https://github.com/godotengine/godot-builds/releases/tag/4.8-stable) 获取。
