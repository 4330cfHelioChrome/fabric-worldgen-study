package com.helio.worldgenstudy;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroups;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.util.Identifier;
import net.minecraft.world.gen.GenerationStep;
import net.minecraft.world.gen.feature.PlacedFeature;

/**
 * Entry point. Fabric calls onInitialize() once at game start.
 * Steps: 1) register the block + item, 2) attach the JSON-defined
 * placed feature to Overworld biomes.
 */
public class WorldgenStudy implements ModInitializer {
	public static final String MOD_ID = "worldgenstudy";

	public static final Block RUBY_ORE = registerBlock("ruby_ore");

	// Key of data/worldgenstudy/worldgen/placed_feature/ruby_ore.json
	public static final RegistryKey<PlacedFeature> RUBY_ORE_PLACED =
			RegistryKey.of(RegistryKeys.PLACED_FEATURE, Identifier.of(MOD_ID, "ruby_ore"));

	private static Block registerBlock(String name) {
		Identifier id = Identifier.of(MOD_ID, name);
		// Since 1.21.2 settings must carry their registry key.
		RegistryKey<Block> blockKey = RegistryKey.of(RegistryKeys.BLOCK, id);
		Block block = new Block(AbstractBlock.Settings.create()
				.registryKey(blockKey)
				.strength(3.0f, 3.0f)
				.requiresTool()
				.sounds(BlockSoundGroup.STONE));
		Registry.register(Registries.BLOCK, blockKey, block);

		RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, id);
		Registry.register(Registries.ITEM, itemKey, new BlockItem(block,
				new Item.Settings().registryKey(itemKey).useBlockPrefixedTranslationKey()));
		return block;
	}

	@Override
	public void onInitialize() {
		// Show the ore in the creative "Natural Blocks" tab.
		ItemGroupEvents.modifyEntriesEvent(ItemGroups.NATURAL)
				.register(entries -> entries.add(RUBY_ORE));

		// Add the placed feature to every Overworld biome, in the ore step.
		BiomeModifications.addFeature(
				BiomeSelectors.foundInOverworld(),
				GenerationStep.Feature.UNDERGROUND_ORES,
				RUBY_ORE_PLACED);
	}
}
