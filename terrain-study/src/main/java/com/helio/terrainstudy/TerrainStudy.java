package com.helio.terrainstudy;

import net.fabricmc.api.ModInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * The terrain itself is pure data (see src/main/resources/data/terrainstudy).
 * This class only marks the jar as a Fabric mod; Fabric loads the mod's data
 * folder as a built-in datapack automatically.
 */
public class TerrainStudy implements ModInitializer {
	public static final String MOD_ID = "terrainstudy";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	@Override
	public void onInitialize() {
		LOGGER.info("Terrain Study loaded: pick the 'Peaks' world type when creating a world.");
	}
}
