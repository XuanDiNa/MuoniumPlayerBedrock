package com.muoniumplayer.core.ncm.music;

import java.nio.file.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class SessionAudioPolicyTest {
    @Test void sweepsOlderTracksWhileProtectingTheExpandedPrefetchWindow() throws Exception {
        // 2.7 protects the current/fading/prepared/replaced/prefetched decks.
        // This is session scratch space; retained music uses PlaybackFiles.
        assertEquals(12, MusicAudioCache.PROTECTED_RECENT_GROUPS);
        int count = MusicAudioCache.PROTECTED_RECENT_GROUPS + 3;
        Path root = MusicAudioCache.directory().toPath(); Files.createDirectories(root);
        try {
            for (int i = 0; i < count; i++) {
                Path file = Files.write(root.resolve("policy" + i + ".flac"), new byte[32]);
                MusicAudioCache.touch(file.toFile());
            }
            MusicAudioCache.enforceLimit();
            for (int i = 0; i < 3; i++) assertFalse(Files.exists(root.resolve("policy" + i + ".flac")));
            for (int i = 3; i < count; i++) assertTrue(Files.exists(root.resolve("policy" + i + ".flac")));
        } finally {
            for (int i = 0; i < count; i++) Files.deleteIfExists(root.resolve("policy" + i + ".flac"));
        }
    }
}
