#!/usr/bin/env python3
"""Generates Orogen's data files from vanilla 1.21.11 data.

Usage (from orogen/):
  unzip minecraft-extracted_server.jar 'data/minecraft/*' -d /tmp/vanilla
  python3 -I tools/generate.py /tmp/vanilla/data/minecraft

Direction:
  terrain  - Big Globe / Lithosphere: continental scale, plate-boundary mountain belts
             (stronger on active coasts), mid-ocean ridges and trenches, 3D crags,
             taller world (top y=384), wavy rock strata.
  biomes   - Still Life: vanilla look, calm palette, extra ground detail
             (boulders, fallen logs, leaf litter, bushes, scree, podzol/coarse dirt patches).
"""
import json, os, sys, glob

VAN = sys.argv[1]                     # .../data/minecraft
OUT = 'src/main/resources/'
D = OUT + 'data/orogen/'
W = D + 'worldgen/'
LB = 'minecraft:overworld_large_biomes/'

def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(json.dumps(obj, indent=2) + '\n')

def load(rel):
    with open(os.path.join(VAN, rel)) as f:
        return json.load(f)

add = lambda a, b: {"type": "minecraft:add", "argument1": a, "argument2": b}
mul = lambda a, b: {"type": "minecraft:mul", "argument1": a, "argument2": b}
sq = lambda a: {"type": "minecraft:square", "argument": a}
cube = lambda a: {"type": "minecraft:cube", "argument": a}
ab = lambda a: {"type": "minecraft:abs", "argument": a}
cl = lambda a, lo, hi: {"type": "minecraft:clamp", "input": a, "min": lo, "max": hi}
nz = lambda n, s, ys=0.0: {"type": "minecraft:noise", "noise": n, "xz_scale": s, "y_scale": ys}
# Domain warp with our own low-frequency noise (~2000-block wavelength).
# Shift is in noise units (blocks * xz_scale). Vanilla shift_x changes every ~30 blocks:
# amplifying it scrambled the noise into needle spikes (fixed in 1.4.1).
WARP = lambda axis: {"type": "minecraft:noise", "noise": f"orogen:warp_{axis}", "xz_scale": 0.25, "y_scale": 0.0}
wn = lambda n, s, w: {"type": "minecraft:shifted_noise", "noise": n, "xz_scale": s, "y_scale": 0.0,
                      "shift_x": mul(w, WARP('x')), "shift_y": 0.0, "shift_z": mul(w, WARP('z'))}
cache = lambda a: {"type": "minecraft:cache_2d", "argument": a}
# 1 at x == c, 0 at |x - c| >= 1/k
band = lambda x, c, k: cl(add(1.0, mul(-1.0, ab(mul(k, add(x, -c))))), 0.0, 1.0)

def walk(o, old, new):
    if isinstance(o, dict):
        if o == old: return new
        return {k: walk(v, old, new) for k, v in o.items()}
    if isinstance(o, list): return [walk(v, old, new) for v in o]
    return new if o == old else o

# ================================================================ world height
MIN_Y, HEIGHT = -64, 704            # top = 640 (vanilla 320)
TOP = MIN_Y + HEIGHT
dt = load('dimension_type/overworld.json')
dt['height'] = dt['logical_height'] = HEIGHT
dt['min_y'] = MIN_Y
dump(D + 'dimension_type/overworld_tall.json', dt)

# ================================================================ noises
for name, first, amps in [('boundary', -10, [1.0, 1.0, 0.5, 0.25]), ('detail', -6, [1.0, 0.5, 0.5]),
                          ('hills', -7, [1.0, 1.0, 0.5]), ('river', -9, [1.0, 1.0, 0.5]),
                          ('crag', -5, [1.0, 0.5, 0.25]), ('strata', -6, [1.0, 1.0]),
                          ('warp_x', -9, [1.0, 0.5]), ('warp_z', -9, [1.0, 0.5])]:
    dump(W + f'noise/{name}.json', {"firstOctave": first, "amplitudes": amps})

# ================================================================ terrain
CONT, ERO = LB + 'continents', LB + 'erosion'
def df(name, o): dump(W + f'density_function/{name}.json', o)
for old in ('plateaus', 'canyons'):
    p = W + f'density_function/{old}.json'
    if os.path.exists(p): os.remove(p)

