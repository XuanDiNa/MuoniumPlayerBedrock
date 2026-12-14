package com.muoniumplayer.core.ncm.music;

import com.google.gson.JsonObject;
import com.muoniumplayer.core.screens.ncm.LyricLine;
import org.junit.jupiter.api.Test;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;

class Upstream275LyricCacheTest {
    @Test void slowMetadataCannotReplaceExactLyricsAndExpiredResultsAreIgnored() throws Exception {
        String key="275-confidence-cache";
        LyricCacheStore.invalidate(key);
        var exact=List.of(new LyricLine(1000,"Exact recording"));
        var raw=new JsonObject();raw.addProperty("origin","fixture");
        LyricCacheStore.store(key,exact,LyricSourceMemory.PLATFORM,Long.MAX_VALUE,raw,LyricLoadService.Confidence.EXACT);
        raw.addProperty("origin","changed after store");
        LyricCacheStore.store(key,List.of(new LyricLine(1000,"Late metadata")),LyricSourceMemory.QQ,
                Long.MAX_VALUE,new JsonObject(),LyricLoadService.Confidence.STRONG_METADATA);
        var selected=LyricCacheStore.loadEntry(key);
        assertEquals("Exact recording",selected.lines.getFirst().lyric);
        assertEquals("fixture",selected.rawJson.get("origin").getAsString());
        assertEquals(LyricLoadService.Confidence.EXACT,selected.confidence);
        LyricCacheStore.invalidate(key);
        LyricCacheStore.store(key,exact,LyricSourceMemory.QQ,1,new JsonObject(),LyricLoadService.Confidence.VERIFIED);
        Thread.sleep(15);
        assertNull(LyricCacheStore.loadEntry(key));
        LyricCacheStore.invalidate(key);
    }
}
