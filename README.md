# DungeonAtlas · 地牢图鉴

**Android ARM64** · **1.1.0 预览 6** · **资料基准 v4.0.4** · **Godot 4.8 .NET**

[**正式版下载**](https://github.com/Yumei1010/DungeonAtlas/releases/latest/download/DungeonAtlas-arm64.apk) · [历史测试版](https://github.com/Yumei1010/DungeonAtlas/releases) · [自动构建](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/android.yml)

[预览版构建](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/preview.yml) · 打开最新的成功记录，在 Artifacts 中下载 DungeonAtlas-Preview-arm64，解压后安装 APK。

「地牢图鉴·徽章篇」使用独立包名 `io.github.yumei1010.dungeon.atlas.badges`。它可与正式版及前五批预览版并存。收藏、笔记和徽章进度保存在各自的应用目录内。每次预览构建采用临时签名，同一包名的不同批次需要先另存重要笔记，再卸载相同包名的旧批次。正式版的签名流程保持独立。

![地牢图鉴](images/library.webp)

这是一份《破碎的像素地牢》v4.0.4 的非官方中文资料库。核心查询和存储使用 C#、.NET 10 和 GFramework.Core 3.8.0。运行时界面使用 C# 组合 Godot 原生控件。GDScript 仅用于独立回归测试。运行时只读取随包内容和本机笔记，点击源码链接时交给外部浏览器。正式版包名为 io.github.yumei1010.dungeon.atlas，独立于游戏工程和游戏存档。

字体文件按原字节顺序存为 `fonts/noto.1.bin` 和 `fonts/noto.2.bin`。Godot 在本地将两段直接读入 FontFile，保留原字体全部字形。首次使用无需下载或手动合并。可用下列命令验证合并结果的 SHA-256。

~~~sh
cat fonts/noto.1.bin fonts/noto.2.bin | sha256sum
# e3cd2a65d3aab738c6aa9b1122928fa4595fc8c1bdffe9ccfffa8902a288b2fd
~~~

## 使用

- 正式版用户可直接点顶部的正式版链接，打开 APK 安装。后续可用同一个链接覆盖更新。最低 API 24，目标 API 36，使用 OpenGL ES 兼容渲染。
- 首页可查物品、怪物、机制章节和四个工具。全局搜索支持中文、常用别名、英文类名及正文。物品页额外提供分类和阶级筛选。
- 首页点「英雄职业」看六位英雄的立绘，点头像可以直达该职业。开局页把携带装备与已鉴定物品分开列出。点「专精」「天赋」「护甲技」可切换分支。试试「战士 → 天赋 → 丰盛一餐」，对照 +1、+2 的回复值。返回后可接着看同一分支。
- 天赋索引可以同时筛选职业与阶层。职业筛选含通用分支。「阴勇能量」和「英勇能量」共用笔记与收藏。打开机制页可以查挑战、特殊生物、陷阱、地形与动态炼金。点击物品页的「相关专题」可以反查对应条目。
- 在「状态效果」中切换「按图标找」和「状态列表」，再按增益、减益、中性筛选。试试搜 Burning，查看持续时间、灭火与飘浮的关系，再跳到对应陷阱。部分效果在游戏中随剩余时间或层数变色，图鉴对这些效果展示基础图。
- 在「房间图鉴」点五个场景入口，可以查各区的房间预算与事件。也可筛选隐藏房间、任务房间或搜索 CrystalChoiceRoom，查看水晶门内两侧的物品以及配套钥匙。房间展示与机制相关的图标，区域图采用原版场景插画。单局布局由原作随机生成。
- 点首页或机制页的「徽章图鉴」，可按青铜、白银、黄金、铂金和钻石筛选，切换图标或列表，再和「未获得」「已获得」组合查找。搜「解锁法师」或 `UNLOCK_MAGE`，可以查到解锁条件，点进升级卷轴或法师后也可反查徽章。
- 在「千面手」和「全能宗师」中分别记录六个职业的完成情况。「万事通」按十二个专精记录击败 DM-300 的进度。「另类死亡爱好者」根据九枚死因徽章的标记汇总。整枚徽章由你手动标记，撤销后仍保留分项记录、收藏和笔记。所有进度都与游戏存档独立。
- 打开长剑，调到 +3 后点「与其他武器对比」。长剑与符文之刃的上限在 +5 时均为 50，+6 时分别为 55 和 56。用同一等级检查两个成长曲线的交点。
- 怪物页可进入伤害试算。默认骷髅对 +3 链甲，普通物理攻击命中后，平均扣血 0.3087，完全抵消概率 85.3021%。骨片爆炸另算。试算仅列 +0、+1、+3、+6、+10、+15 档位。
- 收藏、最近记录、笔记和徽章进度写入 `user://reader.json`。旧书架可直接读取，首次标记时才会添加 `badges` 或 `badgeSteps` 字段。安卓已关闭数据备份。卸载应用会删除本机数据。升级安装需使用相同包名和相同签名，后续自行构建请使用自己长期保管的签名。当前测试签名的私钥未随源码分发。

## 数据范围与结构

基准为 [上游 v4.0.4](https://github.com/00-Evan/shattered-pixel-dungeon/tree/2c0f83b57a248008c7db2c54f41c8f2a39c03475)。文内有关数值、原作实现和技巧的内容按此版本整理。

| 文件 | 条目与用法 |
| --- | --- |
| data/categories.json | 分类、区域与首领映射，由应用和校验程序共享 |
| data/items.json | 344 项物品及装备效果，含类名、初始抽取牌数、价值、分解能量和源码位置 |
| data/numbers.json | 56 组装备数值、24 种常规怪物、20 层轮换、25 条固定配方和 690 组减伤试算 |
| data/guide.json | 14 章 74 节，另有 261 项物品的补充段落。html 字段保存 Godot BBCode，plain 用于检索，refs 保存物品键 |
| data/wiki-mobs.json | 常规怪物机制与实战建议，5 位首领的战斗攻略在第 13 章 |
| data/items-art.json 与 icons.json | 234 项常态图与 60 项识别符号，矩形按 x、y、宽、高排列 |
| data/monsters-art.json | 24 种怪物和 5 位首领，分别记录原图文件名与首帧矩形 |
| data/heroes.json | 6 位英雄、12 个专精、19 项护甲技能（含通用鼠化术）、160 项天赋与 484 条逐级效果 |
| data/challenges.json | 9 项挑战，附生效条件、应对建议与源码位置 |
| data/encounters.json、encounter-art.json | 87 项特殊生物，含稀有变体、任务角色、召唤物及首领随从等。85 项采用精灵切片，两种镜像采用卷轴图标 |
| data/world.json | 33 种陷阱、40 个地形编号。含部分内部状态和静态示意图 |
| data/alchemy.json | 14 条动态规则和 70 组具体转化。连同 25 条固定配方，对应原版注册的 39 条规则 |
| data/field-art.json | 头像、职业标识、天赋图标、挑战标识、地形与陷阱在原图中的区域 |
| data/buffs.json | 75 个状态效果，含 40 个增益、26 个减益、9 个中性状态。28 项沿用原版固定 RGB 配色 |
| data/rooms.json | 对照原版 levels/rooms 下 172 个 Java 文件，含 11 个抽象规则类。记录布局、可核对的生成条件、配套物品和关联房间 |
| data/room-guides.json | 19 篇区域和事件专题，含五大区域、特殊房与隐藏房轮换、矿井、宝库和血巢 |
| data/badges.json | 98 枚可见徽章，含 81 枚单局、9 枚跨局、8 枚日志徽章。记录解锁条件、原版代码位置、系列及关联条目，另有 24 个职业和专精勾选项 |
| data/aliases.json | 别名补充，查找时会忽略空格、点、下划线和连字符 |

范围说明见机制手册第一章。48 项附魔、刻印和诅咒及 2 个特殊条目使用共用的分类图标。药瓶、卷轴与戒指的彩色外观只用于首页分类，具体条目仍使用原版识别符号。物品名、牌组和配方规则以相应版本为准。区间中点适合先比较装备面板，试算关注已命中的普通物理攻击。全局索引收录 1,256 个条目。特殊生物以收录清单为准，部分变体在游戏中通过着色区分，这里使用共用的静态原图。

## 架构与复测

一个场景对应一个 GFramework 宿主。核心服务独立于 Godot，场景退出时释放。数据读取与本机记录使用应用私有目录。运行时无需网络。

| 目录 | 职责 |
| --- | --- |
| core | AtlasArchitecture 注册各模块，AtlasBridge 连接 UI 与 C# |
| catalog、search | 从离线资料建立卡片、别名、分类和配方索引，按完全匹配、名称或别名包含、正文包含的顺序返回结果 |
| combat | 56 组装备成长、武器对比、护甲试算表查询。灵能弓按英雄等级处理，缺少的试算档位向下取值 |
| reader | 兼容 reader.json，原子保存和上一版备份。损坏时尝试备份恢复，双份异常时保护原件并显示只读提示 |
| main.tscn、ui/Atlas.cs | 主场景挂载 C# 脚本，管理页面路由、返回栈、滚动位置和前后台事件 |
| ui/AtlasData.cs、ui/UiTypes.cs | 准备页面数据和中文字体，缓存图集区域，统一 Godot 字段取值 |
| ui/components | 共享控件样式、导航栏、列表卡片、移动端安全区域、键盘避让和笔记保存 |
| ui/pages | 首页、检索、条目详情、机制章节、书架及装备工具。装备成长、对比与护甲试算各自维护 |
| tests | 旧版行为对照、控件操作及读写恢复。Atlas.TestAccess.cs 只参与 Debug 构建 |

复查物品筛选时可选择全部分类。T1 到 T5 应分别显示 11、11、10、11、11 项。无阶级物品的原始空字符串会转换成 0。材料按完整名称关联，蜂蜜罐和破碎蜂蜜罐各自独立。

### 界面组件

新增页面时，在 `ui/pages` 创建一个继承 `AtlasView` 的组件，使用 `Body` 放置控件，通过 `Go` 和 `Change` 更新导航状态。随后在 `NavigationBar` 登记标题，在 `Atlas.Repaint` 增加路由。通用布局、按钮及下拉框在 `Widgets` 中复用，列表卡片由 `EntryCards` 负责。

像素主题复用已有物品和怪物图集。`data/topic-icons.json` 将 74 节手册分别映射至对应的原版图块。`AtlasArt` 管理首页分类插图、章节徽记、原版图块与九宫格边框。页面装饰与资料索引分开，`AtlasData.Art` 在 323 个原有映射基础上载入新增图集。`FieldGuide` 负责专题目录与联查，`FieldGuide.Heroes.cs` 负责立绘、职业分支和天赋网格。`FieldGuide.Exploration.cs` 负责状态图标、区域入口与楼层联查。`FieldGuide.Badges.cs` 负责徽章网格、筛选、进度条和跨局清单。

页面切换会销毁旧控件。输入回调按当前控件实例判断有效性，滚动和焦点恢复检查页面版本。笔记编辑器按原始条目 ID 记录草稿，切页、暂停或关闭时立即读取文本，避免遗漏尚未触发变更信号的输入。

### 开发与构建

Linux 下准备 Godot 4.8 .NET、.NET SDK 10、Python 3 和 GNU coreutils。将 .NET 版引擎以 godot 命令加入 PATH。首次构建从 NuGet 还原依赖。在项目根目录运行以下命令。

~~~sh
dotnet build DungeonAtlas.csproj
bash tools/check.sh
godot --path .
~~~

自动化测试使用独立临时目录。数据检查后执行 1,413 组搜索排序、1,609 项卡片与配方检查、1,185 档装备成长、1,050 组武器对比、690 组试算、原有布局与交互检查，以及跨进程存档读写和 23 项异常恢复检查。另行检查 814 项扩展资料的名称与键名的全局检索结果。搜索快照中 1,088 组来自旧版，325 组来自仅增加空阶级判断的参考版本。战斗快照从原版 1.0.0 的实际控件采集。

界面测试另核对 1,366 个页面状态的阅读顺序、控件内容、可见性、可用性、按钮归属、数值与选择项，执行 201 项通用交互、470 项专题交互和 9 项笔记、焦点及延迟回调检查。界面内容基准覆盖原有 505 个状态、814 个扩展条目和 47 个专题目录与分支状态。另设徽章交互、跨局清单和存档测试，覆盖筛选组合、原图切片、切页时的旧控件、独立勾选、重启、首次保存失败和备份恢复。测试目录与应用分离。APK 验证会检查主场景入口与各页面类型，发现 GDScript 或调试专用接口时中止导出。

复核 v4.0.4 时，将 SPD 指向上游固定提交的本地仓库根目录。可运行以下命令检查英雄数据、源码路径与行号。

~~~sh
python3 tools/build_heroes.py "$SPD" --check
python3 tools/build_buffs.py "$SPD" --check
python3 tools/build_badges.py "$SPD" --check
python3 tools/check_field.py "$SPD/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon"
~~~

重新生成资料时，先运行 `python3 tools/build_heroes.py "$SPD"` 和 `python3 tools/build_world.py "$SPD/core/src/main"`，运行 `python3 tools/build_badges.py "$SPD"` 生成徽章，再执行 `python3 tools/build_field_art.py` 并审阅差异。状态效果用 `python3 tools/build_buffs.py "$SPD"`，房间用 `python3 tools/build_rooms.py "$SPD/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon"`。区域专题、特殊生物、挑战和部分备注需随上游修改手工核对。

本机导出 Android 需安装 4.8 配套的 .NET 模板、JDK 17、Android SDK Platform 36 和 Build Tools 36.1.0。在编辑器配置 SDK 和 JDK 路径。将 keytool、aapt、apksigner、zipalign、openssl、sha256sum 和 unzip 加入 PATH。

~~~sh
bash tools/export_android.sh preview
~~~

预览版位于 build/DungeonAtlas-Preview-arm64.apk。导出脚本会检查包名、签名、对齐、权限、数据与 C# 程序集。真机仍需检查启动、中文键盘、系统返回、长列表滚动和后台恢复。

## GitHub Actions

运行检查后可用 `bash tools/gallery.sh --layout-only` 验证窄屏布局。安装 Xvfb、xauth、Mesa 后执行 `bash tools/gallery.sh`，由 Godot 渲染 390×844 和 360×800 各 36 张页面截图，保存在 `build/gallery`。书架和徽章进度使用隔离的示例记录。预览构建会另附 `DungeonAtlas-Gallery` 截图集。

推送到 `codex/atlas-dotnet` 会触发预览构建。任务只读仓库、使用临时签名，保留 14 天构建产物。正式签名和 Releases 发布仍由主分支单独执行。

每次推送到 `main` 后，Android APK 工作流会自动构建。也可以在 [Actions](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/android.yml) 中选中 **Android APK**，点击 **Run workflow**，选择 `main` 手动运行。外部拉取请求不触发签名。

工作流先核验固定版本的引擎与导出模板，再运行数据、布局和交互测试，最后验证 APK 包名、签名证书、ARM64 架构、对齐和随包数据。版本码等于 1000 加工作流运行编号。首次发布的测试包版本码为 1，同签名升级可以保留本机收藏和笔记。

发布任务从构建产物单独下载并校验 SHA-256，只在构建提交仍是主分支最新提交时创建 GitHub Release。每版提供直接下载的 APK 及同名 .sha256 校验文件。Actions 中的构建产物另保留 14 天。下载入口指向最近一次成功发布的版本。

### 测试签名

仓库的 `.github/signing/android-test.gpg` 是按 [GitHub 加密文件方案](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets#storing-large-secrets) 生成的 AES-256 密文。独立随机口令保存在仓库的 Actions Secret `ATLAS_SIGNING_PASSPHRASE`，只传给主分支构建任务的签名步骤。缺少口令或证书指纹不一致会终止发布。排查失败时请避免输出解密内容。

- 签名证书 SHA-256 为 `6fa713c09f6dbda88166bbdd65d37a0969add4c4115e131f45c19df169de4bac`。
- 维护者应审查合入主分支的工作流与脚本。独立分叉请改用自有签名、对应指纹和独立包名。

## 来源与许可

- 本资料库和应用代码按 GPL-3.0-or-later 发布，许可证原文见 LICENSE.txt。图鉴配套的书本启动图标和封面沿用本项目网页版本的自制素材。
- 原作 Shattered Pixel Dungeon © 2014–2026 Evan Debenham 与贡献者，基于 Pixel Dungeon © 2012–2015 Oleg Dolya（Watabou）。图集中使用原版静态图块。详细映射、文件路径与版权记录见 licenses/items.txt、licenses/monsters.txt、licenses/field.txt 和 licenses/badges.txt。图鉴和上游为独立项目。
- Noto Sans CJK SC Regular © 2014–2021 Adobe，取自 Noto CJK 的 SC 字体面，按 SIL OFL 1.1 发布。数学符号补充字体 DejaVu Sans 的授权见 licenses/dejavu.txt。
- Godot Engine 按 MIT 许可发布。应用内「关于」中可查阅授权。引擎源码与 .NET 模板可在 [Godot 4.8 源码](https://github.com/godotengine/godot/tree/4.8-stable) 与 [导出模板](https://github.com/godotengine/godot-builds/releases/tag/4.8-stable) 获取。

- [GFramework.Core 3.8.0](https://github.com/GeWuYou/GFramework/tree/f6e09d8f32ca3f49f4a861139885f8f1276e2a6b) 的 Apache 2.0 许可见 licenses/gframework.txt。
- .NET 运行时和 Microsoft.Extensions 的 MIT 许可及第三方声明见 licenses/dotnet.txt、licenses/dotnet-notices.txt。
