"""Build offline room records with v4.0.4 Java classes and the existing atlas.

Usage: python3 tools/build_rooms.py ../p1/java
The class directory and generation tables are validated on every rebuild.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys


DATA = Path(__file__).resolve().parents[1] / "data"
if len(sys.argv) != 2:
    sys.exit(__doc__)
JAVA = Path(sys.argv[1])
ROOMS = JAVA / "levels/rooms"


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


# Each entry pairs a Chinese layout guide with curated, clickable points of reference.
# The first reference provides the illustration if the room has no unique sprite.
NOTES = """
Room 房间连接与布局 terrain/DOOR terrain/WALL room/StandardRoom room/SpecialRoom room/SecretRoom room/ConnectionRoom
地图先安排矩形房间的邻接关系，再为相连的房间选门。房间的边界、门内落点与后续地形绘制共同决定可以通行的路线。
StandardRoom 普通房间抽取 terrain/EMPTY room/EntranceRoom room/ExitRoom
常规、大型、巨型三个尺寸档的边长范围分别为4～10、10～14、14～18，默认占用1、2、3份房间预算。常规生成时，连接权重取房间份数的平方，入口的刷怪权重固定为1。
PatchRoom 斑块布局规则 terrain/WALL room/CaveRoom room/ChasmRoom room/RegionDecoPatchRoom
先生成一块不规则的地形分布，再让具体房型选择覆盖材质。对比洞窟、裂谷与装饰斑块，可以看到相同的分布方式如何改变通行路线。
StandardBridgeRoom 架桥布局规则 terrain/EMPTY_SP room/WaterBridgeRoom room/ChasmBridgeRoom room/RegionDecoBridgeRoom
根据门的位置决定桥面走向。特殊地板连接出入口，桥外铺设的水、深渊或装饰决定了离开桥面的代价。
EntranceRoom 楼层入口 terrain/ENTRANCE room/ExitRoom
布置通往上层的楼梯，并登记楼层过渡点。各区入口变体有独立权重表，楼梯还需满足所在房型的落点条件。
ExitRoom 楼层出口 terrain/EXIT room/EntranceRoom
布置下行楼梯，并登记楼层过渡点。规划返程时可以把出口周围的桥面、书架或柱列作为定位标志。
AquariumRoom 水族池 encounter/Piranha terrain/WATER
水池中生成食人鱼。数量按房间短边减4后除以3取整，通常为1～3条。先留在岸上观察鱼的位置，再决定是否下水。
BurnedRoom 焦土地带 trap/BurningTrap terrain/EMBERS terrain/SECRET_TRAP
余烬之间混有明示、隐藏和已经失效的燃烧陷阱。确认脚下状态再走，避免在门口引燃周围植被。
CaveRoom 洞窟 terrain/WALL
不规则岩壁将开阔地切成多条小径。拐角能隔断视线，沿外缘移动时留意只容一人通过的缺口。
CavesFissureRoom 裂隙石桥 terrain/CHASM terrain/EMPTY_SP
斜向裂隙割开洞窟，桥面跨过深渊。敌人占住桥头时先确认另一侧是否有可退的空格。
CellBlockRoom 牢房区 terrain/DOOR terrain/REGION_DECO
小隔间排列成牢房，两侧出口与内部房门改变视线。逐扇开门比站在中央同时迎敌更稳妥。
ChasmBridgeRoom 深渊桥 terrain/CHASM i/PotionOfLevitation
桥面外是深渊。靠近桥边时先看击退方向，浮空可以跨越桥外的缺口。
ChasmRoom 深渊斑块 terrain/CHASM i/ElixirOfFeatherFall
房内分布不规则深坑，狭窄地面将多个门连在一起。确认浮空剩余时间后再走捷径。
CircleBasinRoom 环形水池 terrain/WATER terrain/CHASM
圆形地貌围出水面和深渊，门内铺有通路。沿弧线移动可避开直线攻击，但要留意内侧的落差。
CirclePitRoom 环形深坑 terrain/CHASM terrain/EMPTY_SP
中心布置深坑，外围形成环路。较大房型还会改变中央布局，面对追兵可沿外圈折返。
CircleWallRoom 圆形岩壁 terrain/WALL
圆形轮廓改变从房门向内的视线。贴壁绕行时可以借弧线甩开远程敌人的射界。
EmptyRoom 空房 terrain/EMPTY terrain/DOOR
基础墙面围住普通地板，门按常规方式连接。其他房型也会复用这一步再绘制内部机关或战利品。
FissureRoom 裂缝 terrain/CHASM
深渊边缘留出不规则的可通行地带。贴近狭口前先确定下一步能站稳的位置。
GrassyGraveRoom 草地墓群 terrain/GRASS i/Gold encounter/Wraith
草地中的墓碑排成一列，随机选中一座放普通生成物品，其余放金币。调查前给可能出现的怨灵留出处理空间。
HallwayRoom 铺毯长厅 terrain/EMPTY_SP terrain/STATUE_SP
长厅以特殊地板和装饰引导路线。尽头的门与雕像可以作为定位参照，穿行前先确认直线射界。
ImpShopRoom 小恶魔商店 encounter/Imp room/AmbitiousImpRoom room/ShopRoom
小恶魔商人使用专门的商店房型。基座与商店货品同时出现，采购时记下靠近楼梯的返回路线。
LibraryHallRoom 书架长廊 terrain/BOOKSHELF i/PotionOfLiquidFlame
成排书架隔开长廊，书架既能阻挡视线也会燃烧。点火前确认是否会打开敌人的射界。
LibraryRingRoom 环形书库 terrain/BOOKSHELF
环状书架把通道分成内外圈。绕过架角可以暂时脱离敌人视线，火灾会改变原有的掩体分布。
MinefieldRoom 雷区 trap/ExplosiveTrap terrain/SECRET_TRAP terrain/EMBERS
余烬和爆炸陷阱交错，有些机关仍藏在地板下。搜索后再跨入，投物试探时避开爆炸半径。
PillarsRoom 柱廊 terrain/WALL
柱列的疏密随房间尺寸调整。横向挪到柱后可阻断射线，再借柱间缺口观察追兵。
PlantsRoom 植物园 terrain/HIGH_GRASS terrain/GRASS i/SandalsOfNature
草带中播下随机种子。进入之前先辨认植物，避免踩踏时把有用的效果留给错误目标。
PlatformRoom 深渊平台 terrain/CHASM terrain/EMPTY_SP
深渊上有多块相连的平台。通过连接处时要当心击退，敌人分散时可逐个引到窄口。
RegionDecoBridgeRoom 区域装饰桥 terrain/REGION_DECO_ALT terrain/EMPTY_SP
特殊地板组成桥面，区域装饰限制桥外移动。对付射手时要区分阻挡行走的装饰和遮挡视线的墙壁。
RegionDecoLineRoom 装饰列阵 terrain/REGION_DECO
区域装饰排列成线。它们限制通行，视线仍可穿过，适合与近战追兵隔开距离。
RegionDecoPatchRoom 装饰斑块 terrain/REGION_DECO
成片装饰形成不规则障碍。遇到远程敌人时先找真正能挡视线的墙角。
RingRoom 回廊 terrain/DOOR terrain/EMPTY_SP
中心区域外围留有一圈通道。内侧可能布置门或物品，沿环路拉开距离后再检查中央。
RitualRoom 祭坛遗迹 terrain/PEDESTAL terrain/EMBERS room/RitualSiteRoom
雕像、余烬和基座构成祭坛，可能出现药剂或卷轴。老法杖匠的蜡烛仪式另有专用房间。
RuinsRoom 断壁废墟 terrain/WALL terrain/REGION_DECO
残墙和装饰散落在房内。墙体的间隙会突然打开视野，靠近缺口时注意对面的远程单位。
SegmentedLibraryRoom 分隔书库 terrain/BOOKSHELF room/SegmentedRoom
书架隔出较小的阅览空间，切开横向路线。烧掉局部书架可以缩短路程，也会让追兵改道。
SegmentedRoom 分隔大厅 terrain/WALL terrain/DOOR
将大房间递归切成小块，并留出通路。检查分隔墙背面，地图上很近的两格有时需要绕行。
SewerPipeRoom 下水道水渠 terrain/WATER terrain/DOOR
水渠朝房门延伸，部分连接处直接铺水。沿水路可以处理燃烧，遭遇电击时要避开连通的水面。
SkullsRoom 骷髅雕像厅 terrain/STATUE
雕像与墙壁围出特殊轮廓。雕像会限制移动，适合引导近战敌人绕行。
StatueLineRoom 雕像长列 terrain/STATUE
成排雕像在房内留出直线走廊。穿行前先确认出口，普通雕像保留视线。
StatuesRoom 雕像大厅 terrain/STATUE terrain/REGION_DECO
成组雕像和装饰围出通道。可以隔着雕像观察敌人，再选择合适的缺口接战。
StripedRoom 条纹草地 terrain/HIGH_GRASS terrain/EMPTY_SP
高草与地板交替成带。横穿多条草带会连续改变视线，保留一条完整草带可作撤退掩护。
StudyRoom 藏书室 terrain/BOOKSHELF terrain/PEDESTAL
书架围着中央基座。基座优先尝试抽取楼层奖品，缺省时改放药剂或卷轴。使用火焰前先看物品位置。
SuspiciousChestRoom 可疑宝箱 encounter/Mimic i/Gold terrain/PEDESTAL i/MimicTooth
中央基座以1/3基础概率出现宝箱怪，再乘拟箱利齿的倍率。先调查再靠近，给交战和撤退留出余地。
WaterBridgeRoom 水上桥 terrain/WATER terrain/EMPTY_SP
桥面之外铺着水。可离桥入水处理燃烧，但冻结和电击会改变水面的安全性。
ConnectionRoom 连接房抽取 terrain/DOOR room/TunnelRoom room/PerimeterRoom
连接房承担相邻房间之间的过渡。各区域使用独立的通道权重，桥面、外圈和窄隧道的比例随深度变化。
TunnelRoom 隧道 terrain/EMPTY
按照连接点方向向内部汇合，狭窄通路利于逐个应对近战敌人。
BridgeRoom 悬空通道 terrain/CHASM room/TunnelRoom
在深渊上绘制隧道式路线。桥段合并时检查深渊材质，遭遇击退攻击前要退回实地。
MazeConnectionRoom 迷宫通道 terrain/WALL room/SecretMazeRoom
以迷宫连接两端，岔路和死角延长实际步行距离。先标记原路方向，避免追敌时回到死路。
PerimeterRoom 沿边通道 terrain/EMPTY
通道沿房间边缘展开，经过多个转角。追兵距离很近时可利用转角切断视线。
RingBridgeRoom 环形悬桥 terrain/CHASM room/RingTunnelRoom
环形路线架在深渊上。可以从另一侧绕行，注意两边狭窄路段的击退风险。
RingTunnelRoom 环形隧道 terrain/EMPTY room/TunnelRoom
中央留出固定连接区域，外围组织成环状通路。可根据敌人来向选择另一侧绕行。
WalkwayRoom 临渊栈道 terrain/CHASM room/PerimeterRoom
沿深渊边缘铺设栈道，转弯较多。先确认转角后的地面，再使用移动或击退技能。
"""
NOTES += """
SpecialRoom 特殊房轮换 i/IronKey room/PitRoom room/LaboratoryRoom
9种偏装备房和10种偏消耗品房各自洗牌，消耗品先出，再交错排列。常规选择按6、3、1权重抽队首三项，抽中后移到队尾。坠落房和炼金房有独立优先级。
ArmoryRoom 军械库 i/IronKey i/Bomb
铁钥匙开门。雕像附近散放装备类奖励，也可能抽到炸弹或安排魔能触媒。
CryptRoom 石棺墓室 i/IronKey encounter/Wraith
铁钥匙开门，主奖品藏在墓中。先观察周围空格，再打开墓碑处理守卫。
CrystalChoiceRoom 水晶门二选一 i/CrystalKey terrain/CRYSTAL_DOOR i/IronKey
铁门后分成两间水晶门小室。一侧有3～4件药剂或卷轴，另一侧的宝箱藏着法杖、戒指或神器。本房只安排一把水晶钥匙。
CrystalPathRoom 水晶岔路 i/CrystalKey terrain/CRYSTAL_DOOR
两条分支分别陈列药剂与卷轴，共安排3把水晶钥匙。深入其中一边能看到后续奖品，开门前先确定需要哪类资源。
CrystalVaultRoom 水晶双宝箱 i/CrystalKey encounter/CrystalMimic i/IronKey
铁门后是两个水晶宝箱位置和一把水晶钥匙。奖励来自法杖、戒指或神器，留意其中一个位置可能潜伏水晶宝箱怪。
DemonSpawnerRoom 恶魔血巢 encounter/DemonSpawner encounter/RipperDemon
房门被明确设为可见。尽早找到并摧毁血巢，减少之后面对的恶魔威胁。
GardenRoom 上锁花园 terrain/HIGH_GRASS i/IronKey
铁门后铺有草地与高草。先查看植被，再决定踩踏搜集掉落还是保留遮挡。
LaboratoryRoom 炼金实验室 terrain/ALCHEMY i/EnergyCrystal i/IronKey
锁门内有炼金釜、5枚能量水晶及其他炼金资源。每章按炼金房需求插入特殊房队列。
LibraryRoom 上锁图书馆 terrain/BOOKSHELF i/IronKey i/ScrollOfIdentify i/ScrollOfRemoveCurse
铁门后的书架旁放有卷轴，鉴定与祛邪是重点候选。先拾取卷轴再处理可燃书架。
MagicWellRoom 魔法泉水 terrain/WELL i/IronKey
铁门后可能是生命之泉或觉察之泉。调查泉眼，再决定自己踏入还是投入物品。
MagicalFireRoom 永恒火墙 i/PotionOfFrost terrain/WATER
火焰阻挡通路，楼层安排冰霜药剂。瞄准火墙释放寒气，确认熄灭后再靠近奖品。
PitRoom 坠落密室 i/CrystalKey room/WeakFloorRoom terrain/EMPTY_WELL
从上层脆弱地板坠下进入。干井旁有遗骸和战利品，搜寻水晶钥匙后从内侧离开。
PoolRoom 食人鱼池 encounter/Piranha i/PotionOfInvisibility terrain/WATER
宝箱隔着鱼池。楼层安排隐形药剂，也可在岸上处理食人鱼后再涉水。
RunestoneRoom 符石秘藏 i/IronKey terrain/CHASM
铁门内是深渊与特殊地板，沿可落脚处收集符石。留意浮空结束的位置。
SacrificeRoom 献祭祭坛 terrain/PEDESTAL terrain/EMBERS
祭坛上燃着献祭之火。将敌人引到火焰附近再击杀，观察献祭进度和奖励。
SentryRoom 哨卫长廊 encounter/Sentry i/PotionOfHaste
红色哨卫看守远端宝箱。楼层安排极速药剂，规划好往返路线后再进入射界。
ShopRoom 商店 encounter/Shopkeeper i/Gold i/Ankh
商品沿墙陈列，包含装备、补给、背包扩容和消耗品。检查缺少的容器与祛邪需求后再分配金币。
StatueRoom 活化石像室 encounter/Statue encounter/ArmoredStatue i/IronKey
铁门后有携带装备的石像。先调查武器与护甲，选好退路后再激活战斗。
StorageRoom 路障仓库 terrain/BARRICADE i/PotionOfLiquidFlame
楼层安排液火药剂。烧掉木路障后等火势消退，再收取仓库里的补给。
ToxicGasRoom 毒气金库 i/PotionOfPurity terrain/INACTIVE_TRAP
喷口不断制造毒气，遗骸与宝箱中藏有金币。楼层安排净化药剂，尽量缩短停留时间。
TrapsRoom 陷阱宝库 i/PotionOfLevitation terrain/TRAP terrain/CHASM
陷阱或深渊隔开宝箱。楼层安排浮空药剂，启程前将开箱、拾取和返程都算入持续时间。
TreasuryRoom 上锁金库 i/Gold i/IronKey encounter/Mimic
铁门内的金币可能散落在地，也可能集中在宝箱中。开箱前先排查宝箱怪。
WeakFloorRoom 脆弱地板 terrain/CHASM room/PitRoom i/ElixirOfFeatherFall
有远处井口的深渊提示下一层的坠落密室。首领层之前排除此房，跳下前先评估落地伤害。
SecretRoom 隐藏房轮换 terrain/SECRET_DOOR i/ScrollOfMagicMapping
12种隐藏房洗牌后按6、3、1权重抽队首三项，抽中后移到队尾。五个区域的基础配额依次为2、2.25、2.5、2.75、3，小数部分作为追加一间的概率。首层跳过常规分配。
RatKingRoom 鼠王寝宫 encounter/RatKing i/KingsCrown
下水道首领层的隐藏门通往鼠王与金币。取得王冠后还可以折返与鼠王互动。
SecretArtilleryRoom 隐藏军火库 i/Bomb
雕像间布置三处战利品，包括双份炸弹和投掷武器。
SecretChestChasmRoom 悬空锁箱 i/GoldenKey i/PotionOfLevitation terrain/CHASM
深渊中有四处锁箱和对应金钥匙。先规划收集顺序，开箱也需要行动时间。
SecretGardenRoom 隐藏花园 terrain/HIGH_GRASS
隐藏门后是成片植被。探索前先判断是否需要保留草丛遮挡和休整空间。
SecretHoardRoom 陷阱藏金室 i/Gold trap/RockfallTrap trap/DisintegrationTrap trap/PoisonDartTrap
金币之间散布危险机关。识别陷阱后再取钱，尤其留意覆盖整间房的落石。
SecretHoneypotRoom 蜜蜂密室 i/Honeypot encounter/Bee i/Bomb
破碎蜂蜜罐附近已有蜜蜂活动。观察它守卫的位置，再决定从哪一边拾取物品。
SecretLaboratoryRoom 隐藏实验室 terrain/ALCHEMY i/EnergyCrystal
炼金釜旁分两堆放置能量水晶，每堆3～5枚，另有随机药剂。
SecretLarderRoom 隐藏食品库 i/Pasty i/ChargrilledMeat
水边草地上散落食物。清点馅饼与烤肉，决定直接补充饱食还是用于烹饪。
SecretLibraryRoom 隐藏藏书室 terrain/BOOKSHELF
书架围出藏书空间，卷轴从独立候选表抽取。收集卷轴前避免点燃书架。
SecretMazeRoom 迷宫宝箱 terrain/WALL
宝箱放在迷宫内按路径距离筛选的远端。沿岔路搜索，别只按直线距离判断。
SecretRunestoneRoom 书架后的符石 i/StoneOfEnchantment i/PotionOfLiquidFlame terrain/BOOKSHELF
书架挡住符石，楼层另安排液火药剂。里面有两份随机符石和附魔符石。
SecretSummoningRoom 召唤遗骸 trap/SummoningTrap terrain/SECRET_TRAP
遗骸周围布有召唤陷阱，部分机关隐藏。先搜索再进场，预留返回门口的路线。
SecretWellRoom 深渊泉水 terrain/WELL terrain/CHASM
泉眼与入口之间隔着深渊。先调查泉水类型和通行路线，再安排跨越手段。
GooBossRoom 粘咕巢穴规则 i/GooBlob terrain/WATER
下水道首领战从菱形、隔墙、细柱和粗柱四套布局中等概率选择，每种占25%。让粘咕离开水面，自己保留去水里清洗淤泥的路线。
DiamondGooRoom 菱形巢穴 i/GooBlob terrain/WATER
菱形地面与水潭围住巢穴。沿斜边移动，把粘咕从水中引上干地。
WalledGooRoom 隔墙巢穴 i/GooBlob terrain/WATER
巢穴附近有墙体隔断。利用墙角拉开距离，避开蓄力攻击的范围。
ThinPillarsGooRoom 细柱巢穴 i/GooBlob terrain/WATER
细柱间有多条绕行路线。提前找好能绕到下一根柱后的站位。
ThickPillarsGooRoom 粗柱巢穴 i/GooBlob terrain/WATER
大块柱体压缩了可移动空间。粘咕蓄力前先找好能离开攻击范围的拐角。
SewerBossEntranceRoom 下水道首领层入口 terrain/ENTRANCE room/GooBossRoom
入口附近铺有水面和装饰墙。进入巢穴前先记住入口和水潭的相对位置。
SewerBossExitRoom 下水道首领层出口 terrain/LOCKED_EXIT room/GooBossRoom
铁栏封锁下行出口。处理首领后回到这座特殊楼梯检查通路。
"""
NOTES += """
AmbitiousImpRoom 小恶魔的宝库入口 encounter/Imp room/VaultEntranceRoom
小恶魔守着通向宝库的支线入口，地毯、旗帜和屏障标记入口区域。先完成对话确认任务目标。
BlacksmithRoom 铁匠铺 encounter/Blacksmith room/MineEntrance
铁匠和熔炉标记矿井支线入口。出发前确认矿井任务及可用的装备奖励。
MassGraveRoom 集体墓穴 i/CorpseDust encounter/Wandmaker encounter/DustWraith
液火药剂可以打开路障。遗骸中藏有尸骨灰烬，取走任务物品后尽快返回老法杖匠处。
MineEntrance 矿井出入口 i/Pickaxe room/BlacksmithRoom
特殊楼梯连接铁匠铺和矿井。记住入口方向，深入矿井后可沿挖开的路线返回。
MineGiantRoom 矿井核心区 encounter/GnollGeomancer encounter/CrystalSpire
大型任务目标所在区域。水晶矿井布置水晶尖塔，豺狼矿井布置地卜师，矿井类型还会改变周边障碍。
MineLargeRoom 矿井警戒区 encounter/GnollGuard encounter/GnollSapper encounter/CrystalGuardian trap/GnollRockfallTrap
按任务类型配置水晶守卫或豺狼小队。遇到豺狼时先看支架与落石覆盖范围。
MineSecretRoom 矿井隐藏金箱 i/DarkGold terrain/SECRET_DOOR
隐藏入口通向中央宝箱，内有4～5份暗金。缺少矿石时可以留意岩壁后的独立小室。
MineSmallRoom 小型矿洞 i/Pickaxe terrain/MINE_CRYSTAL terrain/MINE_BOULDER
小片矿洞之间可能需要挖开岩层。先辨别水晶和岩砾，再选靠近目标的开挖方向。
RitualSiteRoom 元素召唤仪式 i/CeremonialCandle encounter/Wandmaker encounter/NewbornFireElemental
楼层安排4支仪式蜡烛。找到仪式标记后按位置摆好蜡烛，事先留出与火元素交战的空间。
RotGardenRoom 腐莓花园 encounter/RotHeart encounter/RotLasher i/Rotberry.Seed
铁门后的高草中生长着腐烂之心和藤蔓。确认核心位置，留意植被中的攻击范围与火焰。
VaultRoom 宝库房间轮换 i/VaultBeacon room/VaultEntranceRoom room/VaultTreasureRoom
常规宝库房型默认边长11格，10种候选共15份初始权重。每次选中相应房型后扣减1份，后续布局随之变化。
VaultLongRoom 宝库长室 i/VaultBeacon room/VaultHallwayRoom room/VaultLongRingsRoom
长21格、宽11格，横竖朝向随机的宝库房型，长廊与连环通道共用该尺寸规则。应对追兵时利用不同出口缩短绕行。
VaultEntranceRoom 宝库内部入口 i/VaultBeacon room/AmbitiousImpRoom
地毯和基座标记入口，室内配置宝库信标与火把。深入前先确认返回支线入口的方式。
VaultAlternatingFireRoom 交替火阵 terrain/PEDESTAL room/VaultFlamePathRoom
火焰机关交替覆盖行走路线。踏入前观察触发节奏，选好下一处停留格。
VaultCircleRoom 环形扫描室 encounter/VaultSentry
哨卫沿环形布局监视通道。穿越前先判断哪一段即将进入扫描范围。
VaultCrossRoom 十字哨卫室 encounter/VaultSentry
多条路线在中央相交。通过交叉口前先检查两侧哨卫，避免停在交叠射界。
VaultEnemyCenterRoom 中央守卫室 i/VaultBeacon
敌人和宝箱集中在房间中心。先利用门口分散守卫，再靠近战利品。
VaultFinalRoom 宝库终室 encounter/VaultBossElemental i/ImpStatue encounter/Imp
专用大门隔开最终战和藏宝区。七处奖励位中央摆放小恶魔雕像，处理首领后记得取回任务物品。
VaultHallwayRoom 宝库长廊 i/VaultBeacon
狭长通道连接多个方向，沿途可见装备。拾取前确认远端敌人的位置。
VaultLasersRoom 宝库激光阵 encounter/VaultLaser
激光器沿墙瞄准对面。发射后冷却取7～9，初始冷却各自随机，逐条判断射线时机。
VaultLongRingsRoom 连环长室 i/VaultBeacon
相连的环形路线延伸至长室两端。利用内外两条路径绕过巡逻敌人，注意岔路上的装备。
VaultQuadrantsRoom 四象限宝库 terrain/STATUE
雕像和隔墙分出四片区域。转角可能藏有宝箱，按顺序检查各个象限。
VaultRingRoom 宝库单环道 terrain/WALL
中央障碍围出环道。两条路线都可用于绕行，先观察追兵从哪一侧接近。
VaultRingsRoom 宝库多环道 terrain/WALL
多段环路形成连续转角。绕路前确认目标出口，以免在相似的通道间重复行走。
VaultSimpleEnemyTreasureRoom 宝库守卫宝箱 i/VaultBeacon
特殊地板与宝箱标记守卫区。先检查进门后的站位，再处理守卫和箱中物品。
VaultTokensRoom 代币与镜像室 i/DwarfToken
代币门后设有镜像机关，房间两侧分别安排装备和消耗品。留意守卫与镜像的位置。
VaultTreasureRoom 宝库藏宝室轮换 i/DwarfToken room/VaultRoom
九种藏宝室分三档，每档三种分别洗牌，再按档位推进。藏宝室只允许一个连接口，战利品与守卫由专门布局安排。
VaultBookcaseTreasureRoom 书架藏宝室 terrain/BOOKSHELF i/PotionOfLiquidFlame
用液火药剂烧穿书架，等火势退去后再取宝箱旁的奖励。
VaultCircleScanTreasureRoom 环扫藏宝室 encounter/VaultSentry
哨卫监视基座周围，利用雕像确定扫描位置再靠近宝箱。
VaultFlamePathRoom 火径藏宝室 terrain/EMBERS
成组火焰机关覆盖通向宝箱的路径。先看清触发顺序，再穿越安全间隙。
VaultFlamesTreasureRoom 火阵藏宝室 i/PotionOfPurity
宝箱位于三座基座的中央。房内布设火焰机关，楼层另安排净化药剂。
VaultHardLaserTreasureRoom 密集激光藏宝室 encounter/VaultLaser i/StoneOfBlink
密集射线隔开宝箱，楼层安排闪现符石。先确认安全落点，再决定何时跳过射线。
VaultLaserTreasureRoom 激光藏宝室 encounter/VaultLaser
激光器守卫特殊地板上的宝箱。穿过射线时为取物与返程额外留出时间。
VaultManyScansRoom 多重扫描藏宝室 encounter/VaultSentry i/PotionOfInvisibility
多台哨卫交叉扫描宝箱周围，楼层安排隐形药剂。先规划好进入和离开的路线。
VaultMultipleEnemyTreasureRoom 食尸鬼藏宝室 encounter/VaultGhoul
多名食尸鬼守卫宝箱。处理倒地的敌人时同时检查附近仍站立的同伴。
VaultSingleEnemyTreasureRoom 单卫藏宝室 i/VaultBeacon
从宝库第二档敌人中随机抽取一名守卫，看守门内的宝箱和旁边的额外物品，交战前先记住门的位置。
"""

groups = {
    ".": "生成规则", "standard": "普通房间", "connection": "连接通道",
    "standard/entrance": "楼层入口", "standard/exit": "楼层出口",
    "special": "特殊房间", "secret": "隐藏房间", "quest": "任务房间",
    "quest/vault": "宝库关卡", "quest/vault/treasure": "宝库藏宝室", "sewerboss": "粘咕首领战",
}
paths = {f.stem: f for f in sorted(ROOMS.rglob("*.java"))}
texts = {key: f.read_text(encoding="utf-8") for key, f in paths.items()}
parents = {k: re.search(r"class " + k + r" extends (\w+)", t)[1] for k, t in texts.items()}
items = {v["key"]: v["name"] for v in load("items")}
cards = {v["id"]: v for file in ("world", "encounters") for v in load(file)}
arts = set().union(*(load(s) for s in ("items-art", "monsters-art", "icons", "field-art", "encounter-art")))
weights = defaultdict(list)


def table(key):
    java = texts[key]
    rooms = re.findall(r"rooms.add\((\w+)\.class\)", java)
    for depth, values in re.findall(r"chances\[(\d+)\]\s*=\s*new float\[\]\{([^}]+)\}", java):
        nums = [int(n) for n in values.split(",") if n.strip()]
        assert len(rooms) == len(nums)
        counts = Counter()
        for room, n in zip(rooms, nums):
            counts[room] += n
        for room, n in counts.items():
            if n:
                weights[room].append(f"第{depth}层表  {n}/{sum(nums)}")


for k in ("StandardRoom", "ConnectionRoom", "EntranceRoom", "ExitRoom"):
    table(k)
for k, n in zip(re.findall(r"rooms.add\((\w+)\.class\)", texts["VaultRoom"]),
                re.search(r"chances = new float\[\]\{([^}]+)", texts["VaultRoom"])[1].split(",")):
    weights[k].append("宝库初始权重  " + n.strip() + "/15")
for n, expr in re.findall(r"T([123])_ROOMS = ([^;]+);", texts["VaultTreasureRoom"]):
    for k in re.findall(r"(\w+).class", expr):
        weights[k].append("藏宝室第" + n + "档 · 同档三种房型独立洗牌")


def members(name):
    return re.findall(r"(\w+)\.class", texts["SpecialRoom"].split(name + " = ")[1].split(";")[0])


notes = {}
lines = [s for s in NOTES.splitlines() if s]
for head, description in zip(lines[::2], lines[1::2]):
    key, title, *refs = head.split()
    notes[key] = title, description, refs
for key, parent in parents.items():
    if key not in notes:
        entry = key.endswith("EntranceRoom")
        assert entry or key.endswith("ExitRoom"), key
        title, desc, refs = notes[key.replace("EntranceRoom", "Room").replace("ExitRoom", "Room")]
        kind = "入口" if entry else "出口"
        notes[key] = title + " · " + kind, desc, [("terrain/ENTRANCE" if entry else "terrain/EXIT"),
                 "room/" + ("EntranceRoom" if entry else "ExitRoom"), *refs]
assert set(notes) == set(paths), set(notes) ^ set(paths)


def bound(key, method):
    """Only quote literal dimension bounds. Dynamic layouts use bespoke prose."""
    if key not in texts:
        return None
    match = re.search(r"int " + method + r"\(\)\s*\{([^}]*)\}", texts[key])
    if not match:
        return bound(parents[key], method)
    value = re.fullmatch(r"\s*return (\d+);\s*", match[1])
    if value:
        return int(value[1])


def build(key):
    path = paths[key]
    text = texts[key]
    group = groups[str(path.parent.relative_to(ROOMS))]
    title, desc, refs = notes[key]
    refs = list(refs)
    brief = []
    sections = []
    # CircleWallEntranceRoom is located in the exit package.
    if key == "CircleWallEntranceRoom":
        group = "楼层入口"
    if "abstract class " + key in text:
        brief.append("布局规则")
    bounds = [bound(key, side + axis) for axis in ("Width", "Height") for side in ("min", "max")]
    if all(bounds):
        def extent(low, high):
            return str(low) if low == high else f"{low}～{high}"
        sections.append(["生成尺寸", "宽" + extent(*bounds[:2]) + "格 · 高" + extent(*bounds[2:]) + "格（含边界）"])
    if weights[key]:
        sections.append(["生成表", "\n".join(weights[key]) + ("\n列出各份独立权重表的起始层。共用同表的后续楼层沿用该比例，特殊楼层另有布局。" if weights[key][0].startswith("第") else "")])
    for pool, label in [("EQUIP_SPECIALS", "装备池"), ("CONSUMABLE_SPECIALS", "消耗品池"),
                        ("CRYSTAL_KEY_SPECIALS", "水晶钥匙组"), ("POTION_SPAWN_ROOMS", "补给药剂组")]:
        if key in members(pool):
            brief.append(label)
            if label.endswith("组"):
                sections.append(["同层限制", label + "内每层只选一种。"])
    for door, label in (("HIDDEN", "隐藏门"), ("LOCKED", "铁门"), ("BARRICADE", "路障"), ("CRYSTAL", "水晶门")):
        if "Door.Type." + door in text:
            brief.append(label)
    spawns = Counter(re.findall(r"addItemToSpawn\(\s*new (\w+)\(", text))
    if spawns:
        sections.append(["本层配套物品", "、".join(items[x] + " ×" + str(q) for x, q in spawns.items()) + "。计入楼层待放置列表，可能在房外找到。"])
        refs.extend("i/" + x for x in spawns)
    terrain = [x for x in dict.fromkeys(re.findall(r"Terrain\.(\w+)", text)) if "terrain/"+x in cards and x not in ("WALL", "EMPTY")]
    if terrain:
        sections.append(["布局涉及地形", "、".join(cards["terrain/" + x]["name"] for x in terrain)])
        refs.extend("terrain/" + x for x in terrain)
    parent = parents[key]
    if parent in notes:
        refs.append("room/" + parent)
        sections.append(["继承布局", notes[parent][0] + " · " + parent])
    for x in re.findall(r"(\w+)\.class|new (\w+)\(", text):
        candidate = next(v for v in x if v)
        for prefix in ("trap/", "encounter/"):
            if prefix + candidate in cards:
                refs.append(prefix + candidate)
    if "abstract class " + key in text:
        children = [k for k, clazz in parents.items() if clazz == key]
        sections.append(["直接派生房型", "、".join(notes[k][0] for k in children)])
        refs.extend("room/" + k for k in children)
    refs = list(dict.fromkeys(refs))
    art = refs[0]
    if art.startswith("i/"):
        art = art[2:]
    elif art not in arts:
        art = cards[art]["art"]
    assert art in arts, art
    assert all(r in targets for r in refs), set(refs) - targets
    pos = text.index("class " + key)
    src = str(path.relative_to(JAVA)) + "#L" + str(text.count("\n", 0, pos) + 1)
    return dict(id="room/" + key, name=title, sub=" · ".join([group] + brief), art=art, desc=desc,
                sections=sections, links=refs, src=src, group=group, tags="房间 " + group + " " + key + " " + parent)


targets = set(cards) | {"i/" + x for x in items} | {"room/" + x for x in notes}
result = [build(k) for k in notes]
(DATA / "rooms.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(len(result), Counter(x["group"] for x in result))
