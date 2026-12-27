# DungeonAtlas · 地牢图鉴

**Android ARM64** · **1.1.0 预览 8** · **资料基准 v4.0.4** · **Godot 4.8 .NET**

[**正式版下载**](https://github.com/Yumei1010/DungeonAtlas/releases/latest/download/DungeonAtlas-arm64.apk) · [历史测试版](https://github.com/Yumei1010/DungeonAtlas/releases) · [自动构建](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/android.yml)

[预览版构建](https://github.com/Yumei1010/DungeonAtlas/actions/workflows/preview.yml) · 打开最新的成功记录，在 Artifacts 中下载 DungeonAtlas-Preview-arm64，解压后安装 APK。

「地牢图鉴·战斗篇」使用独立包名 `io.github.yumei1010.dungeon.atlas.battles`。它可与正式版及前七批预览版并存。收藏、笔记、徽章和日志进度保存在各自的应用目录内。每次预览构建采用临时签名，同一包名的不同批次需要先导出备份并核对内容，再卸载相同包名的旧批次。正式版的签名流程保持独立。

![地牢图鉴](images/library.webp)

这是一份《破碎的像素地牢》v4.0.4 的非官方中文资料库。核心查询和存储使用 C#、.NET 10 和 GFramework.Core 3.8.0。运行时界面使用 C# 组合 Godot 原生控件。GDScript 仅用于独立回归测试。运行时只读取随包内容和本机笔记，点击源码链接时交给外部浏览器。正式版包名为 io.github.yumei1010.dungeon.atlas，独立于游戏工程和游戏存档。

字体文件按原字节顺序存为 `fonts/noto.1.bin` 和 `fonts/noto.2.bin`。Godot 在本地将两段直接读入 FontFile，保留原字体全部字形。首次使用无需下载或手动合并。可用下列命令验证合并结果的 SHA-256。

~~~sh
cat fonts/noto.1.bin fonts/noto.2.bin | sha256sum
# e3cd2a65d3aab738c6aa9b1122928fa4595fc8c1bdffe9ccfffa8902a288b2fd
~~~

## 战斗篇速览

- **特殊掉落**　从「怪物 → 特殊掉落」按来源、生物分类和名称查找。87 项分别列出普通掉落、特殊掉落、任务奖励和无战利品。查看蚀化史莱姆时，粘咕球和二阶武器各有自己的判定。查看「神秘的肉」时，可从「特殊掉落来源」反查对应生物。全局搜索也会提示匹配的掉落规则。
- **首领战数值**　从怪物页、实用工具、首领攻略或对应计分页进入。切换常规和绝命头目，选择阶段、招式与护甲，查看命中后的平均扣血、完全抵消与至少扣 10 点的概率。反向试算时调整首领当前生命、减伤前的伤害，查看阶段锁血与延迟伤害。免伤期间另列能量塔与护盾规则。
- **计算口径**　示例中的伤害以单次命中为前提。按原作两次均匀随机数的平均值估算整数分布，默认英雄力量达标。命中率、额外护盾、武器格挡、抗性和持续伤害等另计。一般战利品按基础概率展示，额外判定、外部增益和限定次数详见各项说明。

### 书架迁移

1. 在「收藏 → 书架迁移」选择「保存文件」。备份包含收藏、最近访问、笔记、已获徽章、徽章分项、日志和故事页。JSON 含笔记明文，请选用私人的目录，并保留旧应用至核对完成。
2. 在目标版本选择「选择文件」，打开导出的文件或已有的旧版 reader.json。也可在旧版复制备份后，在目标版本选择「从剪贴板读取」。文件上限为 4 MiB，剪贴板导出上限为 128 KiB。
3. 核对新增数量和笔记差异后点「确认合并」。两份进度取并集，同一条目的不同笔记按段落保留，最近记录按本机优先保留 40 项。预览和取消阶段均保留原书架。写入失败时继续使用原记录。
4. 前七批独立预览应用各有私有目录，缺少导出入口。若手头没有可访问的 reader.json，使用「旧版补录」，对照旧应用按名称或 ID 分行录入收藏、徽章、日志或故事页。单条笔记首行填写条目名称，下面粘贴正文。职业和专精分项在徽章详情手动勾选。

手动验证时，可在两个版本的「长剑」写不同的笔记，先导出并预览，再取消一次。确认原内容保持完整后重新合并，重启核对两段笔记，并检查再次导入时的去重结果。文件选择器由系统提供，Android 通过 Godot FileAccess 处理授权的文档 URI。

## 攻略篇速览

- **冲分**　首页点「得分试算 → 六挑战示例」，五项基础分共 105,000，带护符返回地表时得 997,500 分。把任务分从 8,000 改为 8,264，总分就达到 1,000,008。可切换五档徽章目标，查看差额和保持当前基础分、结局时所需的最少挑战数。点「明细估算」可以分别填等级、深度、财富、各层遗漏房数及五场首领和四条任务的净分。两种输入独立，点「将明细填入小计」才会覆盖小计。试算仅保留在当前导航记录内。
- **日志查漏**　按游戏日志勾选 33 类 508 项，选择「未发现」查看剩余项目。每项名称可点开图鉴详情或相关手册。调查员按 40、80、160、320 和全收集计数。百武精通统计八类装备，跳过附魔和刻印。王牌猎人要求 15 种稀有敌人中发现 10 种。三个目标都与手动徽章标记独立。
- **故事页**　日志查漏页面和机制页均可进入。区域介绍与五组手记共 36 页，按已读状态另行勾选。可从「泯然众人」进入终幕收集指引。攻略提供页名、条件和线索，故事正文留在游戏里阅读。
- **植物与任务**　打开植物图鉴的「守望者速查」，逐项比较普通触发和守望者效果。点任务攻略按区域查分支、奖励和容易错过的条件，例如「重铸」「宝库评分」。任务计分入口通往四条任务各自的结算规则。
- **环境与精英**　在机制页查看气体扩散、电场、烟幕、井水和蛛网。精英强敌页面可直达六种词缀，巨型精英按实际代码采用 0.25 倍承伤并向上取整。

## 使用

- 正式版用户可直接点顶部的正式版链接，打开 APK 安装。后续可用同一个链接覆盖更新。最低 API 24，目标 API 36，使用 OpenGL ES 兼容渲染。
- 首页可查物品、怪物和机制章节，也能直接打开植物图鉴、任务攻略、得分试算和日志查漏。全局搜索支持中文、常用别名、英文类名及正文。物品页额外提供分类和阶级筛选。
- 首页点「英雄职业」看六位英雄的立绘，点头像可以直达该职业。开局页把携带装备与已鉴定物品分开列出。点「专精」「天赋」「护甲技」可切换分支。试试「战士 → 天赋 → 丰盛一餐」，对照 +1、+2 的回复值。返回后可接着看同一分支。
- 天赋索引可以同时筛选职业与阶层。职业筛选含通用分支。「阴勇能量」和「英勇能量」共用笔记与收藏。打开机制页可以查挑战、特殊生物、陷阱、地形与动态炼金。点击物品页的「相关专题」可以反查对应条目。
- 在「状态效果」中切换「按图标找」和「状态列表」，再按增益、减益、中性筛选。试试搜 Burning，查看持续时间、灭火与飘浮的关系，再跳到对应陷阱。部分效果在游戏中随剩余时间或层数变色，图鉴对这些效果展示基础图。
- 在「房间图鉴」点五个场景入口，可以查各区的房间预算与事件。也可筛选隐藏房间、任务房间或搜索 CrystalChoiceRoom，查看水晶门内两侧的物品以及配套钥匙。房间展示与机制相关的图标，区域图采用原版场景插画。单局布局由原作随机生成。
- 点首页或机制页的「徽章图鉴」，可按青铜、白银、黄金、铂金和钻石筛选，切换图标或列表，再和「未获得」「已获得」组合查找。搜「解锁法师」或 `UNLOCK_MAGE`，可以查到解锁条件，点进升级卷轴或法师后也可反查徽章。
- 在「千面手」和「全能宗师」中分别记录六个职业的完成情况。「万事通」按十二个专精记录击败 DM-300 的进度。「另类死亡爱好者」根据九枚死因徽章的标记汇总。整枚徽章由你手动标记，撤销后仍保留分项记录、收藏和笔记。所有进度都与游戏存档独立。
- 打开长剑，调到 +3 后点「与其他武器对比」。长剑与符文之刃的上限在 +5 时均为 50，+6 时分别为 55 和 56。用同一等级检查两个成长曲线的交点。
- 怪物页可进入伤害试算。默认骷髅对 +3 链甲，普通物理攻击命中后，平均扣血 0.3087，完全抵消概率 85.3021%。骨片爆炸另算。试算仅列 +0、+1、+3、+6、+10、+15 档位。
- 收藏、最近记录、笔记、徽章、日志和故事页进度写入 `user://reader.json`。旧书架可直接读取，首次标记时才会添加 `badges`、`badgeSteps` 或 `journalSeen` 字段。安卓已关闭数据备份。卸载应用会删除本机数据。升级安装需使用相同包名和相同签名，后续自行构建请使用自己长期保管的签名。当前测试签名的私钥未随源码分发。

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
| data/plants.json | 16 种植物和 4 篇种植、触发、喂养与飞镖专题，含守望者对照 |
| data/quests.json | 24 篇任务攻略，覆盖幽灵、杖匠、铁匠、小恶魔和鼠王 |
| data/scoring.json | 18 篇计分资料，含五场首领、四条任务、漏房判定、结局、挑战和百万分门槛 |
| data/hazards.json | 23 篇环境效果与规则，覆盖 actors/blobs 下全部文件，含通用类、抽象类和旧预警 |
| data/effects.json | 14 个额外状态类和 6 种精英词缀，含内部规则与追踪器，和可见状态图标分栏 |
| data/lore.json | 6 篇故事页收集指引，含独立的 36 页阅读清单 |
| data/journal.json | 171 项装备、164 项消耗品、150 项生物与环境、23 张指南页。508 项都跳往现有资料，单独计进度 |
| data/loot.json | 87 个生物的掉落和奖励条件。products 仅收录具体物品，辅助道具和攻略放在 links 中 |
| data/bosses.json | 5 位首领、两种模式，常规 19 个阶段状态，绝命头目 21 个 |
| data/aliases.json | 别名补充，查找时会忽略空格、点、下划线和连字符 |

范围说明见机制手册第一章。48 项附魔、刻印和诅咒及 2 个特殊条目使用共用的分类图标。药瓶、卷轴与戒指的彩色外观只用于首页分类，具体条目仍使用原版识别符号。物品名、牌组和配方规则以相应版本为准。区间中点适合先比较装备面板，常规怪物试算关注已命中的普通物理攻击。全局索引收录 1,367 个条目。特殊生物以收录清单为准，部分变体在游戏中通过着色区分，这里使用共用的静态原图。

### 覆盖核对与后续工作

- 调查员清单从原作 `Catalog`、`Bestiary` 和非背景 `Document` 生成。与图鉴的 344 个物品条目对照，335 个计入物品日志，另外 9 项包括书页类、背包和旧装备等。天狗飞镖与豺狼落石共用基础陷阱的日志记录。背景故事独立追踪。清单条数和全局可搜索条数分别统计。
- 普通怪物仍按 24 个面板与既有强化档位执行试算，首领试算支持普通护甲 +0 到 +20。掉落来源只列明确的物品和奖励，整类随机池的生成方式写在掉落详情中。战斗页与原条目关联，沿用已有收藏和笔记标识。
- 版本复查时对照 `journal/Bestiary.java`、`journal/Catalog.java`、`journal/Document.java`、`Badges.validateCatalogBadges` 与 `Rankings.calculateScore`。文内给出的门槛和行为均以 v4.0.4 为准。

## 架构与复测

一个场景对应一个 GFramework 宿主。核心服务独立于 Godot，场景退出时释放。数据读取与本机记录使用应用私有目录。运行时无需网络。

书架导出与合并使用 ReaderTransfer。文件读写与回读校验使用 TransferFile。确认时重新校验内容并交给 ReaderStore 原子写入，成功后才替换内存记录。备份格式标识为 `DungeonAtlas/reader`，版本号为 1，reader 字段沿用本机记录格式。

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

`core/RunScore.cs` 保留计分倍率的单精度计算和最终截尾次序。`catalog/JournalCatalog.cs` 区分日志标识与跳转目标。`ScoreView` 和 `JournalView` 各自管理输入与显示。`FieldGuide.Stories.cs` 复用书架写入机制，使用单独的故事页键。测试覆盖三种结局和十档挑战的组合、百万分临界值、分项上限、跨页输入、键盘改变视口、查漏筛选、损坏恢复与完整清单重载。

页面切换会销毁旧控件。输入回调按当前控件实例判断有效性，滚动和焦点恢复检查页面版本。笔记编辑器按原始条目 ID 记录草稿，切页、暂停或关闭时立即读取文本，避免遗漏尚未触发变更信号的输入。

### 开发与构建

Linux 下准备 Godot 4.8 .NET、.NET SDK 10、Python 3 和 GNU coreutils。将 .NET 版引擎以 godot 命令加入 PATH。首次构建从 NuGet 还原依赖。在项目根目录运行以下命令。

~~~sh
dotnet build DungeonAtlas.csproj
bash tools/check.sh
godot --path .
~~~

自动化测试使用独立临时目录。战斗与迁移测试覆盖 87 个生物的详情页和来源筛选、40 个首领阶段状态、导出回读、旧版补录、重启、冲突去重、非法输入与外部修改保护。数据检查后执行 1,413 组搜索排序、1,818 项卡片与配方检查、1,185 档装备成长、1,050 组武器对比、690 组试算、原有布局与交互检查，以及跨进程存档读写和 23 项异常恢复检查。另行检查 925 项扩展资料的名称与键名的全局检索结果。搜索快照中 1,088 组来自旧版，325 组来自仅增加空阶级判断的参考版本。战斗快照从原版 1.0.0 的实际控件采集。

界面测试另核对 1,483 个页面状态的阅读顺序、控件内容、可见性、可用性、按钮归属、数值与选择项，执行 201 项通用交互、471 项专题交互和 9 项笔记、焦点及延迟回调检查。界面内容基准覆盖原有 505 个状态、925 个扩展条目和 53 个专题目录与分支状态。另设徽章交互、跨局清单和存档测试，覆盖筛选组合、原图切片、切页时的旧控件、独立勾选、重启、首次保存失败和备份恢复。测试目录与应用分离。APK 验证会检查主场景入口与各页面类型，发现 GDScript 或调试专用接口时中止导出。

复核 v4.0.4 时，将 SPD 指向上游固定提交的本地仓库根目录。可运行以下命令检查英雄数据、源码路径与行号。

~~~sh
python3 tools/build_heroes.py "$SPD" --check
python3 tools/build_buffs.py "$SPD" --check
python3 tools/build_badges.py "$SPD" --check
for topic in plants quests scoring hazards effects lore journal loot bosses; do
    python3 "tools/build_$topic.py" "$SPD" --check
done
python3 tools/check_field.py "$SPD/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon"
~~~

重新生成资料时，先运行 `python3 tools/build_heroes.py "$SPD"` 和 `python3 tools/build_world.py "$SPD/core/src/main"`，运行 `python3 tools/build_badges.py "$SPD"` 生成徽章，再执行 `python3 tools/build_field_art.py` 并审阅差异。状态效果用 `python3 tools/build_buffs.py "$SPD"`，房间用 `python3 tools/build_rooms.py "$SPD/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon"`。区域专题、特殊生物、挑战和部分备注需随上游修改手工核对。

本机导出 Android 需安装 4.8 配套的 .NET 模板、JDK 17、Android SDK Platform 36 和 Build Tools 36.1.0。在编辑器配置 SDK 和 JDK 路径。将 keytool、aapt、apksigner、zipalign、openssl、sha256sum 和 unzip 加入 PATH。

~~~sh
bash tools/export_android.sh preview
~~~

预览版位于 build/DungeonAtlas-Preview-arm64.apk。导出脚本会检查包名、签名、对齐、权限、数据与 C# 程序集。真机仍需检查启动、中文键盘、系统返回、长列表滚动和后台恢复。

## GitHub Actions

运行检查后可用 `bash tools/gallery.sh --layout-only` 验证窄屏布局。安装 Xvfb、xauth、Mesa 后执行 `bash tools/gallery.sh`，由 Godot 渲染 390×844 和 360×800 各 66 张页面截图，保存在 `build/gallery`。书架、徽章、试算和日志进度使用隔离的示例记录。预览构建会另附 `DungeonAtlas-Gallery` 截图集。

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
