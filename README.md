# fabric-worldgen-study

Two example mods:
- **Root project**: Ruby Ore (feature generation).
- **[`terrain-study/`](terrain-study)**: "Peaks" world type (terrain generation).

Example Fabric mod (Minecraft Java **1.21.11**) that adds **Ruby Ore** and generates it in the Overworld.

## Requirements
- JDK 21
- Fabric Loader 0.20.1, Fabric API 0.141.7+1.21.11

## Build / run
```bash
./gradlew build        # jar -> build/libs/
./gradlew runClient    # dev client; create a new world to test
```
Put the jar and Fabric API in `.minecraft/mods/` to play.

## How it works
| File | Role |
|---|---|
| `build.gradle`, `gradle.properties` | Loom plugin 1.14.10, MC/yarn/loader/API versions |
| `src/main/resources/fabric.mod.json` | Mod id, entrypoint, dependencies |
| `.../WorldgenStudy.java` | Registers block + item, attaches placed feature to Overworld biomes |
| `data/worldgenstudy/worldgen/configured_feature/ruby_ore.json` | WHAT: ore vein, size 8, replaces stone/deepslate |
| `data/worldgenstudy/worldgen/placed_feature/ruby_ore.json` | WHERE: 12 veins/chunk, trapezoid height -64..32 |
| `data/worldgenstudy/loot_table/blocks/ruby_ore.json` | Drops itself |
| `data/minecraft/tags/block/mineable/pickaxe.json`, `needs_iron_tool.json` | Mining rules |
| `assets/worldgenstudy/...` | Blockstate, models, item definition, texture, lang |

## Test in game
- `/give @s worldgenstudy:ruby_ore` to check the block.
- `/place feature worldgenstudy:ruby_ore` to place a vein.
- Explore new chunks between Y -64 and 32.

## Notes
- Loom 1.14.x requires Gradle 9.2+ (wrapper is set to 9.2.0).
- Build verified (`./gradlew build` passes). In-game world generation not yet tested.
