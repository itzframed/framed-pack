"""Generate CrazyCrates Prizes sections (and full files for new crates) for Framed Network."""
import json, os, sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

ABIL = {
    'nature': ('Venom Bloom', {'excellentenchants:venom': 3}),
    'void': ('Void Rot', {'excellentenchants:wither': 3, 'excellentenchants:blindness': 2}),
    'fire': ('Ember Strike', {'excellentenchants:rage': 2, 'excellentenchants:exhaust': 2}),
    'holy': ('Radiant Smite', {'excellentenchants:double_strike': 2, 'excellentenchants:cure': 1}),
    'storm': ('Thunder Call', {'excellentenchants:thunder': 3}),
}
MYTHIC_BASE = {'sharpness': 10, 'smite': 5, 'bane_of_arthropods': 5, 'unbreaking': 3, 'mending': 1,
               'looting': 3, 'fire_aspect': 2, 'sweeping_edge': 3, 'knockback': 2}
ARMOR_ENCH = {
    'head': {'protection': 4, 'unbreaking': 3, 'mending': 1, 'respiration': 3, 'aqua_affinity': 1,
             'excellentenchants:night_vision': 1, 'excellentenchants:saturation': 2},
    'chest': {'protection': 4, 'unbreaking': 3, 'mending': 1, 'thorns': 3,
              'excellentenchants:dragon_heart': 2, 'excellentenchants:regrowth': 2, 'excellentenchants:fire_shield': 1},
    'legs': {'protection': 4, 'unbreaking': 3, 'mending': 1, 'swift_sneak': 3,
             'excellentenchants:hardened': 2, 'excellentenchants:darkness_cloak': 1},
    'feet': {'protection': 4, 'unbreaking': 3, 'mending': 1, 'feather_falling': 4, 'depth_strider': 3,
             'excellentenchants:speed': 2, 'excellentenchants:rebound': 1},
}
PIECES = [('helmet', 'head'), ('chestplate', 'chest'), ('leggings', 'legs'), ('boots', 'feet')]


def ench(o):
    return '{' + ','.join((f'"{k}"' if ':' in k else k) + f':{v}' for k, v in o.items()) + '}'


def pct(p):
    return f'{+round(p, 1) if p >= 1 else round(p, 2):g}%'


def tier(p):
    return '<white>Common' if p >= 8 else '<green>Uncommon' if p >= 4 else '<aqua>Rare'


def q(s):
    return s.replace("'", "''")


def nice(i):
    return ' '.join(w.capitalize() for w in i.split('_'))


def custom(item, name, color, model=None, ench_=None, ab=None, lore=None, equip=None, w=1, n=1, extra_lore=None, mlore=None, aura=None, rar=None):
    return dict(kind='custom', item=item, name=name, color=color, model=model, e=ench_ or {}, ab=ab,
                lore=lore, equip=equip, w=w, n=n, mlore=mlore, aura=aura, rar=rar)


def shield(name, label, color, w, tier=(3,)):
    return custom('shield', label, color, f'shield_{name}', ench_={'unbreaking': tier[0], 'mending': 1}, w=w)


def vanilla(i, w, n=1, e=None):
    return dict(kind='vanilla', item=i, w=w, n=n, e=e or {})


def armor(prefix, label, color, base, w, model_prefix=None, asset=None, flat_helmet=True, tier=(4, 3), extra=None):
    """Custom armour pieces. Helmet without asset_id renders its 3D item model on the head."""
    out = []
    for piece, slot in PIECES:
        model = f'{model_prefix or prefix}_{piece}'
        if piece == 'helmet' and not flat_helmet:
            equip = '{slot:"head"}'
        else:
            equip = '{slot:"%s",asset_id:"framed:%s"}' % (slot, asset or prefix)
        e = dict(ARMOR_ENCH[slot]); e['protection'], e['unbreaking'] = tier
        if extra:
            e.update(extra)
        out.append(custom(f'{base}_{piece}', f'{label} {nice(piece)}', color, model=model,
                          ench_=e, equip=equip, w=w))
    return out