# Vanilla depth gradient stops at y=320 (flat walls above). Same slope, extended to the new top.
SLOPE = 3.0 / 384
VGRAD = {"type": "minecraft:y_clamped_gradient", "from_value": 1.5, "from_y": -64, "to_value": -1.5, "to_y": 320}
GRAD = {"type": "minecraft:y_clamped_gradient", "from_value": 1.5, "from_y": MIN_Y,
        "to_value": round(1.5 - SLOPE * HEIGHT, 6), "to_y": TOP}
df('depth', add(GRAD, LB + 'offset'))

df('land_mask', cl(add(0.5, mul(4.0, CONT)), 0.0, 1.0))
df('ocean_mask', add(1.0, mul(-1.0, "orogen:land_mask")))
# plate boundaries: one warped ridge field shared by mountains, ocean ridges and trenches
ridge = cl(add(1.0, mul(-1.0, ab(mul(3.0, wn("orogen:boundary", 0.1, 40.0))))), 0.0, 1.0)
df('plate_ridge', cache(cube(ridge)))
# active margins: belts are ~60% taller near coasts (Andes-style), lower deep inland
df('coast_boost', add(1.0, mul(0.6, band(CONT, 0.05, 6.0))))
amp = mul(add(0.7, mul(-0.3, ERO)), "orogen:coast_boost")
# ridged detail (1-|n|): arêtes and valleys aligned with the belt instead of vanilla's random spikes
ridged = cl(add(1.0, mul(-1.0, ab(mul(2.0, nz("orogen:detail", 0.5))))), 0.0, 1.0)
df('ranges', mul("orogen:land_mask", mul(amp, mul(2.6, mul("orogen:plate_ridge", add(0.6, mul(0.5, ridged)))))))
# smooth 0..1 elevation signal for biome placement (no detail noise -> clean biome borders)
df('relief', cache(cl(mul("orogen:land_mask", mul("orogen:plate_ridge", "orogen:coast_boost")), 0.0, 1.0)))
df('hills', mul("orogen:land_mask", mul(add(0.5, mul(-0.5, ERO)), mul(0.22, nz("orogen:hills", 0.5)))))
# oceans: mid-ocean ridges in open ocean, trenches just off continental margins
df('ocean_floor', mul("orogen:plate_ridge",
                      add(mul(0.25, mul("orogen:ocean_mask", cl(mul(-2.0, add(CONT, 0.45)), 0.0, 1.0))),
                          mul(-0.45, band(CONT, -0.3, 8.0)))))
rn = ab(wn("orogen:river", 0.2, 25.0))
narrow = cl(add(1.0, mul(-40.0, rn)), 0.0, 1.0)
wide = cl(add(1.0, mul(-6.0, rn)), 0.0, 1.0)
lowland = add(1.0, mul(-1.0, cl(mul(2.0, "orogen:ranges"), 0.0, 1.0)))
df('river_mask', mul("orogen:land_mask", mul(lowland, narrow)))
df('rivers', mul(-1.0, mul("orogen:land_mask", mul(lowland, add(mul(0.4, narrow), mul(0.2, sq(wide)))))))
df('height', cache(add(add("orogen:ranges", "orogen:hills"), add("orogen:rivers", "orogen:ocean_floor"))))
# 3D crags: cliffs and overhangs on mountain flanks only (terrain shape, not biomes)
df('crags', mul(cl(mul(2.0, "orogen:relief"), 0.0, 1.0), mul(0.06, nz("orogen:crag", 1.0, 0.5))))
H = add("orogen:depth", "orogen:height")
sc = walk(load('worldgen/density_function/overworld_large_biomes/sloped_cheese.json'), LB + 'depth', add(H, "orogen:crags"))
sc = walk(sc, LB + 'jaggedness', 0.0)   # vanilla jagged spikes ignore our belts -> removed
df('sloped_cheese', sc)

