"""Build the six v4.0.4 story checklists without exporting the story bodies.

Usage: python3 tools/build_lore.py /path/to/shattered-pixel-dungeon [--check]
Source 2c0f83b57a248008c7db2c54f41c8f2a39c03475, GPL-3.0-or-later.
Journal headings © Evan Debenham and contributors.
"""
import argparse
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
REGULAR = 'levels/RegularLevel.java'
INTRO = 'scenes/InterlevelScene.java'
# Each route has a different place to check or a different prerequisite.
REGIONS = {
    'SEWERS_GUARD': (
        '下水道', 'DocumentPage', '先补地牢探索指南',
        '新档先在第 1 层入口拿指南书，获得前 7 页，点开「基础介绍」。第 2 层入口另找「仔细摸索」。其余缺页随普通层陆续投放。'
        '如果本局深入后才集齐指南，下水道已生成的楼层仍保持原状，下局再回这里收信。',
        'room/GuideSewers room/EntranceRoom i/Guidebook m/Crab quest/Ghost'),
    'PRISON_WARDEN': (
        '监狱', 'IronKey', '别跟着腐莓任务走',
        '第 4 页叫「腐莓植株」，书页生成独立于老杖匠的任务分支。日志已有前三页时，先查第 8 层的普通房间，'
        '接到尸尘或仪式任务也一样。第 10 层的天狗战另有布置。',
        'room/GuidePrison quest/Wandmaker room/RotGardenRoom plant/Rotberry t/topic13-2'),
    'CAVES_EXPLORER': (
        '矿洞', 'DarkGold', '主线与矿井分开找',
        '第 3 页「遇到巨魔」按主线矿洞楼层投放。铁匠矿井有独立的物品生成流程。'
        '若已有前两页，先查第 12 层主线的普通房间，别为这页多花矿镐与补给。',
        'room/GuideCaves quest/Blacksmith room/GuideMine encounter/Blacksmith t/topic13-3'),
    'CITY_WARLOCK': (
        '矮人都市', 'DwarfToken', '进宝库前回看主线',
        '矮人宝库的物品单独生成。即使仍缺手记，也优先查看主线普通房间。'
        '前五页已齐时，在第 19 层找「我已见证」，之后再下楼迎战矮人国王。',
        'room/GuideCity m/Warlock quest/Imp room/GuideVault t/topic13-4'),
    'HALLS_KING': (
        '恶魔大厅', 'KingsCrown', '终幕与「泯然众人」',
        '已找到前五页时，终幕「拉锯」最早在第 24 层出现。捡起只登记为已发现。'
        '打开游戏日志的背景故事，点开第 6 页阅读，才会检查「泯然众人」。'
        '若已捡到却没拿徽章，先看该页是否仍显示未读，无需为阅读再开一局。',
        'badge/RODNEY room/GuideHalls encounter/DemonSpawner t/topic13-4 t/topic13-5'),
}