def block(key, p, crate, pc):
    if p['kind'] == 'set':
        pcs = p['pieces']; sname = p['name']
        first = block(key, dict(pcs[0], w=p['w'], rar=p.get('rar')), crate, pc).split('\n')
        gives = []
        for o in pcs[1:]:
            bl = block('x', dict(o, w=p['w'], rar=p.get('rar')), crate, pc).split('\n')
            gives += [l for l in bl if l.startswith("        - 'give ")]
        i = next(k for k, l in enumerate(first) if l.startswith('      DisplayName:'))
        first[i] = f'      DisplayName: "<bold><{p["color"]}>{sname}"'
        j = next(k for k, l in enumerate(first) if l.startswith('      DisplayLore:'))
        inc = ', '.join(o['name'] for o in pcs)
        first[j + 2:j + 2] = [f'        - "<gray>Full set: <white>{x}"' for x in (pcs[0]['name'], pcs[1]['name'], pcs[2]['name'], pcs[3]['name'])]
        g = next(k for k, l in enumerate(first) if l.startswith("        - 'give "))
        first[g + 1:g + 1] = gives
        txt = '\n'.join(first).replace('text":"%s"' % pcs[0]['name'], 'text":"%s"' % sname)
        return txt
    lines = [f'    "{key}":']
    if p['kind'] == 'vanilla':
        name = (f"{p['n']}x " if p['n'] > 1 else '') + nice(p['item'])
        lines += [f'      DisplayName: "<white>{name}"', f'      DisplayItem: "{p["item"]}"',
                  f'      DisplayAmount: {p["n"]}', '      DisplayLore:',
                  f'        - "{tier(pc)} <reset><gray>- {pct(pc)} chance"']
        if p['e']:
            lines.append('      DisplayEnchantments:')
            lines += [f'        - "{k}:{v}"' for k, v in p['e'].items() if ':' not in k]
        comp = (f"[{'stored_enchantments' if p['item'] == 'enchanted_book' else 'enchantments'}={ench(p['e'])}]") if p['e'] else ''
        lines += [f'      Weight: {p["w"]}', '      Commands:',
                  f"        - 'give %player% minecraft:{p['item']}{comp} {p['n']}'"]
        return '\n'.join(lines)
    mythic = p.get('mythic')
    e = dict(p['e'])
    lore_json = []
    disp_lore = []
    if mythic:
        lore_json.append('{text:"✦ LEGENDARY ✦",color:"gold",bold:true,italic:false}')
        disp_lore.append(f'"<gold><bold>✦ LEGENDARY ✦</bold> <reset><gray>- {pct(pc)} chance"')
    elif p.get('fixed_tier'):
        lore_json.append('{text:"✦ Legendary",color:"gold",bold:true,italic:false}')
        disp_lore.append(f'"<gold><bold>✦ Legendary</bold> <reset><gray>- {pct(pc)} chance"')
    else:
        t = tier(pc)
        if p.get('rar'):
            t = {'Common': '<white>Common', 'Uncommon': '<green>Uncommon', 'Rare': '<aqua>Rare', 'Epic': '<light_purple>Epic'}[p['rar']]
        lore_json.append('{text:"%s",color:"%s",bold:true,italic:false}' % (t.split('>')[1], {'<white>Common': 'white', '<green>Uncommon': 'green', '<aqua>Rare': 'aqua', '<light_purple>Epic': 'light_purple'}[t]))
        disp_lore.append(f'"{t} <reset><gray>- {pct(pc)} chance"')
    if p.get('lore'):
        lore_json.append('{text:"%s",color:"dark_gray",italic:true}' % p['lore'])
        disp_lore.append(f'"<dark_gray><italic>{p["lore"]}"')
    if p.get('ab'):
        an, ae = ABIL[p['ab']]
        e.update(ae)
        lore_json.append('{text:"Ability: %s",color:"gray",italic:false}' % an)
        disp_lore.append(f'"<gray>Ability: <white>{an}"')
    if mythic:
        disp_lore.append(('"<gray>%s"' % p['mlore']) if p.get('mlore') else '"<gray>Impaling VII · Loyalty III · maxed · unbreakable"' if p.get('nobase') else '"<gray>Maxed enchants · unbreakable"')
    comps = []
    if p.get('model'):
        comps.append(f'item_model="framed:{p["model"]}"')
    if p.get('equip'):
        comps.append(f'equippable={p["equip"]}')
    comps.append('custom_name={text:"%s",color:"%s",bold:true,italic:false}' % (p['name'], p['color']))
    cd = []
    if p.get('ab'): cd.append('fwa:"%s"' % p['ab'])
    if p.get('aura'): cd.append('fwp:"%s"' % p['aura'])
    if mythic: cd.append('fwl:1b')
    if cd: comps.append('custom_data={' + ','.join(cd) + '}')
    comps.append('lore=[' + ','.join(lore_json) + ']')
    if e:
        comps.append('enchantments=' + ench(e))
    if mythic or p.get('fixed_tier'):
        comps.append('unbreakable={}')
    give = f"give %player% minecraft:{p['item']}[{','.join(comps)}] {p['n']}"
    lines += [f'      DisplayName: "<bold><{p["color"]}>{p["name"]}"', f'      DisplayItem: "{p["item"]}"']
    if p.get('model'):
        lines += ['      Settings:', '        Model:', '          Namespace: "framed"', f'          Id: "{p["model"]}"']
    ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII']
    for k in e:
        if ':' in k: disp_lore.append('"<gray>%s %s"' % (k.split(':')[1].replace('_', ' ').title(), ROM[min(e[k], 7)]))
    lines += [f'      DisplayAmount: {p["n"]}', '      DisplayLore:'] + [f'        - {d}' for d in disp_lore]
    vis = [k for k in e if ':' not in k]
    if vis:
        lines += ['      DisplayEnchantments:'] + [f'        - "{k}:{e[k]}"' for k in vis]
    lines += [f'      Weight: {p["w"]}', '      Commands:', f"        - '{q(give)}'"]
    if mythic or pc < 1.5:
        word = 'LEGENDARY ' if mythic else ''
        tell = ('tellraw @a [{"text":"✦✦ ","color":"gold","bold":true},{"text":"%%player%%","color":"yellow"},'
                '{"text":" pulled the %s","color":"gray"},{"text":"%s","color":"%s","bold":true},'
                '{"text":" from the %s! (%s)","color":"gray"}]') % (word, p['name'], p['color'], crate, pct(pc))
        lines.append(f"        - '{q(tell)}'")
    if mythic:
        lines.append("        - 'execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1'")
    return '\n'.join(lines)