# ================================================================ noise settings
ns = load('worldgen/noise_settings/large_biomes.json')
ns['noise']['min_y'], ns['noise']['height'] = MIN_Y, HEIGHT
ns = walk(ns, LB + 'sloped_cheese', "orogen:sloped_cheese")
# top slide: vanilla flattens everything above 240-256 -> move to the new top
OLD_SLIDE = {"type": "minecraft:y_clamped_gradient", "from_value": 1.0, "from_y": 240, "to_value": 0.0, "to_y": 256}
ns = walk(ns, OLD_SLIDE, dict(OLD_SLIDE, from_y=TOP - 24, to_y=TOP - 8))
r = ns['noise_router']
r['depth'] = H
r['erosion'] = cl(add(ERO, mul(-1.5, "orogen:relief")), -1.0, 1.0)
r['temperature'] = cl(add(r['temperature'], mul(-0.9, "orogen:relief")), -1.0, 1.0)      # lapse rate
r['vegetation'] = cl(add(r['vegetation'], mul(-0.5, cl(add(CONT, -0.3), 0.0, 1.0))), -1.0, 1.0)  # dry interiors
r['ridges'] = cl(add(mul(0.4, "minecraft:overworld/ridges"),
                     add("orogen:relief", mul(-2.0, "orogen:river_mask"))), -1.0, 1.0)
psl = walk(r['preliminary_surface_level'], LB + 'offset', add(LB + 'offset', "orogen:height"))
psl = walk(psl, VGRAD, GRAD)
psl['upper_bound'] = float(TOP)   # vanilla estimate caps at 320 and ignores our height
r['preliminary_surface_level'] = psl

# ---------------------------------------------------------------- surface rules
def stone_depth(offset): return {"type": "minecraft:stone_depth", "add_surface_depth": False, "offset": offset,
                                  "secondary_depth_range": 0, "surface_type": "floor"}
def biome_is(*b): return {"type": "minecraft:biome", "biome_is": ['orogen:' + x for x in b]}
def block(n): return {"type": "minecraft:block", "result_state": {"Name": "minecraft:" + n}}
def cond(c, t): return {"type": "minecraft:condition", "if_true": c, "then_run": t}
def noise_th(lo, hi, n="minecraft:surface"): return {"type": "minecraft:noise_threshold", "noise": n,
                                                     "min_threshold": lo, "max_threshold": hi}
def y_above(y, m=0): return {"type": "minecraft:y_above", "anchor": {"absolute": y},
                             "surface_depth_multiplier": m, "add_stone_depth": False}
NOT = lambda c: {"type": "minecraft:not", "invert": c}
STEEP = {"type": "minecraft:steep"}
DRY = {"type": "minecraft:water", "offset": 0, "surface_depth_multiplier": 0, "add_stone_depth": False}
seq = lambda *s: {"type": "minecraft:sequence", "sequence": list(s)}
scree = seq(cond(noise_th(0.3, 1.0), block("gravel")), cond(noise_th(-1.0, -0.6), block("andesite")), block("stone"))
patch = lambda blk, lo, hi: cond(stone_depth(0), cond(DRY, cond(noise_th(lo, hi), block(blk))))
custom_surface = [
    cond(biome_is("glacier_peaks", "alpine_tundra"),
         seq(cond(STEEP, scree), cond(stone_depth(0), block("snow_block")))),
    cond(biome_is("rocky_peaks"), cond(stone_depth(3), scree)),
    cond(biome_is("alpine_meadow", "highlands", "montane_forest"), cond(STEEP, cond(stone_depth(2), scree))),
    cond(biome_is("hot_desert"),
         seq(cond(stone_depth(0), block("sand")), cond(stone_depth(4), block("sandstone")))),
    cond(biome_is("boreal_forest", "temperate_rainforest"),
         seq(patch("podzol", 0.25, 0.9), patch("coarse_dirt", -0.9, -0.6))),
    cond(biome_is("mediterranean_scrub", "dry_savanna", "cold_steppe"), patch("coarse_dirt", -0.9, -0.45)),
    cond(biome_is("wetland"), patch("mud", 0.2, 0.9)),
]
above = ns['surface_rule']['sequence'][1]['then_run']['sequence']
above[0:0] = custom_surface
# rock strata: thin wavy bands in exposed stone (cliffs, caves). Calm palette.
PATTERN = [(7, 'andesite'), (2, 'tuff'), (7, 'andesite'), (2, 'calcite')]
LAYERS, y, i = [], 52, 0
while y < TOP - 40:
    t, blk = PATTERN[i % 4]
    LAYERS.append((y, y + t, blk))
    y += 20 + (i * 7) % 9; i += 1
