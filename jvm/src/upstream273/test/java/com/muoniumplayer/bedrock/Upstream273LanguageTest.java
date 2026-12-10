package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.screens.hudstudio.HudItem;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class Upstream273LanguageTest {
    @Test void globalSettingsShowsTheBedrockPackageVersion() {
        assertEquals(com.muoniumplayer.MuoniumPlayerClient.MOD_VERSION,
                com.muoniumplayer.core.MuoniumPlayerExtension.VERSION,
                "Global settings and exported presets must identify the Bedrock package, not its upstream base");
    }

    @Test void allStudioComponentsKeepTheirSettingsWhenTheLanguageChanges() {
        var language=UiLanguage.global();String previous=language.selection();
        try {
            for(String locale:new String[]{"en-US","zh-CN","zh-TW"}) {
                language.select(locale);
                for(var item:HudItem.values()) {
                    var groups=com.muoniumplayer.core.screens.hudstudio.StudioPanel.groupsFor(item);
                    assertFalse(groups.isEmpty(),locale+" "+item+" must retain its settings groups");
                    assertTrue(groups.stream().mapToInt(group->
                        com.muoniumplayer.core.screens.hudstudio.StudioPanel.entriesOf(group).size()).sum()>=5,
                        locale+" "+item+" must retain its real editable settings");
                }
            }
        } finally { language.select(previous); }
    }
    @Test void studioTitlesStayRawAndTranslateAfterEachLanguageChange() {
        var language=UiLanguage.global();String previous=language.selection();
        try {
            language.select("en-US");
            assertEquals("歌曲信息",HudItem.INFO.title);
            assertEquals("Track information",language.text(HudItem.INFO.title));
            assertEquals("3D lyrics: nearest distance",language.text("3D歌词 最近距离"));
            language.select("zh-CN");
            assertEquals("歌曲信息",HudItem.INFO.title);
            assertEquals("歌曲信息",language.text(HudItem.INFO.title));
            assertEquals("3D歌词 最近距离",language.text("3D歌词 最近距离"));
            assertEquals("歌词设置",language.text("歌词设置"));
        } finally { language.select(previous); }
    }
}