GEAR = ('_helmet', '_chestplate', '_leggings', '_boots', '_sword', '_axe', '_pickaxe', '_shovel', '_hoe')
KEEP = {'bow', 'crossbow', 'fishing_rod', 'trident', 'golden_apple', 'totem_of_undying', 'mace'}
def is_gear(f): return f['kind'] != 'vanilla' or f['item'] in KEEP or f['item'].endswith(GEAR)


def prizes(crate, mythic, fill, mythic_pct):
    fill = [dict(pc, w=f['w'], rar=f.get('rar')) for f in fill for pc in (f['pieces'] if f['kind'] == 'set' else [f])]
    if crate != 'Vote Crate': fill = [f for f in fill if is_gear(f)]
    ca = CRATE_AURA.get(crate)
    def _aura(f):
        if f['kind'] == 'custom' and not f.get('aura') and not f.get('equip') and f['item'] != 'elytra' and ca: return dict(f, aura=ca)
        return f
    fill = [_aura(f) for f in fill]
    if ca and not mythic.get('aura'): mythic = dict(mythic, aura=ca)
    s = sum(f['w'] for f in fill)
    lw = round(s * mythic_pct / (100 - mythic_pct), 5)
    mythic = dict(mythic, mythic=True, w=lw)
    mythic['e'] = dict(mythic.get('e', {})) if mythic.get('nobase') else dict(MYTHIC_BASE, **mythic.get('e', {}))
    tot = s + lw
    out = ['  Prizes:', block('80', mythic, crate, mythic_pct)]
    for i, f in enumerate(fill, 1):
        out.append(block(str(i), f, crate, f['w'] / tot * 100))
    return '\n'.join(out) + '\n'


def iron_armor(mat, prot, unb, w):
    return [vanilla(f'{mat}_{p}', w, e=dict({'protection': prot}, **({'unbreaking': unb} if unb else {}))) for p, _ in PIECES]


def rod(label, color, ench_extra=None, lore=None, w=6):
    e = {'luck_of_the_sea': 3, 'lure': 3, 'unbreaking': 3, 'mending': 1}; e.update(ench_extra or {})
    return custom('fishing_rod', label, color, None, ench_=e, lore=lore, w=w)
