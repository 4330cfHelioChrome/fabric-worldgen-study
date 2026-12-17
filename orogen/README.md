# orogen

Fabric mod (MC 1.21.11): **Orogen (Realistic)** world type. Style: *Earth-like temperate continent* with curved mountain ranges, rolling hills and meandering rivers. Data only.

## Download
Prebuilt jar: [`releases/orogen-1.1.0.jar`](../releases/orogen-1.1.0.jar). Needs Fabric Loader + Fabric API.

## Use
```bash
cd orogen
./gradlew runClient
```
Create World > More > World Type > **Orogen (Realistic)**.

## Layers (added to vanilla `depth`, land only)
Files in `data/orogen/worldgen/density_function/`.

| Layer | File | Idea |
|---|---|---|
| Land mask | `land_mask.json` | Fades effects out over oceans (vanilla continents) |
| Mountain ranges | `ranges.json` | `1 - abs(3 * warped boundary noise)`, cubed -> sharp ridge lines. Domain warping (`shifted_noise`) bends them like real belts. Taller where vanilla erosion is low |
| Rolling hills | `hills.json` | Small noise, scaled by erosion: flat plains where erosion is high |
| Rivers | `rivers.json` | Carved along zero-contours of warped noise (continuous, meandering). Narrow channel + wide valley. Fades out in mountains |
| Total | `height.json` | Sum, cached in 2D |
| Terrain | `sloped_cheese.json` | Vanilla copy using `depth + height` |

## Biome consistency
`worldgen/noise_settings/orogen.json` also changes the noise router so vanilla biomes follow the new terrain:
- `depth` = vanilla depth + height (surface biomes sit at the new surface).
- `erosion` is lowered inside ranges (vanilla places mountain/slope biomes there).
- `preliminary_surface_level` includes the height (aquifers and caves match).

## Tweak
- Range height `1.3`, plate size `xz_scale 0.35`, bend strength `25.0` (`ranges.json`).
- Hill height `0.22` (`hills.json`).
- River width: `-40.0` narrow / `-6.0` valley, depth `0.4` / `0.2` (`rivers.json`).

## Status
`./gradlew build` passes. Terrain not yet viewed in game; values are untuned guesses. Biomes are vanilla (no custom biome set).
