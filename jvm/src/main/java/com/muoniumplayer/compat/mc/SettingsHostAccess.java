package com.muoniumplayer.compat.mc;

import com.muoniumplayer.bedrock.BedrockClient;
import com.muoniumplayer.core.screens.hud.GuiPresetSettings;
import com.muoniumplayer.core.screens.hud.PresetSettingsActions;

/** Settings actions only change the owned host screen; workers keep running. */
public final class SettingsHostAccess {
    private SettingsHostAccess() {}
    public static int windowPixelHeight() { return BedrockClient.getInstance().getWindow().getHeight(); }
    public static void openPresetSettings(PresetSettingsActions.Mode mode) {
        var client=BedrockClient.getInstance();
        GuiScreen parent=client.gui.screen();
        client.gui.setScreen(new GuiPresetSettings(()->client.gui.setScreen(parent),mode));
    }
    public static void openAnnouncements() { com.muoniumplayer.bedrock.HostToolsScreen.openPlayer(); }
    public static void openHudStudio() {
        // The 2.7 studio implementation is selected by the 2.7 source adapter.
        com.muoniumplayer.bedrock.HostToolsScreen.openHudEditor();
    }
}