def book(ench_, w=5): return vanilla('enchanted_book', w, e=ench_)
PH = 'Placeholder model until a rod pack is added'
def fx(c, **k): return dict(c, fixed_tier=True, **k)


BASE = dict(sword='netherite_sword', axe='netherite_axe', pick='netherite_pickaxe', shovel='netherite_shovel', hoe='netherite_hoe',
            spear='netherite_spear', mace='mace', bow='bow', rod='fishing_rod')
DEF_E = dict(
    sword={'sharpness': 6, 'looting': 3, 'sweeping_edge': 3, 'unbreaking': 3, 'mending': 1},
    axe={'sharpness': 6, 'efficiency': 5, 'unbreaking': 3, 'mending': 1},
    pick={'efficiency': 5, 'fortune': 3, 'unbreaking': 3, 'mending': 1},
    shovel={'efficiency': 5, 'unbreaking': 3, 'mending': 1},
    hoe={'efficiency': 5, 'fortune': 3, 'unbreaking': 3, 'mending': 1},
    spear={'sharpness': 5, 'unbreaking': 3, 'mending': 1},
    mace={'density': 5, 'breach': 4, 'wind_burst': 3, 'unbreaking': 3, 'mending': 1},
    bow={'power': 5, 'punch': 2, 'flame': 1, 'infinity': 1, 'unbreaking': 3},
    rod={'luck_of_the_sea': 4, 'lure': 3, 'unbreaking': 3, 'mending': 1})
def W(kind, model, name, color, w=6, aura=None, ab=None, lore=None, e=None):
    ee = dict(DEF_E[kind]); ee.update(e or {})
    rar = 'Common' if w >= 8 else 'Uncommon' if w >= 5 else 'Rare' if w >= 3 else 'Epic'
    return custom(BASE[kind], name, color, model, ench_=ee, ab=ab, lore=lore, w=w, aura=aura, rar=rar)
def SET(prefix, label, color, tier, names, w=6, flat_helmet=True):
    pcs = armor(prefix, label, color, 'netherite', w, tier=tier, flat_helmet=flat_helmet)
    for p_, n_ in zip(pcs, names): p_['name'] = f'{label} {n_}'
    rar = 'Common' if w >= 8 else 'Uncommon' if w >= 5 else 'Rare' if w >= 3 else 'Epic'
    return dict(kind='set', name=f'{label} Set', color=color, pieces=pcs, w=w, rar=rar)
CRATE_AURA = {'Nitro Booster Crate': 'frost', 'Arsenal Crate': 'fire', 'Void Reaver Crate': 'void', 'Crusader Crate': 'crusader',
              'Angel Crate': 'holy', 'Abyss Crate': 'water', 'Vote Crate': None}
def named(pcs, names):
    lab = pcs[0]['name'].rsplit(' ', 1)[0]
    for p_, n_ in zip(pcs, names): p_['name'] = f'{lab} {n_}'
    return pcs


