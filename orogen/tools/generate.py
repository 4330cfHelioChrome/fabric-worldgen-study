#!/usr/bin/env python3
"""Generates Orogen's data files from vanilla 1.21.11 data.

Usage (from orogen/):
  unzip minecraft-extracted_server.jar 'data/minecraft/*' -d /tmp/vanilla
  python3 -I tools/generate.py /tmp/vanilla/data/minecraft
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
nz = lambda n, s: {"type": "minecraft:noise", "noise": n, "xz_scale": s, "y_scale": 0.0}
wn = lambda n, s, w: {"type": "minecraft:shifted_noise", "noise": n, "xz_scale": s, "y_scale": 0.0,
                      "shift_x": mul(w, "minecraft:shift_x"), "shift_y": 0.0,
                      "shift_z": mul(w, "minecraft:shift_z")}

def walk(o, old, new):
    if isinstance(o, dict): return {k: walk(v, old, new) for k, v in o.items()}
    if isinstance(o, list): return [walk(v, old, new) for v in o]
    return new if o == old else o

# ---------------------------------------------------------------- noises
for name, first, amps in [('boundary', -10, [1.0, 1.0, 0.5, 0.25]), ('detail', -6, [1.0, 0.5, 0.5]),
                          ('hills', -7, [1.0, 1.0, 0.5]), ('river', -9, [1.0, 1.0, 0.5])]:
    dump(W + f'noise/{name}.json', {"firstOctave": first, "amplitudes": amps})

# ---------------------------------------------------------------- terrain (continental scale)
ERO = LB + 'erosion'
def df(name, o): dump(W + f'density_function/{name}.json', o)
df('land_mask', cl(add(0.5, mul(4.0, LB + 'continents')), 0.0, 1.0))
ridge = cl(add(1.0, mul(-1.0, ab(mul(3.0, wn("orogen:boundary", 0.1, 25.0))))), 0.0, 1.0)
amp = add(0.7, mul(-0.3, ERO))
df('ranges', mul("orogen:land_mask", mul(amp, mul(1.4, mul(cube(ridge), add(0.75, mul(0.35, nz("orogen:detail", 0.5))))))))
df('hills', mul("orogen:land_mask", mul(add(0.5, mul(-0.5, ERO)), mul(0.22, nz("orogen:hills", 0.5)))))
rn = ab(wn("orogen:river", 0.2, 25.0))
narrow = cl(add(1.0, mul(-40.0, rn)), 0.0, 1.0)
wide = cl(add(1.0, mul(-6.0, rn)), 0.0, 1.0)
lowland = add(1.0, mul(-1.0, cl(mul(2.0, "orogen:ranges"), 0.0, 1.0)))
df('river_mask', mul("orogen:land_mask", mul(lowland, narrow)))
df('rivers', mul(-1.0, mul("orogen:land_mask", mul(lowland, add(mul(0.4, narrow), mul(0.2, sq(wide)))))))
df('height', {"type": "minecraft:cache_2d", "argument": add("orogen:ranges", add("orogen:hills", "orogen:rivers"))})
H = add(LB + 'depth', "orogen:height")
df('sloped_cheese', walk(load('worldgen/density_function/overworld_large_biomes/sloped_cheese.json'), LB + 'depth', H))

# ---------------------------------------------------------------- noise settings
ns = load('worldgen/noise_settings/large_biomes.json')
ns = walk(ns, LB + 'sloped_cheese', "orogen:sloped_cheese")
r = ns['noise_router']
r['depth'] = H
r['erosion'] = cl(add(ERO, mul(-1.5, "orogen:ranges")), -1.0, 1.0)
r['temperature'] = cl(add(r['temperature'], mul(-0.9, "orogen:ranges")), -1.0, 1.0)   # lapse rate
r['ridges'] = cl(add(mul(0.4, "minecraft:overworld/ridges"),
                     add("orogen:ranges", mul(-2.0, "orogen:river_mask"))), -1.0, 1.0)  # weirdness drives biomes
r['preliminary_surface_level'] = walk(r['preliminary_surface_level'], LB + 'offset', add(LB + 'offset', "orogen:height"))

def stone_depth(offset): return {"type": "minecraft:stone_depth", "add_surface_depth": False, "offset": offset,
                                  "secondary_depth_range": 0, "surface_type": "floor"}
def biome_is(*b): return {"type": "minecraft:biome", "biome_is": list(b)}
def block(n): return {"type": "minecraft:block", "result_state": {"Name": n}}
def cond(c, t): return {"type": "minecraft:condition", "if_true": c, "then_run": t}
seq = lambda *s: {"type": "minecraft:sequence", "sequence": list(s)}
custom_surface = [
    cond(biome_is("orogen:glacier_peaks", "orogen:alpine_tundra"),
         seq(cond({"type": "minecraft:steep"}, block("minecraft:stone")),
             cond(stone_depth(0), block("minecraft:snow_block")))),
    cond(biome_is("orogen:rocky_peaks"), cond(stone_depth(3), block("minecraft:stone"))),
    cond(biome_is("orogen:hot_desert"),
         seq(cond(stone_depth(0), block("minecraft:sand")), cond(stone_depth(4), block("minecraft:sandstone")))),
]
above = ns['surface_rule']['sequence'][1]['then_run']['sequence']
above[0:0] = custom_surface
dump(W + 'noise_settings/orogen.json', ns)

# ---------------------------------------------------------------- biomes
# name: (vanilla source, overrides, display name)
BIOMES = {
 'glacier_peaks':       ('frozen_peaks', dict(temperature=-0.7), 'Glacier Peaks'),
 'rocky_peaks':         ('stony_peaks', {}, 'Rocky Peaks'),
 'alpine_tundra':       ('snowy_slopes', dict(temperature=-0.3), 'Alpine Tundra'),
 'alpine_meadow':       ('meadow', dict(grass='#8fb84a', foliage='#79a83c'), 'Alpine Meadow'),
 'montane_forest':      ('windswept_forest', {}, 'Montane Forest'),
 'highlands':           ('windswept_hills', dict(grass='#9aa85a'), 'Highlands'),
 'tundra':              ('snowy_plains', {}, 'Tundra'),
 'boreal_forest':       ('taiga', dict(grass='#7fa86b', foliage='#5f9a5b'), 'Boreal Forest'),
 'cold_steppe':         ('plains', dict(temperature=0.1, grass='#9fae6b', foliage='#8da25a'), 'Cold Steppe'),
 'prairie':             ('plains', dict(grass='#a9bf5f', foliage='#96b04f'), 'Prairie'),
 'deciduous_forest':    ('forest', {}, 'Deciduous Forest'),
 'temperate_rainforest':('old_growth_spruce_taiga', dict(temperature=0.5, downfall=0.9, grass='#5f9f4f', foliage='#4f9040'), 'Temperate Rainforest'),
 'wetland':             ('swamp', {}, 'Wetland'),
 'mediterranean_scrub': ('savanna_plateau', dict(grass='#a4a851', foliage='#8c9c3b'), 'Mediterranean Scrub'),
 'oak_woodland':        ('birch_forest', dict(grass='#9ab85a'), 'Oak Woodland'),
 'subtropical_forest':  ('sparse_jungle', {}, 'Subtropical Forest'),
 'hot_desert':          ('desert', {}, 'Hot Desert'),
 'dry_savanna':         ('savanna', dict(grass='#bdb25f', foliage='#aaa150'), 'Dry Savanna'),
 'tropical_rainforest': ('jungle', {}, 'Tropical Rainforest'),
}
lang = {"generator.orogen.orogen": "Orogen (Realistic)"}
for name, (src, ov, disp) in BIOMES.items():
    b = load(f'worldgen/biome/{src}.json')
    if 'temperature' in ov: b['temperature'] = ov['temperature']
    if 'downfall' in ov: b['downfall'] = ov['downfall']
    if 'grass' in ov: b['effects']['grass_color'] = ov['grass']
    if 'foliage' in ov: b['effects']['foliage_color'] = ov['foliage']
    dump(W + f'biome/{name}.json', b)
    lang[f'biome.orogen.{name}'] = disp
dump(OUT + 'assets/orogen/lang/en_us.json', lang)

# biome tags: custom biome joins every vanilla tag that lists its source biome
TAGS = os.path.join(VAN, 'tags/worldgen/biome')
for path in glob.glob(TAGS + '/**/*.json', recursive=True):
    vals = [v if isinstance(v, str) else v.get('id') for v in json.load(open(path))['values']]
    mine = [f'orogen:{n}' for n, (src, _, _) in BIOMES.items() if f'minecraft:{src}' in vals]
    if mine:
        dump(OUT + 'data/minecraft/tags/worldgen/biome/' + os.path.relpath(path, TAGS), {"values": mine})

# ---------------------------------------------------------------- multi-noise biome source
R = lambda lo, hi=None: lo if hi is None else [lo, hi]
FULL = R(-1, 1)
def entry(biome, T=FULL, Hm=FULL, C=R(-0.11, 1), E=FULL, Dp=R(0, 1), Wd=R(-0.7, 0.4)):
    return {"biome": biome, "parameters": {"temperature": T, "humidity": Hm, "continentalness": C,
            "erosion": E, "depth": Dp, "weirdness": Wd, "offset": 0.0}}
O = lambda n: 'orogen:' + n
V = lambda n: 'minecraft:' + n
bl = []
# --- alpine belts (mountain crests / flanks)
bl += [entry(O('glacier_peaks'), T=R(-1, -0.3), Wd=R(0.65, 1)),
       entry(O('rocky_peaks'), T=R(-0.3, 1), Wd=R(0.65, 1)),
       entry(O('alpine_tundra'), T=R(-1, -0.3), Wd=R(0.4, 0.65)),
       entry(O('alpine_meadow'), T=R(-0.3, 0.3), Hm=R(-1, 0.2), Wd=R(0.4, 0.65)),
       entry(O('montane_forest'), T=R(-0.3, 0.3), Hm=R(0.2, 1), Wd=R(0.4, 0.65)),
       entry(O('highlands'), T=R(0.3, 1), Wd=R(0.4, 0.65))]
# --- lowlands by climate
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
# --- rivers (weirdness is pushed to -1 by the river mask)
bl += [entry(V('frozen_river'), T=R(-1, -0.45), Wd=R(-1, -0.7)),
       entry(V('river'), T=R(-0.45, 1), Wd=R(-1, -0.7))]
# --- coast
bl += [entry(V('stony_shore'), C=R(-0.19, -0.11), E=R(-1, -0.3), Wd=FULL),
       entry(V('snowy_beach'), T=R(-1, -0.45), C=R(-0.19, -0.11), E=R(-0.3, 1), Wd=FULL),
       entry(V('beach'), T=R(-0.45, 1), C=R(-0.19, -0.11), E=R(-0.3, 1), Wd=FULL)]
# --- oceans
for deep, C in ((False, R(-0.455, -0.19)), (True, R(-1.05, -0.455))):
    names = (['deep_frozen_ocean', 'deep_cold_ocean', 'deep_ocean', 'deep_lukewarm_ocean', 'deep_lukewarm_ocean']
             if deep else ['frozen_ocean', 'cold_ocean', 'ocean', 'lukewarm_ocean', 'warm_ocean'])
    for n, T in zip(names, (R(-1, -0.45), R(-0.45, -0.15), R(-0.15, 0.2), R(0.2, 0.55), R(0.55, 1))):
        bl.append(entry(V(n), T=T, C=C, Wd=FULL))
bl.append(entry(V('mushroom_fields'), C=R(-1.2, -1.05), Wd=FULL))
# --- underground
bl += [entry(V('lush_caves'), Hm=R(0.7, 1), C=R(-1.2, 1), Dp=R(0.2, 0.9), Wd=FULL),
       entry(V('dripstone_caves'), C=R(0.8, 1), Dp=R(0.2, 0.9), Wd=FULL),
       entry(V('deep_dark'), C=R(-1.2, 1), E=R(-1, -0.375), Dp=1.1, Wd=FULL)]

preset = load('worldgen/world_preset/normal.json')
gen = preset['dimensions']['minecraft:overworld']['generator']
gen['biome_source'] = {"type": "minecraft:multi_noise", "biomes": bl}
gen['settings'] = 'orogen:orogen'
dump(W + 'world_preset/orogen.json', preset)
print('ok:', len(BIOMES), 'custom biomes,', len(bl), 'biome-source entries')
