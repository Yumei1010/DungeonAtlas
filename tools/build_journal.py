"""Resolve the v4.0.4 research badge checklist against the atlas.

Usage: python3 tools/build_journal.py /path/to/shattered-pixel-dungeon [--check]
Upstream 2c0f83b57a248008c7db2c54f41c8f2a39c03475, GPL-3.0-or-later.
Page names and group names © Evan Debenham and contributors.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
# Version-bound totals catch a truncated source file or an unrecognised Java
# initializer before an existing progress checklist is replaced.
EXPECTED = {'装备': 171, '消耗品': 164, '生物与环境': 150, '指南': 23}
# Page IDs are progress keys. Related reading is a separate route so a guide
# page and the referenced item can be marked independently.
RELATED = {
    'ADVENTURERS_GUIDE': {
        'Intro': 'i/Guidebook',
        'Examining': 't/topic2-3',
        'Surprise_Attacks': 't/topic2-5',
        'Identifying': 't/topic6-1',
        'Food': 't/topic6-4',
        'Alchemy': 't/topic9-1',
        'Dieing': 't/topic10-2',
        'Searching': 'room/GuideDoors',
        'Strength': 't/topic2-6',
        'Upgrades': 't/topic3-5',
        'Looting': 'room/GuideExplore',
        'Levelling': 't/topic2-1',
        'Positioning': 't/topic2-8',
        'Magic': 't/topic8-4',
    },
    'ALCHEMY_GUIDE': {
        'Potions': 'formula/SeedToPotion',
        'Stones': 'formula/ScrollToStone',
        'Energy_Food': 't/topic6-5',
        'Exotic_Potions': 'formula/PotionToExotic',
        'Exotic_Scrolls': 'formula/ScrollToExotic',
        'Bombs': 'formula/EnhanceBomb',
        'Weapons': 'formula/LiquidMetal',
        'Brews_Elixirs': 't/topic7-2',
        'Spells': 't/topic7-3',
    },
}


def read(name):
    return json.loads((DATA / f'{name}.json').read_text(encoding='utf-8'))


def classes(body):
    return re.findall(r'([\w.]+)\.class\b', body)


def class_arrays(source):
    # Includes zero-weight entries. Collection status follows class registration,
    # not the current random-loot pool.
    return {key: classes(body) for key, body in
            re.findall(r'(\w+)(?:\.classes)?\s*=\s*new Class<\?>\[\]\s*\{([^{}]*)\}', source)}


def inventories(java):
    """Evaluate the addItems calls, preserving insertion order in each map."""
    catalog = java('journal/Catalog')
    arrays = class_arrays(java('items/Generator'))
    tables = {'Generator.Category.' + k + '.classes': v for k, v in arrays.items()}
    for key, file in [('Weapon.Enchantment.', 'weapon/Weapon'), ('Armor.Glyph.', 'armor/Armor')]:
        tables.update({key + k: v for k, v in class_arrays(java('items/' + file)).items()})
    for name in ('Potion', 'Scroll'):
        source = java(f'items/{name.lower()}s/exotic/Exotic{name}')
        tables[f'Exotic{name}.exoToReg.keySet().toArray(new Class[0])'] = re.findall(
            r'exoToReg\.put\((\w+)\.class,', source)
    tables['TippedDart.types.values().toArray(new Class[0])'] = re.findall(
        r'types\.put\(\w+\.Seed\.class,\s*(\w+)\.class\);', java('items/weapon/missiles/darts/TippedDart'))
    items = {}
    for key, arg in re.findall(r'(\w+)\.addItems\((.*?)\);', catalog, re.S):
        arg = arg.strip()
        names = tables[arg] if arg in tables else classes(arg)
        if not names:
            raise ValueError(f'Unhandled Catalog.{key} expression {arg}')
        items.setdefault(key, []).extend(names)
    # The enum order differs from the consumables tab. Follow the two explicit
    # lists so a reader can tick entries top to bottom in the in-game journal.
    for tab, label in [('equipment', '装备'), ('consumable', '消耗品')]:
        for key in re.findall(tab + r'Catalogs\.add\((\w+)\);', catalog):
            yield key, label, list(dict.fromkeys(items.pop(key)))
    if items:
        raise ValueError(f'Unassigned catalogs: {list(items)}')


def documents(java):
    """Only non-lore pages count. Read and found both qualify."""
    source = java('journal/Document')
    constants = dict(re.findall(r'public static final String (\w+)\s*=\s*"(\w+)";', source))
    for doc in re.findall(r'\b([A-Z_]+)\([\w.]+,\s*false\)', source):
        pages = re.findall(doc + r'\.pagesStates\.put\(("?\w+"?),', source)
        yield doc, [constants[p] if p in constants else p.strip('"') for p in pages]


def build(root):
    main = root / 'core/src/main'
    source = main / 'java/com/shatteredpixel/shatteredpixeldungeon'

    def java(name):
        src = (source / f'{name}.java').read_text(encoding='utf-8')
        return re.sub(r'/\*.*?\*/|//[^\n]*', '', src, flags=re.S)

    # Alert a maintainer if badge eligibility changes in a later source tree.
    badges = java('Badges').split('void validateCatalogBadges()')[1].split('public static')[0]
    for rule in ('Catalog.values()', 'Bestiary.values()', '!doc.isLoreDoc()', 'doc.isPageFound(page)',
                 'totalSeen == totalThings', 'Bestiary.RARE.totalSeen() >= 10',
                 'cat != Catalog.ENCHANTMENTS && cat != Catalog.GLYPHS'):
        if rule not in badges:
            raise ValueError('Check badge rules: ' + rule)
    lang = (main / 'assets/messages/journal/journal_zh.properties').read_text(encoding='utf-8')
    titles = dict(re.findall(r'^journal\.([\w.]+)\.title=(.+)$', lang, re.M))

    def title(namespace, key):
        return titles[namespace + '.' + key.lower()]

    groups = []
    items = {r['key']: r['name'] for r in read('items')}
    for key, group, keys in inventories(java):
        rows = [['i/' + k, items[k]] for k in keys]
        groups.append(dict(key=key, name=title('catalog', key), group=group, rows=rows))

    # Use the precise variants registered by Bestiary, avoiding broad umbrella
    # records such as Shaman/Elemental or multiple aliases of a single entry.
    mobs = {r['key']: ['m/' + r['key'], r['name']] for r in read('numbers')['mobs']}
    mobs.update({r['id'].split('/')[1]: [r['id'], r['name']] for r in read('encounters')})
    topics = {r['id'] for r in read('guide')['topics']}
    for i, key in enumerate(read('categories')['BOSSES'], 1):
        topic = f'topic13-{i}'
        if topic not in topics:
            raise ValueError('Missing boss topic ' + topic)
        mobs[key] = ['t/' + topic, ['粘咕', '天狗', 'DM-300', '矮人国王', 'Yog-Dzewa'][i-1]]
    targets = {'TRAP': {r['id'][5:]: [r['id'], r['name']] for r in read('world') if r['id'].startswith('trap/')},
               'PLANT': {r['id'][6:]: [r['id'], r['name']] for r in read('plants')}}
    targets['PLANT']['Lotus'][1] = '黄金莲'
    for key, arg in re.findall(r'(\w+)\.addEntities\((.*?)\);', java('journal/Bestiary'), re.S):
        rows = [targets.get(key, mobs)[cls.rsplit('.', 1)[-1]] for cls in classes(arg)]
        groups.append(dict(key=key, name=title('bestiary', key), group='生物与环境', rows=rows))

    routes = {'i/' + key for key in items} | {'t/' + key for key in topics}
    routes.update(r['id'] for file in ('alchemy', 'room-guides') for r in read(file))
    used = set()
    for key, pages in documents(java):
        rows = []
        for page in pages:
            dest = RELATED[key][page]
            if dest not in routes or dest in used:
                raise ValueError(f'Missing or repeated page destination: {dest}')
            used.add(dest)
            rows.append(['journal/' + key + '_' + page, title('document', key + '.' + page), dest])
        groups.append(dict(key=key, name=title('document', key), group='指南', rows=rows))

    ids = [row[0] for g in groups for row in g['rows']]
    if len(set(g['key'] for g in groups)) != len(groups) or len(set(ids)) != len(ids):
        raise ValueError('Duplicate journal keys')
    if any(not g['rows'] for g in groups):
        raise ValueError('Empty category')
    totals = Counter(g['group'] for g in groups for _ in g['rows'])
    if len(groups) != 33 or totals != EXPECTED:
        raise ValueError(f'Unexpected v4.0.4 journal counts: {len(groups)} groups / {totals}')
    if any(not re.fullmatch(r'[a-z]+/[a-zA-Z0-9_.-]+', key) for key in ids):
        raise ValueError('Malformed progress key')
    return groups


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    groups = build(args.source)
    counts = Counter(g['group'] for g in groups for _ in g['rows'])
    out = DATA / 'journal.json'
    text = json.dumps(groups, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if out.read_text(encoding='utf-8') != text:
            raise SystemExit('journal.json differs from the source. Rebuild and review.')
    else:
        out.write_text(text, encoding='utf-8')
    print(f'JOURNAL {len(groups)} groups · {sum(counts.values())} entries · {dict(counts)} OK')