SPECS = {
    # VOTE is the ONLY crate that may contain golden apples and totems of undying
    'VoteCrate': ('Vote Crate', dict(custom('netherite_sword', 'Netherite Sword', 'gold', None, ench_={'sharpness': 10, 'fire_aspect': 2, 'looting': 3, 'sweeping_edge': 3, 'knockback': 2, 'unbreaking': 3, 'mending': 1}, mlore='Sharpness X · maxed enchants · unbreakable', aura='holy'), nobase=True), [
        *iron_armor('iron', 2, 0, 7),
        vanilla('iron_sword', 8, e={'sharpness': 2, 'unbreaking': 2}),
        vanilla('iron_pickaxe', 8, e={'efficiency': 3, 'unbreaking': 2}),
        vanilla('iron_shovel', 6, e={'efficiency': 3, 'unbreaking': 2}),
        vanilla('iron_axe', 6, e={'sharpness': 2, 'efficiency': 3, 'unbreaking': 2}),
        vanilla('diamond_sword', 3, e={'sharpness': 3, 'unbreaking': 3}),
        vanilla('diamond_pickaxe', 3, e={'efficiency': 4, 'unbreaking': 3}),
        vanilla('fishing_rod', 7, e={'luck_of_the_sea': 3, 'lure': 3, 'unbreaking': 3}),
        vanilla('golden_apple', 7, 3), vanilla('totem_of_undying', 3),
        book({'efficiency': 4}, 5), book({'unbreaking': 3}, 5), book({'protection': 3}, 4),
        vanilla('iron_ingot', 8, 16), vanilla('diamond', 6, 4), vanilla('emerald', 6, 8),
        vanilla('experience_bottle', 8, 16), vanilla('cooked_beef', 8, 24), vanilla('ender_pearl', 5, 8)], 0.1),
    'NitroCrate': ('Nitro Booster Crate', custom('netherite_sword', 'Nocturne, Blade of the Moonless Night', 'dark_purple', 'fw_nocturne', ab='void', lore='Forged when the moon forgot to rise'), [
        *named(armor('anglerfish', 'Deepglow', 'aqua', 'netherite', 7, tier=(5, 4)), ('Crown', 'Carapace', 'Greaves', 'Treads')),
        custom('diamond_sword', 'Amethyst Greatblade', 'light_purple', 'fw_amethyst_greatblade', ab='storm', ench_={'sharpness': 5, 'unbreaking': 3, 'looting': 2}, lore='Cut from a geode that never stopped growing', w=8),
        custom('diamond_pickaxe', 'Amethyst Greatpick', 'light_purple', 'fw_amethyst_greatpick', ab='storm', ench_={'efficiency': 5, 'fortune': 3, 'unbreaking': 3}, lore='Crystal that sings through ore', w=8),
        custom('elytra', 'Rosewing Elytra', 'light_purple', None, ench_={'unbreaking': 3, 'mending': 1}, lore='Wings for those who boost the realm', w=3),
        book({'mending': 1}, 5), book({'fortune': 3}, 4), book({'protection': 4}, 4),
        vanilla('diamond', 8, 8), vanilla('netherite_scrap', 5, 4), vanilla('emerald', 6, 16),
        vanilla('experience_bottle', 8, 32), vanilla('firework_rocket', 6, 32), vanilla('ender_pearl', 6, 16), vanilla('cooked_beef', 6, 32)], 1),
    'ArsenalCrate': ('Arsenal Crate', custom('netherite_sword', 'Phoenix Grace, Ember of Rebirth', 'gold', 'bm_pheonix_grace', ab='fire', lore='It burned, it fell, it rose again'), [
        *named(armor('sanguine', 'Sanguine', 'dark_red', 'netherite', 7, tier=(8, 6), flat_helmet=False), ('Horned Hat', 'Cuirass', 'Legguards', 'Boots')),
        custom('diamond_sword', 'Flamberge', 'gold', 'fw_flamberge', ench_={'sharpness': 6, 'unbreaking': 3, 'looting': 2, 'fire_aspect': 2}, ab='fire', lore='A flame-shaped blade that never cools', w=8),
        custom('diamond_axe', 'Gilded Phoenix Greataxe', 'gold', 'fw_gilded_phoenix_greataxe', ench_={'sharpness': 6, 'efficiency': 5, 'unbreaking': 3}, ab='fire', lore='Reborn at every swing', w=7),
        book({'sharpness': 5}, 4), book({'looting': 3}, 4), book({'fire_protection': 4}, 4),
        vanilla('netherite_ingot', 4), vanilla('netherite_scrap', 6, 4), vanilla('blaze_rod', 6, 16),
        vanilla('obsidian', 5, 32), vanilla('arrow', 6, 32), vanilla('experience_bottle', 7, 32)], 1),
    'VoidReaverCrate': ('Void Reaver Crate', custom('netherite_sword', 'Soulrender, Reaper of the Hollow Void', 'dark_purple', 'bm_soulrender', ab='void', lore='Every soul it takes, it remembers'), [
        *named(armor('battlemage_void', 'Voidweaver', 'light_purple', 'netherite', 7, tier=(7, 5), flat_helmet=False), ('Hat', 'Robe', 'Leggings', 'Boots')),
        custom('mace', 'Gravebell Mace', 'light_purple', 'gravebell_mace', ench_={'density': 5, 'breach': 4, 'wind_burst': 3, 'unbreaking': 3, 'mending': 1}, ab='void', lore='The bell tolls once per victim', w=3),
        custom('netherite_sword', 'Dreaded Blade', 'dark_purple', 'dreaded_blade', ench_={'sharpness': 6, 'unbreaking': 3, 'mending': 1}, ab='void', lore='It hums with something that should not wake', w=3),
        book({'mending': 1}, 4), book({'sharpness': 5}, 3),
        vanilla('netherite_ingot', 5, 2), vanilla('ender_pearl', 7, 16), vanilla('shulker_shell', 5, 4), vanilla('obsidian', 5, 32), vanilla('experience_bottle', 6, 32)], 1),
    'CrusaderCrate': ('Crusader Crate', custom('netherite_sword', 'Excalibur, Oath of the First King', 'gold', 'bm_true_excalibur', ab='holy', lore='Drawn only by the worthy'), [
        *named(armor('oathsworn_templar', 'Oathsworn', 'white', 'netherite', 7, tier=(10, 10), flat_helmet=False), ('Great Helm', 'Surcoat', 'Chausses', 'Sabatons')),
        (custom('netherite_sword', "Crusader's Oathblade", 'white', 'crusader_greatsword', ench_=dict(MYTHIC_BASE, sharpness=6), ab='holy', lore='Sworn to the last crusade', w=10)),
        (custom('netherite_axe', "Crusader's Battleaxe", 'white', 'fw_iron_battle_axe', ab='holy', ench_={'sharpness': 6, 'efficiency': 5, 'unbreaking': 3, 'mending': 1}, lore='For the heretics and the hardwood', w=8)),
        book({'mending': 1}, 5), book({'sharpness': 5}, 4), book({'protection': 4}, 4),
        vanilla('netherite_ingot', 5, 2), vanilla('diamond_block', 4), vanilla('ender_pearl', 6, 16), vanilla('experience_bottle', 6, 32), vanilla('cooked_beef', 5, 32)], 1),
    'AngelCrate': ('Angel Crate', custom('netherite_sword', 'Sunbreak, Wrath of the Seraphim', 'yellow', 'bm_sunbreak', ab='holy', lore='Where it falls, the dawn follows'), [
        *named(armor('reverent_warplate', 'Reverent', 'yellow', 'netherite', 7, tier=(10, 10), flat_helmet=False), ('Warhelm', 'Warplate', 'Greaves', 'Sabatons')),
        (custom('netherite_sword', 'Divine Justice', 'aqua', 'bm_divine_justice', ench_=dict(MYTHIC_BASE, sharpness=6), ab='holy', lore='Judgement given steel', w=10)),
        (custom('netherite_spear', 'Heavenly Partisan', 'aqua', 'fw_heavenly_partisan', ench_={'sharpness': 6, 'unbreaking': 3, 'mending': 1}, ab='holy', lore='Thrown by a hand you never see', w=8)),
        book({'mending': 1}, 5), book({'unbreaking': 3}, 4), book({'protection': 4}, 4),
        vanilla('netherite_ingot', 5, 2), vanilla('diamond_block', 4), vanilla('experience_bottle', 6, 32), vanilla('ender_pearl', 6, 16), vanilla('firework_rocket', 5, 32)], 1),
    'AbyssCrate': ('Abyss Crate', dict(custom('trident', 'Leviathan Fang', 'aqua', ench_={'impaling': 7, 'loyalty': 3, 'channeling': 1, 'unbreaking': 3, 'mending': 1, 'looting': 3}, ab='storm', lore='Pulled from something that was still hungry'), nobase=True), [
        *named(armor('heavenly_rose', 'Coralbloom', 'light_purple', 'netherite', 6, tier=(3, 3)), ('Crown', 'Breastplate', 'Greaves', 'Sabatons')),
        custom('diamond_sword', 'Azure Greatsword', 'aqua', 'fw_azure_greatsword', ab='storm', ench_={'sharpness': 4, 'unbreaking': 3}, lore='Tide-forged and sea-cold', w=6),
        custom('diamond_axe', 'Azure Greataxe', 'aqua', 'fw_azure_greataxe', ab='storm', ench_={'sharpness': 4, 'efficiency': 4, 'unbreaking': 3}, w=5),
        book({'depth_strider': 3}, 4), book({'respiration': 3}, 4), book({'loyalty': 3}, 3),
        vanilla('prismarine_shard', 7, 16), vanilla('sea_lantern', 6, 8), vanilla('nautilus_shell', 5, 2), vanilla('heart_of_the_sea', 3),
        vanilla('diamond', 7, 4), vanilla('experience_bottle', 8, 16), vanilla('cooked_salmon', 7, 32)], 1),
}

