package com.helio.orogen;

import net.fabricmc.api.ModInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** Terrain is data-driven (data/orogen). Fabric loads it as a built-in datapack. */
public class Orogen implements ModInitializer {
	public static final String MOD_ID = "orogen";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	@Override
	public void onInitialize() {
		LOGGER.info("Orogen loaded: choose the 'Orogen' world type when creating a world.");
	}
}
