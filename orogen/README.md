# orogen

Fabric mod (MC 1.21.11): **Orogen** world type with tectonic-style terrain. Data only.
Inspired by Tectonic, Lithosphere, Terralith-style landforms (no code copied).

## Download
Prebuilt jar: [`releases/orogen-1.0.0.jar`](../releases/orogen-1.0.0.jar). Needs Fabric Loader + Fabric API.

## Use
```bash
cd orogen
./gradlew runClient
```
Create World > More > World Type > **Orogen**.

## Layers (all added to vanilla `depth`, land only)
All files under `data/orogen/worldgen/density_function/`.

| Layer | File | Idea |
|---|---|---|
| Land mask | `land_mask.json` | Fades effects out over oceans using vanilla continents |
| Mountain ranges | `ranges.json` | `1 - abs(3 * boundary noise)` -> ridge lines like plate boundaries, squared, with rugged detail noise |
| Plateaus | `plateaus.json` | Spline with flat (derivative 0) segments -> stepped mesas |
| Canyons | `canyons.json` | Cuts where `abs(canyon noise)` is near 0 -> narrow river valleys |
| Total | `height.json` | Sum of the three |
| Terrain | `sloped_cheese.json` | Vanilla copy using `depth + height` |

Custom noises are in `worldgen/noise/` (`boundary`, `detail`, `mesa`, `canyon`).

## Tweak
- Range height: `1.1` in `ranges.json`; plate size: `xz_scale 0.35`.
- Plateau levels: spline `value`s in `plateaus.json`.
- Canyon width: `-18.0` in `canyons.json` (smaller = wider).

## Status
`./gradlew build` passes. Terrain not yet viewed in game; values are untuned guesses. Vanilla biomes and vanilla `preliminary_surface_level` are still used.