NEW = {
    'AbyssCrate': dict(color='#3fa7ff', name='Abyss Crate', slot=31, item='prismarine', model='crate_abyss', key='key_abyss',
                       keyname='Abyss Key', keylore='A pearl from the deep opens the Abyss Crate.', keyitem='heart_of_the_sea',
                       lore='Anglerfish armour and treasures of the deep.', glass='cyan_stained_glass_pane', sound='block.amethyst_block.chime',
                       holo2='<gray>Anglerfish set · Leviathan Fang 1%', bc='is opening an'),
    'CrusaderCrate': dict(color='#e8d9a8', name='Crusader Crate', slot=20, item='lodestone', model='crate_crusader', key='key_crusader',
                          keyname='Crusader Key', keylore='Sworn steel opens the Crusader Crate.', keyitem='gold_nugget',
                          lore='Templar steel and holy blades.', glass='white_stained_glass_pane', sound='item.armor.equip_netherite',
                          holo2='<gray>Templar set · Excalibur 1%', bc='is opening a'),
    'AngelCrate': dict(color='#9fe3ff', name='Angel Crate', slot=24, item='beacon', model='crate_angel', key='key_angel',
                       keyname='Angel Key', keylore='A feather of light opens the Angel Crate.', keyitem='feather',
                       lore='Armour of the Reverent host.', glass='light_blue_stained_glass_pane', sound='block.amethyst_block.chime',
                       holo2='<gray>Reverent set · Sunbreak 1%', bc='is opening an'),
}


