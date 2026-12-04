package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.AudioPlayer;
import com.muoniumplayer.core.ncm.music.AutomixSettings;
import com.muoniumplayer.core.ncm.music.BeatPulseSource;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.ncm.music.CineBeatSource;
import java.io.File;
import java.lang.reflect.Method;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** A visual beat consumer must honor the disabled mix switch before touching audio. */
class AutomaticTrackWorkTest {
    @Test void disabledMixDoesNotInspectOrAnalyseCompletedStreamingAudio() throws Exception {
        String candidate = System.getProperty("muonium.track.candidate");
        if (candidate != null) {
            for (Class<?> type : new Class<?>[] {BeatPulseSource.class, CineBeatSource.class,
                    Class.forName("com.muoniumplayer.core.ncm.music.PlaybackBeatProfiles")}) {
                assertTrue(java.nio.file.Files.isSameFile(java.nio.file.Path.of(candidate),
                        java.nio.file.Path.of(type.getProtectionDomain().getCodeSource().getLocation().toURI())),
                        "Verify the packaged classes, not the build directory");
            }
        }
        boolean enabled = AutomixSettings.isEnabled();
        var engine = AutomixSettings.getEngine();
        try {
            AutomixSettings.setEngine(AutomixSettings.Engine.FOLIA);
            AutomixSettings.setEnabled(false);
            var file = new CountingFile();
            var access = sun.misc.Unsafe.class.getDeclaredField("theUnsafe");
            access.setAccessible(true);
            var unsafe = (sun.misc.Unsafe) access.get(null);
            var deck = (AudioPlayer) unsafe.allocateInstance(AudioPlayer.class);
            var source = AudioPlayer.class.getDeclaredField("sourceFile");
            source.setAccessible(true);
            source.set(deck, file);
            var snapshot = new CloudMusic.PlaybackSnapshot(1L, 2L, 60_000L, 61_000L, true, deck, null);
            Method read = BeatPulseSource.class.getDeclaredMethod("readProfile", CloudMusic.PlaybackSnapshot.class);
            read.setAccessible(true);
            Method grid = CineBeatSource.class.getDeclaredMethod("foliaGrid", CloudMusic.PlaybackSnapshot.class, long.class);
            grid.setAccessible(true);
            for (int frame = 0; frame < 600; frame++) {
                assertNull(read.invoke(null, snapshot));
                assertNull(grid.invoke(null, snapshot, System.nanoTime()));
            }
            assertEquals(0, file.inspections.get(),
                    "Keeping Folia selected while mix is OFF must not launch profile work at the track boundary");
        } finally {
            AutomixSettings.setEnabled(enabled);
            AutomixSettings.setEngine(engine);
        }
    }

    private static final class CountingFile extends File {
        final AtomicInteger inspections = new AtomicInteger();
        CountingFile() { super("completed-stream-fixture.pcm.wav"); }
        @Override public boolean isFile() { inspections.incrementAndGet(); return true; }
        @Override public long length() { inspections.incrementAndGet(); return 44100L * 2 * 4 * 240; }
        @Override public long lastModified() { inspections.incrementAndGet(); return 1L; }
    }
}
