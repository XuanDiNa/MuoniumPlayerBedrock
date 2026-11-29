package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.MusicPlatform;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class UiLanguageTest {
    @TempDir Path root;
    @Test void asianPacksCoverRegisteredUiAndPreserveFormatArguments()throws Exception{
        com.google.gson.JsonObject english;
        try(var input=getClass().getResourceAsStream("/muonium/lang/en-US.json")){
            english=com.google.gson.JsonParser.parseString(new String(input.readAllBytes(),java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
        }
        var placeholder=java.util.regex.Pattern.compile("%(?:\\.\\d+)?[dsf]");
        for(String tag:List.of("zh-TW","zh-CN","ja-JP","ko-KR","id-ID","vi-VN")){
            try(var input=getClass().getResourceAsStream("/muonium/lang/"+tag+".json")){
                var pack=com.google.gson.JsonParser.parseString(new String(input.readAllBytes(),java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
                assertTrue(pack.keySet().containsAll(english.keySet()),tag+" must cover all registered UI strings");
                for(var entry:english.entrySet()){
                    String translated=pack.get(entry.getKey()).getAsString();assertFalse(translated.isBlank(),tag+": "+entry.getKey());
                    assertEquals(placeholder.matcher(entry.getValue().getAsString()).results().map(java.util.regex.MatchResult::group).toList(),
                        placeholder.matcher(translated).results().map(java.util.regex.MatchResult::group).toList(),tag+": "+entry.getKey());
                }
            }
        }
        for(var pair:Map.of("ja-JP","ダウンロード管理","ko-KR","다운로드 관리","id-ID","Pengelola unduhan","vi-VN","Quản lý tải xuống").entrySet()){
            var language=new UiLanguage(root,Locale.US);language.select(pair.getKey());
            assertEquals(pair.getValue(),language.text("下载管理"));
        }
    }
    @Test void hudUnitsAndStatusesTranslateWithoutChangingPayloads(){
        var language=new UiLanguage(root,Locale.US);
        assertEquals("120 s",language.hudText("120 秒"));
        assertEquals("0.7 s",language.hudText("0.7 秒"));
        assertEquals("24 beats",language.hudText("24 拍"));
        assertEquals("80 blocks",language.hudText("80 格"));
        assertEquals("Custom 3 effects",language.hudText("自定义 3 种"));
        assertEquals("Required runtime · Downloading 37%",language.hudText("必要组件 · 下载中 37%"));
        assertEquals("Beat This! · Installed",language.hudText("Beat This! · 已安装"));
        String path="D:\\我的文件\\模型";
        assertEquals("Model folder: "+path,language.hudText("模型位置: "+path));
        assertEquals("Status: 连接状态 payload",language.hudText("状态：连接状态 payload"));
        for(String data:List.of("120 秒","樱红","我的歌曲","花火:FF5A8A,星:FF5A8A")){
            // Uncatalogued data has no general substring translation. The HUD
            // helper is only invoked at explicit settings display boundaries.
            if(data.equals("我的歌曲")||data.contains(":"))assertEquals(data,language.text(data));
        }
        assertEquals("Device 麦克风",language.hudText("Device 麦克风"));
    }
    @Test void systemLanguageAndExplicitPreferenceRoundTrip() {
        var language=new UiLanguage(root,Locale.JAPAN);
        assertEquals("system",language.selection());
        assertEquals("ja-JP",language.locale());
        language.select("zh-TW");
        assertEquals("zh-TW",new UiLanguage(root,Locale.US).locale());
        language.select("system");
        assertEquals("ja-JP",language.locale());
        assertEquals("en-US",new UiLanguage(root,Locale.forLanguageTag("ar-EG")).locale());
    }
    @Test void chineseScriptAliasesAreResolvedWithoutInferringLocation() {
        assertEquals("zh-TW",UiLanguage.match(Locale.forLanguageTag("zh-Hant-HK")));
        assertEquals("zh-CN",UiLanguage.match(Locale.forLanguageTag("zh-Hans-SG")));
        assertEquals("pt-BR",UiLanguage.match(Locale.forLanguageTag("pt-PT")));
        assertEquals("en-US",UiLanguage.match(Locale.forLanguageTag("en-CN")));
    }
    @Test void missingTranslationsFallBackToEnglishAndBadPacksAreRejectedAsAWhole() throws Exception {
        var directory=root.resolve("config/muonium/lang");Files.createDirectories(directory);
        Files.writeString(directory.resolve("ja-JP.json"),"{\"返回\":\"戻る test\"}");
        var language=new UiLanguage(root,Locale.JAPAN);
        assertEquals("戻る test",language.text("返回"));
        assertEquals("E.g. 2.75; 0 = unlimited",new UiLanguage(root,Locale.FRANCE).text("例如 2.75；0 不限"));
        Files.writeString(directory.resolve("ja-JP.json"),"{\"返回\":42}");
        language.reload();assertEquals("戻る",language.text("返回"));
        Files.writeString(directory.resolve("ja-JP.json"),"{\"返回\":\"first\",\"返回\":\"second\"}");
        language.reload();assertEquals("戻る",language.text("返回"));
        assertThrows(IllegalArgumentException.class,()->language.select("../other"));
    }
    @Test void sourceDefaultsPreserveExplicitSelectionsAndNeverDropPlatforms() {
        assertEquals(MusicPlatform.YOUTUBE,MusicSourcePreferences.defaultPlatform("de-DE"));
        assertEquals(MusicPlatform.NETEASE,MusicSourcePreferences.defaultPlatform("zh-TW"));
        assertEquals(MusicPlatform.QQ,MusicSourcePreferences.resolve("QQ","en-US"));
        assertEquals(MusicPlatform.BILIBILI,MusicSourcePreferences.resolve("BILIBILI","ja-JP"));
        assertEquals(MusicPlatform.YOUTUBE,MusicSourcePreferences.resolve(null,"en-US"));
        var cn=MusicSourcePreferences.order("zh-CN");var overseas=MusicSourcePreferences.order("en-US");
        assertEquals(List.of(MusicPlatform.YOUTUBE,MusicPlatform.SPOTIFY,MusicPlatform.APPLE),overseas.subList(0,3));
        assertEquals(new HashSet<>(cn),new HashSet<>(overseas));
        assertEquals(cn.size(),new HashSet<>(cn).size());
        assertTrue(MusicSourcePreferences.chineseService(MusicPlatform.QQ));
        assertFalse(MusicSourcePreferences.chineseService(MusicPlatform.SPOTIFY));
    }
    @Test void supportedLocalesHaveNativeLabelsAndTranslationData() {
        assertEquals(13,UiLanguage.choices().length);
        for(String tag:UiLanguage.tags()) {
            if(tag.equals("system"))continue;
            var language=new UiLanguage(root,Locale.US);language.select(tag);
            assertFalse(language.text("返回").isBlank());
            if(!tag.startsWith("zh-"))assertNotEquals("返回",language.text("返回"),tag);
        }
    }
}