strata = []
for i, (lo, hi, blk) in enumerate(LAYERS):
    rule = cond(y_above(lo, 2), cond(NOT(y_above(hi, 2)), block(blk)))
    strata.append(cond(noise_th(-0.35, 1.0, "orogen:strata"), rule) if i % 2 else rule)
ns['surface_rule']['sequence'].insert(2, cond(y_above(40), seq(*strata)))
dump(W + 'noise_settings/orogen.json', ns)

# ================================================================ decoration features
dump(W + 'configured_feature/andesite_boulder.json', {"type": "minecraft:forest_rock", "config": {"state": {"Name": "minecraft:andesite"}}})
dump(W + 'configured_feature/mossy_boulder.json', {"type": "minecraft:forest_rock", "config": {"state": {"Name": "minecraft:mossy_cobblestone"}}})
def placed(name, feature, rarity):
    dump(W + f'placed_feature/{name}.json', {"feature": feature, "placement": [
        {"type": "minecraft:rarity_filter", "chance": rarity}, {"type": "minecraft:in_square"},
        {"type": "minecraft:heightmap", "heightmap": "MOTION_BLOCKING"}, {"type": "minecraft:biome"}]})
placed('boulders_sparse', 'orogen:andesite_boulder', 6)
placed('boulders_common', 'orogen:andesite_boulder', 2)
placed('mossy_boulders', 'orogen:mossy_boulder', 3)

# ================================================================ trees (taller, bare lower trunks, broad crowns)
def setp(o, path, v):
    for k in path[:-1]: o = o[k]
    o[path[-1]] = v
U = lambda lo, hi: {"type": "minecraft:uniform", "min_inclusive": lo, "max_inclusive": hi}
SAPLING = {'spruce': 'spruce_sapling', 'oak': 'oak_sapling', 'birch': 'birch_sapling'}
def tree(name, src, sapling, changes):
    c = load(f'worldgen/configured_feature/{src}.json')
    for path, v in changes.items():
        setp(c['config'], path.split('.'), v)
    dump(W + f'configured_feature/{name}.json', c)
    dump(W + f'placed_feature/{name}_checked.json', {"feature": f"orogen:{name}", "placement": [
        {"type": "minecraft:block_predicate_filter", "predicate": {"type": "minecraft:would_survive",
         "state": {"Name": f"minecraft:{sapling}", "Properties": {"stage": "0"}}}}]})
tree('tall_spruce', 'spruce', 'spruce_sapling', {
    'trunk_placer.base_height': 12, 'trunk_placer.height_rand_a': 6, 'trunk_placer.height_rand_b': 3,
    'foliage_placer.radius': U(2, 3), 'foliage_placer.trunk_height': U(4, 7)})
tree('tall_pine', 'pine', 'spruce_sapling', {
    'trunk_placer.base_height': 14, 'trunk_placer.height_rand_a': 6,
    'foliage_placer.height': U(5, 8), 'foliage_placer.radius': U(1, 2)})
tree('old_oak', 'fancy_oak_leaf_litter', 'oak_sapling', {
    'trunk_placer.base_height': 7, 'trunk_placer.height_rand_a': 9, 'foliage_placer.height': 5})
tree('mature_oak', 'oak_leaf_litter', 'oak_sapling', {
    'trunk_placer.base_height': 6, 'trunk_placer.height_rand_a': 3, 'foliage_placer.height': 4})
tree('tall_birch', 'birch_leaf_litter', 'birch_sapling', {
    'trunk_placer.base_height': 9, 'trunk_placer.height_rand_a': 4, 'foliage_placer.height': 4})
def forest(ratio, factor, offset):   # patchy density with natural clearings
    return {"type": "minecraft:noise_based_count", "noise_to_count_ratio": ratio,
            "noise_factor": factor, "noise_offset": offset}