def build(root):
    main = root / 'core/src/main'
    java = main / 'java/com/shatteredpixel/shatteredpixeldungeon'

    def read(path):
        return (java / path).read_text(encoding='utf-8')

    def line(path, token):
        hits = [n for n, s in enumerate(read(path).splitlines(), 1) if token in s]
        if len(hits) != 1:
            raise ValueError(f'Expected one match for {token!r} in {path}')
        return path + '#L' + str(hits[0])

    # Recheck the actual drop gate, per-run cap, read trigger and exclusions.
    for path, tokens in {
        REGULAR: ['if (Document.ADVENTURERS_GUIDE.allPagesFound())', 'if (limit != null) limit.drop()',
                  'if (!regionDoc.isPageFound(page))', 'targetFloor += Math.round(3*percentComplete)',
                  'int targetFloor = 5*(region-1) + 1', 'if (Dungeon.depth >= targetFloor)',
                  'return randomDropCell(StandardRoom.class)'],
        INTRO: ['loadingDepth > Statistics.deepestFloor && loadingDepth % 5 == 1',
                'Document.INTROS.readPage(region)'],
        'Dungeon.java': ['LimitedDrops.reset()'],
        'items/journal/DocumentPage.java': ['document().findPage(page)'],
        'windows/WndJournal.java': ['doc.readPage(page)'],
        'Badges.java': ['if (!doc.isLoreDoc())', 'Document.HALLS_KING.isPageRead(Document.KING_ATTRITION)'],
    }.items():
        for token in tokens:
            if token not in read(path):
                raise ValueError(f'Review {path}: {token}')
    doc = read('journal/Document.java')
    keys = re.findall(r'\b([A-Z_]+)\([\w.]+,\s*true\)', doc)
    if keys != ['INTROS', *REGIONS]:
        raise ValueError(f'Review lore groups: {keys}')
    props = (main / 'assets/messages/journal/journal_zh.properties').read_text(encoding='utf-8')
    titles = dict(re.findall(r'^journal\.document\.([\w.]+)\.title=(.+)$', props, re.M))
    constants = dict(re.findall(r'public static final String (\w+)\s*=\s*"(\w+)";', doc))
    result = []
    for region, key in enumerate(keys):
        codes = re.findall(key + r'\.pagesStates\.put\(("?\w+"?),', doc)
        pages = []
        for code in codes:
            page = constants[code] if code in constants else code.strip('"')
            pages.append([page, titles[(key + '.' + page).lower()]])
        if len({p[0] for p in pages}) != 6 or len(pages) != 6:
            raise ValueError(f'Review pages: {key}')
        if region == 0:
            group, art = '区域介绍', 'Guidebook'
            sub = '区域介绍 · 开场与五大区域'
            desc = '六段区域介绍随旅程解锁。第一段「地牢」默认已读，另外五段要留意下楼时的过场。'
            src = line(INTRO, 'storyMessage = PixelScene.renderTextBlock(Document.INTROS')
            links = 'room/GuideSewers room/GuidePrison room/GuideCaves room/GuideCity room/GuideHalls lore/SEWERS_GUARD'
            sections = [
                ['何时出现', '正常开局进入第 1 层，之后首次向下推进至第 6、11、16、21 层时，分别会看到对应区域的介绍。点「继续」会登记已读。'],
                ['错过了怎么办', '在已到达的楼层间折返通常会跳过这段过场。先查游戏日志的背景故事，仍缺某个区域时，下局首次进入该区再确认。'],
                ['两种收集进度', '这六段介绍与五组区域手记合计 36 页，单独记录。调查员徽章统计物品、生物和两本指南，背景故事页另计。'],
            ]
        else:
            area, art, heading, note, related = REGIONS[key]
            group = '区域手记'
            first = 5 * (region - 1) + 1
            # Java Math.round on 3 * (n / 6), including .5 ties.
            earliest = [first + (i + 1) // 2 for i in range(6)]
            sub = f'{area} · 第 {first}～{first + 3} 层'
            desc = f'在{area}的普通层找书页。生成楼层时，须已找齐《地牢探索指南》14 页。本组每局最多投放 1 页。'
            src = line(REGULAR, f'case {region}: regionDoc = Document.{key}')
            line(REGULAR, f'limitedDocs.put(Document.{key},')
            links = related + ' i/DocumentPage room/GuideExplore lore/INTROS'
            floors = '、'.join(str(x) for x in earliest)
            sections = [
                [heading, note],
                ['按已发现页数找楼层', f'已发现 0、1、2、3、4、5 页时，依次最早在第 {floors} 层投放。'
                 '每次选本组目录中第一张尚未发现的书页。以游戏里已捡到的数量为准，未读页也算。'],
                ['本局漏捡', '书页通常落在入口房以外的普通房间。楼层生成时就用掉本区这次投放机会，'
                 '先回头找已经走过的楼层。五个区域各有一次机会，可以同局各拿一页。'],
            ]
        page_tags = ' '.join(title for _, title in pages)
        result.append(dict(id='lore/' + key, name=titles[key.lower()], sub=sub, group=group,
                           art=art, src=src, desc=desc, pages=pages, sections=sections,
                           tags=f'{key} 剧情 故事页 背景故事 文献 {sub} {page_tags}', links=links.split()))
    if result[-1]['pages'][-1][0] != constants['KING_ATTRITION']:
        raise ValueError('Review the final story badge trigger')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rows = build(args.source)
    path = DATA / 'lore.json'
    content = json.dumps(rows, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if path.read_text(encoding='utf-8') != content:
            raise SystemExit('lore.json differs from the source. Rebuild and review.')
    else:
        path.write_text(content, encoding='utf-8')
    print('LORE 6 documents · 36 pages OK')
