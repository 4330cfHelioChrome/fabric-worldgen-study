# terrain-study

Fabric mod (MC 1.21.11) that adds a **Peaks** world type with custom terrain generation. Data only, no custom Java logic.

## Use
```bash
cd terrain-study
./gradlew runClient
```
Create World > More > World Type > **Peaks**.

## How it works
Vanilla terrain: `final_density` -> `overworld/sloped_cheese` = `(depth + jaggedness) * factor + base_3d_noise`. Solid where density > 0.

| File (under `data/terrainstudy/worldgen/`) | Role |
|---|---|
| `density_function/peaks/bump.json` | `0.6 * abs(jagged noise)`, 2D, always >= 0 -> ridged peaks |
| `density_function/peaks/sloped_cheese.json` | Vanilla copy, with `depth` replaced by `depth + bump` |
| `noise_settings/peaks.json` | Vanilla overworld copy, points at the custom `sloped_cheese` |
| `world_preset/peaks.json` | Vanilla "normal" preset using `terrainstudy:peaks` for the overworld |
| `data/minecraft/tags/worldgen/world_preset/normal.json` | Shows the preset in the world type list |

## Tweak
- `0.6` in `bump.json`: peak height strength.
- `xz_scale` 300: smaller = broader peaks, larger = denser.

## Status
`./gradlew build` passes. Terrain shape not yet checked in game. `preliminary_surface_level` still uses vanilla values, so aquifers/caves near peaks may look odd.