def header(c):
    col = c['color']
    return f'''Crate:
  CrateType: CSGO
  StartingKeys: 0
  RequiredKeys: 1
  Max-Mass-Open: 36
  InGUI: true
  Slot: {c['slot']}
  OpeningBroadCast: true
  BroadCast: "%prefix%<bold><{col}>%player%</bold><reset> <gray>{c['bc']} <bold><{col}>{c['name']}."
  opening-command:
    toggle: false
    commands:
      - "put your command here."
  sound:
    cycle-sound:
      toggle: true
      value: "{c['sound']}"
      volume: 0.6
      pitch: 1.4
    click-sound:
      toggle: true
      value: "ui.button.click"
      volume: 1.0
      pitch: 1.0
    stop-sound:
      toggle: true
      value: "ui.toast.challenge_complete"
      volume: 1.0
      pitch: 1.0
  Prize-Message:
    - "<gray>You have won <{col}>%reward% <gray>from <{col}>%crate%."
  Prize-Commands: []
  Settings:
    Tracking-Crate-Opening: true
    Knock-Back: true
    Disabled-Worlds: []
    Requirements:
      Key:
        Sound:
          Toggle: true
          Name: "entity.villager.no"
    Broadcast:
      Toggle: false
      Messages:
        - "<{col}>%player% won <white>%reward%<{col}> from the {c['name']}!"
      Permission: ""
  Item: "{c['item']}"
  Model:
    Namespace: "framed"
    Id: "{c['model']}"
  Custom-Model-Data: -1
  Glowing: "add_glow"
  Name: "<bold><{col}>{c['name']}</bold>"
  Lore:
    - "<gray>{c['lore']}"
    - "<gray>You have <gold>%keys% keys<gray>."
    - "<gray>(<yellow>!<gray>) Right click to view rewards."
  Preview:
    Name: "<{col}>{c['name']} Preview"
    Toggle: true
    Rows: 6
    Glass:
      Toggle: true
      Name: " "
      Item: "{c['glass']}"
  PhysicalKey:
    Name: "<bold><{col}>{c['keyname']}</bold>"
    Lore:
      - "<gray>{c['keylore']}"
    Item: "{c['keyitem']}"
    Model:
      Namespace: "framed"
      Id: "{c['key']}"
    Glowing: "add_glow"
  Hologram:
    Toggle: true
    Height: 1.5
    Range: 8
    Update-Interval: -1
    Color: "transparent"
    TextShadow: false
    Message:
      - "<bold><{col}>{c['name']}</bold>"
      - "{c['holo2']}"
'''


for f, (crate, mythic, fill, mp) in SPECS.items():
    pr = prizes(crate, mythic, fill, mp)
    open(f'{OUT}/{f}.prizes.yml', 'w').write(pr)
    if f in NEW:
        open(f'{OUT}/{f}.yml', 'w').write(header(NEW[f]) + pr)
print(sorted(os.listdir(OUT)))
