package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.*;
import com.muoniumplayer.core.screens.hud.HudSettingsModel;
import com.muoniumplayer.core.screens.ncm.NCMPlayerConfig;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.*;

class UiLanguageIntegrationTest {
    @TempDir Path temporary;
    private static boolean hasHan(String text){
        return text!=null&&text.codePoints().anyMatch(c->Character.UnicodeScript.of(c)==Character.UnicodeScript.HAN);
    }
    @Test void downloadStatusesAndFontMessagesTranslateWithoutChangingNames()throws Exception{
        assumeTrue(Boolean.getBoolean("muonium.language.fixture"));
        var language=UiLanguage.global();String previous=language.selection();
        var status=com.muoniumplayer.core.screens.ncm.DownloadManagerOverlay.class
            .getDeclaredMethod("statusText",com.muoniumplayer.core.download.DownloadCatalog.Status.class);
        status.setAccessible(true);
        var fontStatus=com.muoniumplayer.core.management.UiFontLibrary.class.getDeclaredField("status");
        fontStatus.setAccessible(true);String oldStatus=(String)fontStatus.get(null);
        var picker=new com.muoniumplayer.core.screens.ncm.FontPickerOverlay();
        var text=picker.getClass().getDeclaredMethod("statusText");text.setAccessible(true);
        try{
            language.select("en-US");
            for(var value:com.muoniumplayer.core.download.DownloadCatalog.Status.values())
                assertFalse(hasHan((String)status.invoke(null,value)),"Untranslated download status: "+value);
            fontStatus.set(null,"已换成 我的字體（这款字体没有汉字，中文仍由内置字体绘制）");
            assertEquals("Switched to 我的字體 (CJK uses the built-in font)",text.invoke(picker));
            fontStatus.set(null,"字体目录：C:\\字體\\my-fonts");
            assertEquals("Font folder: C:\\字體\\my-fonts",text.invoke(picker));
            fontStatus.set(null,"已回到内置字体");
            assertEquals("Built-in font restored",text.invoke(picker));
            assertEquals("Loading 我的字體…",UiLanguageComponents.fontStatus("正在加载 我的字體…"));
            assertEquals("Cannot open folder: C:\\字體",UiLanguageComponents.fontStatus("打不开目录，路径是 C:\\字體"));
            assertEquals("壞字體.ttf is not a supported font file",UiLanguageComponents.fontStatus("壞字體.ttf 不是能用的字体文件"));
            assertEquals("Cannot read font 我的字體：raw error",UiLanguageComponents.fontStatus("我的字體 读不出来：raw error"));
            assertEquals("File picker unavailable; put font files in C:\\字體 and rescan",
                UiLanguageComponents.fontStatus("这个版本打不开系统文件选择框，请把 ttf/otf 文件放进 C:\\字體 再刷新"));
            assertEquals("2 ready · 3 missing · 1 tasks",UiLanguageComponents.format("%d 已就绪 · %d 未安装 · %d 个任务",2,3,1));
            assertEquals("Folia · Required runtime",UiLanguageComponents.component("Folia · 必要组件"));
            assertEquals("Noto Sans + Noto Sans CJK · Bundled",UiLanguageComponents.fontDescription(com.muoniumplayer.core.management.UiFont.BUILTIN));
            assertEquals("Built-in font",UiLanguageComponents.fontName(com.muoniumplayer.core.management.UiFont.BUILTIN));
            language.select("zh-CN");
            assertEquals("已回到内置字体",text.invoke(picker),"Cached status must follow the active language");
            assertEquals("builtin",com.muoniumplayer.core.management.UiFont.BUILTIN.getId());
            assertEquals("内置字体",com.muoniumplayer.core.management.UiFont.BUILTIN.getDisplayName());
        }finally{fontStatus.set(null,oldStatus);language.select(previous);}
    }
    @Test void englishCoversHudLabelsDescriptionsChoicesAndHints()throws Exception{
        assumeTrue(Boolean.getBoolean("muonium.language.fixture"));
        var language=UiLanguage.global();String previous=language.selection();
        var texts=new TreeSet<String>();
        try{
            language.select("en-US");
            for(var category:HudSettingsModel.categories()){
                texts.add(category.title);texts.add(category.subtitle);
                for(var group:category.groups){
                    texts.add(group.title);
                    for(var entry:group.entries){
                        texts.add(entry.getLabel());texts.add(entry.description);
                        if(!entry.getLabel().equals("界面语言")){
                            texts.addAll(Arrays.asList(entry.getChoices()));
                            texts.addAll(Arrays.asList(entry.getChoiceHints()));
                            if(entry.kind==HudSettingsModel.Kind.CHOICE)texts.add(entry.getValueText());
                        }
                        if(entry.setting!=null)texts.add(HudSettingsModel.formatValue(entry.setting,entry.setting.getValue()));
                    }
                }
            }
            var missing=texts.stream().filter(UiLanguageIntegrationTest::hasHan)
                .filter(text->hasHan(language.hudText(text))).toList();
            Files.writeString(Path.of("hud-language-coverage.json"),new com.google.gson.GsonBuilder()
                .setPrettyPrinting().disableHtmlEscaping().create().toJson(Map.of("texts",texts,"missing",missing)));
            assertTrue(missing.isEmpty(),"Untranslated HUD presentation strings: "+missing);
        }finally{language.select(previous);}
    }
    @Test void translatedOptionNamesKeepTheirOriginalValuesAndFollowLanguageChanges(){
        assumeTrue(Boolean.getBoolean("muonium.language.fixture"));
        var language=UiLanguage.global();String previous=language.selection();
        var entries=Arrays.stream(HudSettingsModel.categories()).flatMap(c->Arrays.stream(c.groups))
            .flatMap(g->Arrays.stream(g.entries)).toList();
        var theme=entries.stream().filter(e->e.getLabel().equals("播放器主题")).findFirst().orElseThrow();
        var alignment=entries.stream().filter(e->e.getLabel().equals("桌面歌词对齐")).findFirst().orElseThrow();
        String[] raw=theme.getChoices();String[] rawAlignment=alignment.getChoices();
        try{
            language.select("zh-TW");
            var cachedDefaults=RoomVoice.DeviceList.defaults();
            language.select("en-US");
            assertEquals("系统默认",cachedDefaults.inputs().getFirst().label());
            assertEquals("System default",language.hudText(cachedDefaults.inputs().getFirst().label()));
            assertArrayEquals(raw,theme.getChoices());
            assertTrue(Arrays.asList(raw).contains("午夜石墨"));
            assertEquals("Midnight Graphite",language.text("午夜石墨"));
            assertArrayEquals(new String[]{"左靠","居中","右靠"},rawAlignment);
            assertEquals("Left",language.hudText(rawAlignment[0]));
            assertEquals("Scrolling lines",com.muoniumplayer.core.screens.ncm.FullscreenLyricStyle.CLASSIC.getDisplayName());
            language.select("zh-CN");
            assertArrayEquals(raw,theme.getChoices());
            assertEquals("逐行滚动",com.muoniumplayer.core.screens.ncm.FullscreenLyricStyle.CLASSIC.getDisplayName());
            language.select("en-US");
            assertEquals("Scrolling lines",com.muoniumplayer.core.screens.ncm.FullscreenLyricStyle.CLASSIC.getDisplayName());
            for(var quality:Quality.values())assertFalse(hasHan(language.text(quality.displayName())));
            for(var mode:CloudMusic.PlayMode.values())assertFalse(hasHan(language.text(mode.getDisplayName())));
        }finally{language.select(previous);}
    }
    @Test void freshPlayersUseLanguageDefaultsAndExistingPlayersKeepTheirSource()throws Exception{
        assumeTrue(Boolean.getBoolean("muonium.language.fixture"));
        for(String locale:List.of("en-US","zh-TW")){
            Path sandbox=Files.createDirectory(temporary.resolve(locale));
            for(String phase:List.of("new","saved")){
                var process=new ProcessBuilder(Path.of(System.getProperty("java.home"),"bin","java.exe").toString(),
                    "-Dmuonium.bedrock.offlineTest=true","-cp",System.getProperty("muonium.language.classpath"),
                    "com.muoniumplayer.bedrock.UiLanguageFirstRunProbe",locale,phase)
                    .directory(sandbox.toFile()).redirectErrorStream(true).start();
                try{
                    assertTrue(process.waitFor(30,java.util.concurrent.TimeUnit.SECONDS),"First-run fixture timed out");
                    assertEquals(0,process.exitValue(),new String(process.getInputStream().readAllBytes(),java.nio.charset.StandardCharsets.UTF_8));
                }finally{if(process.isAlive())process.destroyForcibly();}
            }
        }
    }
    @Test void languageChoicePreservesSourceQueueAndRawSettingValues(){
        assumeTrue(Boolean.getBoolean("muonium.language.fixture"));
        var language=UiLanguage.global();String before=language.selection();
        MusicPlatform source=NCMPlayerConfig.getMusicSourcePlatform();
        var decoder=CloudMusic.player;var queue=CloudMusic.playList;
        try{
            NCMPlayerConfig.setMusicSourcePlatform(MusicPlatform.QQ);
            var entry=Arrays.stream(HudSettingsModel.categories()).flatMap(c->Arrays.stream(c.groups))
                .flatMap(g->Arrays.stream(g.entries)).filter(e->e.getLabel().equals("界面语言")).findFirst().orElseThrow();
            assertEquals(HudSettingsModel.Kind.CHOICE,entry.kind);
            for(String label:UiLanguage.choices()){
                entry.setChoice(label);
                assertEquals(label,entry.getValueText());
                assertEquals(MusicPlatform.QQ,NCMPlayerConfig.getMusicSourcePlatform());
                assertSame(decoder,CloudMusic.player);assertSame(queue,CloudMusic.playList);
            }
            language.select("en-US");assertTrue(entry.matches("language"),"Search should match the visible translated label");
            assertTrue(entry.matches("界面语言"),"Original-language search must continue to work");
            assertEquals("QQ",com.google.gson.JsonParser.parseString(java.nio.file.Files.readString(
                com.muoniumplayer.core.settings.ConfigPaths.PLAYER.toPath())).getAsJsonObject().get("musicSourcePlatform").getAsString());
        }catch(java.io.IOException failure){throw new AssertionError(failure);}
        finally{language.select(before);NCMPlayerConfig.setMusicSourcePlatform(source);}
    }
}