def sparse(chance): return {"type": "minecraft:rarity_filter", "chance": chance}
# biome: (count placement, [(tree, chance)...], default tree). Biomes not listed keep vanilla trees.
TREES = {
 'boreal_forest':    (forest(10, 160.0, 0.5), [('tall_spruce', 0.55), ('tall_pine', 0.6)], 'tall_birch'),
 'montane_forest':   (forest(7, 160.0, 0.3), [('tall_pine', 0.5)], 'tall_spruce'),
 'deciduous_forest': (forest(10, 160.0, 0.45), [('old_oak', 0.3), ('tall_birch', 0.25)], 'mature_oak'),
 'oak_woodland':     (forest(3, 200.0, 0.0), [('old_oak', 0.5)], 'mature_oak'),
 'alpine_meadow':    (sparse(4), [], 'tall_spruce'),
 'highlands':        (sparse(6), [], 'tall_pine'),
 'prairie':          (sparse(20), [], 'old_oak'),
 'cold_steppe':      (sparse(24), [], 'tall_pine'),
}
for b, (count, mix, default) in TREES.items():
    dump(W + f'configured_feature/trees_{b}.json', {"type": "minecraft:random_selector", "config": {
        "features": [{"feature": f"orogen:{t}_checked", "chance": c} for t, c in mix],
        "default": f"orogen:{default}_checked"}})
    dump(W + f'placed_feature/trees_{b}.json', {"feature": f"orogen:trees_{b}", "placement": [
        count, {"type": "minecraft:in_square"}, {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 0},
        {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"}, {"type": "minecraft:biome"}]})

# ================================================================ biomes
# name: (vanilla source, overrides, display name, extra features)
BIOMES = {
 'glacier_peaks':       ('frozen_peaks', dict(temperature=-0.7), 'Glacier Peaks', []),
 'rocky_peaks':         ('stony_peaks', {}, 'Rocky Peaks', ['boulders_common']),
 'alpine_tundra':       ('snowy_slopes', dict(temperature=-0.3), 'Alpine Tundra', ['boulders_sparse']),
 'alpine_meadow':       ('meadow', dict(grass='#8fb84a', foliage='#79a83c'), 'Alpine Meadow', ['boulders_sparse']),
 'montane_forest':      ('windswept_forest', {}, 'Montane Forest', ['mossy_boulders', 'fallen_spruce_tree', 'patch_large_fern']),
 'highlands':           ('windswept_hills', dict(grass='#9aa85a'), 'Highlands', ['boulders_common', 'patch_bush']),
 'tundra':              ('snowy_plains', {}, 'Tundra', ['boulders_sparse']),
 'boreal_forest':       ('taiga', dict(grass='#7fa86b', foliage='#5f9a5b'), 'Boreal Forest', ['mossy_boulders', 'fallen_spruce_tree', 'patch_large_fern', 'patch_berry_common']),
 'cold_steppe':         ('plains', dict(temperature=0.1, grass='#9fae6b', foliage='#8da25a'), 'Cold Steppe', ['boulders_sparse', 'patch_bush']),
 'prairie':             ('plains', dict(grass='#a9bf5f', foliage='#96b04f'), 'Prairie', ['boulders_sparse', 'patch_bush', 'wildflowers_meadow']),
 'deciduous_forest':    ('forest', {}, 'Deciduous Forest', ['fallen_oak_tree', 'patch_leaf_litter', 'patch_bush', 'patch_firefly_bush_near_water']),
 'temperate_rainforest':('old_growth_spruce_taiga', dict(temperature=0.5, downfall=0.9, grass='#5f9f4f', foliage='#4f9040'), 'Temperate Rainforest', ['mossy_boulders', 'fallen_spruce_tree', 'patch_leaf_litter', 'patch_firefly_bush_near_water']),
 'wetland':             ('swamp', {}, 'Wetland', []),
 'mediterranean_scrub': ('savanna_plateau', dict(grass='#a4a851', foliage='#8c9c3b'), 'Mediterranean Scrub', ['boulders_sparse', 'patch_bush', 'patch_dry_grass_desert']),
 'oak_woodland':        ('birch_forest', dict(grass='#9ab85a'), 'Oak Woodland', ['fallen_oak_tree', 'patch_leaf_litter', 'patch_bush']),
 'subtropical_forest':  ('sparse_jungle', {}, 'Subtropical Forest', ['fallen_jungle_tree', 'patch_bush']),
 'hot_desert':          ('desert', {}, 'Hot Desert', ['patch_dry_grass_desert']),
 'dry_savanna':         ('savanna', dict(grass='#bdb25f', foliage='#aaa150'), 'Dry Savanna', ['boulders_sparse', 'patch_dry_grass_desert']),
 'tropical_rainforest': ('jungle', {}, 'Tropical Rainforest', ['fallen_jungle_tree']),
}
VEG = 9                                  # GenerationStep.Feature.VEGETAL_DECORATION
ref = lambda n: ('orogen:' + n) if n.startswith(('boulders', 'mossy')) else ('minecraft:' + n)
biome_data = {}
lang = {"generator.orogen.orogen": "Orogen (Realistic)"}
for name, (src, ov, disp, extra) in BIOMES.items():
    b = load(f'worldgen/biome/{src}.json')
    if 'temperature' in ov: b['temperature'] = ov['temperature']
    if 'downfall' in ov: b['downfall'] = ov['downfall']
    if 'grass' in ov: b['effects']['grass_color'] = ov['grass']
    if 'foliage' in ov: b['effects']['foliage_color'] = ov['foliage']
    b['_extra'] = [ref(e) for e in extra]
    if name in TREES:   # swap vanilla tree features for this biome's own mix, same position
        veg = b['features'][VEG]
        idx = [i for i, f in enumerate(veg) if f.startswith('minecraft:trees_')]
        veg[idx[0]] = f'orogen:trees_{name}'
        for i in reversed(idx[1:]): veg.pop(i)
    biome_data['orogen:' + name] = b
    lang[f'biome.orogen.{name}'] = disp
dump(OUT + 'assets/orogen/lang/en_us.json', lang)

# biome tags: custom biome joins every vanilla tag that lists its source biome
TAGS = os.path.join(VAN, 'tags/worldgen/biome')
for path in glob.glob(TAGS + '/**/*.json', recursive=True):
    vals = [v if isinstance(v, str) else v.get('id') for v in json.load(open(path))['values']]
    mine = [f'orogen:{n}' for n, (src, _, _, _) in BIOMES.items() if f'minecraft:{src}' in vals]
    if mine:
        dump(OUT + 'data/minecraft/tags/worldgen/biome/' + os.path.relpath(path, TAGS), {"values": mine})

# ================================================================ multi-noise biome source
R = lambda lo, hi=None: lo if hi is None else [lo, hi]
FULL = R(-1, 1)
def entry(biome, T=FULL, Hm=FULL, C=R(-0.11, 1), E=FULL, Dp=R(0, 1), Wd=R(-0.7, 0.4)):
    return {"biome": biome, "parameters": {"temperature": T, "humidity": Hm, "continentalness": C,
            "erosion": E, "depth": Dp, "weirdness": Wd, "offset": 0.0}}
O = lambda n: 'orogen:' + n
V = lambda n: 'minecraft:' + n
bl = []
bl += [entry(O('glacier_peaks'), T=R(-1, -0.3), Wd=R(0.65, 1)),
       entry(O('rocky_peaks'), T=R(-0.3, 1), Wd=R(0.65, 1)),
       entry(O('alpine_tundra'), T=R(-1, -0.3), Wd=R(0.4, 0.65)),
       entry(O('alpine_meadow'), T=R(-0.3, 0.3), Hm=R(-1, 0.2), Wd=R(0.4, 0.65)),
       entry(O('montane_forest'), T=R(-0.3, 0.3), Hm=R(0.2, 1), Wd=R(0.4, 0.65)),
       entry(O('highlands'), T=R(0.3, 1), Wd=R(0.4, 0.65))]
bl += [entry(O('tundra'), T=R(-1, -0.5)),
       entry(O('boreal_forest'), T=R(-0.5, -0.15), Hm=R(-0.3, 1)),
       entry(O('cold_steppe'), T=R(-0.5, -0.15), Hm=R(-1, -0.3)),
       entry(O('prairie'), T=R(-0.15, 0.25), Hm=R(-1, -0.35)),
       entry(O('deciduous_forest'), T=R(-0.15, 0.25), Hm=R(-0.35, 0.15), E=R(-1, 0.55)),
       entry(O('temperate_rainforest'), T=R(-0.15, 0.25), Hm=R(0.15, 1), E=R(-1, 0.55)),
       entry(O('wetland'), T=R(-0.15, 0.5), Hm=R(0.5, 1), E=R(0.55, 1)),
       entry(O('mediterranean_scrub'), T=R(0.25, 0.55), Hm=R(-1, -0.2)),
       entry(O('oak_woodland'), T=R(0.25, 0.55), Hm=R(-0.2, 0.3)),
       entry(O('subtropical_forest'), T=R(0.25, 0.55), Hm=R(0.3, 1)),
       entry(O('hot_desert'), T=R(0.55, 1), Hm=R(-1, -0.35)),
       entry(O('dry_savanna'), T=R(0.55, 1), Hm=R(-0.35, 0.2)),
       entry(O('tropical_rainforest'), T=R(0.55, 1), Hm=R(0.2, 1))]
bl += [entry(V('frozen_river'), T=R(-1, -0.45), Wd=R(-1, -0.7)),
       entry(V('river'), T=R(-0.45, 1), Wd=R(-1, -0.7))]
bl += [entry(V('stony_shore'), C=R(-0.19, -0.11), E=R(-1, -0.3), Wd=FULL),
       entry(V('snowy_beach'), T=R(-1, -0.45), C=R(-0.19, -0.11), E=R(-0.3, 1), Wd=FULL),
       entry(V('beach'), T=R(-0.45, 1), C=R(-0.19, -0.11), E=R(-0.3, 1), Wd=FULL)]
for deep, C in ((False, R(-0.455, -0.19)), (True, R(-1.05, -0.455))):
    names = (['deep_frozen_ocean', 'deep_cold_ocean', 'deep_ocean', 'deep_lukewarm_ocean', 'deep_lukewarm_ocean']
             if deep else ['frozen_ocean', 'cold_ocean', 'ocean', 'lukewarm_ocean', 'warm_ocean'])
    for n, T in zip(names, (R(-1, -0.45), R(-0.45, -0.15), R(-0.15, 0.2), R(0.2, 0.55), R(0.55, 1))):
        bl.append(entry(V(n), T=T, C=C, Wd=FULL))
bl.append(entry(V('mushroom_fields'), C=R(-1.2, -1.05), Wd=FULL))
bl += [entry(V('lush_caves'), Hm=R(0.7, 1), C=R(-1.2, 1), Dp=R(0.2, 0.9), Wd=FULL),
       entry(V('dripstone_caves'), C=R(0.8, 1), Dp=R(0.2, 0.9), Wd=FULL),
       entry(V('deep_dark'), C=R(-1.2, 1), E=R(-1, -0.375), Dp=1.1, Wd=FULL)]

# ---------------------------------------------------------------- add decorations without feature-order cycles
# Minecraft crashes ("Feature order cycle found") if two biomes list the same features in opposite order.
all_biomes = {}
for e in bl:
    n = e['biome']
    if n not in all_biomes:
        all_biomes[n] = biome_data[n] if n in biome_data else load(f"worldgen/biome/{n.split(':')[1]}.json")

def acyclic(step):
    edges = {}
    for b in all_biomes.values():
        lst = b['features'][step] if step < len(b['features']) else []
        for a, c in zip(lst, lst[1:]):
            edges.setdefault(a, set()).add(c)
    state = {}
    def dfs(u):
        state[u] = 1
        for v in edges.get(u, ()):
            if state.get(v) == 1 or (v not in state and not dfs(v)): return False
        state[u] = 2
        return True
    return all(dfs(u) for u in list(edges) if u not in state)

skipped = []
for n, b in biome_data.items():
    for f in b.pop('_extra'):
        if any(f in s for s in b['features']):
            continue
        b['features'][VEG].append(f)
        if not acyclic(VEG):
            b['features'][VEG].pop()
            skipped.append((n, f))
for n, b in biome_data.items():
    dump(W + f"biome/{n.split(':')[1]}.json", b)

preset = load('worldgen/world_preset/normal.json')
ow = preset['dimensions']['minecraft:overworld']
ow['type'] = 'orogen:overworld_tall'
ow['generator']['biome_source'] = {"type": "minecraft:multi_noise", "biomes": bl}
ow['generator']['settings'] = 'orogen:orogen'
dump(W + 'world_preset/orogen.json', preset)
print('ok:', len(BIOMES), 'custom biomes,', len(bl), 'biome-source entries; skipped (order cycle):', skipped)
