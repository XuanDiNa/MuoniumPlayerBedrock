package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.AudioPlayer;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.ncm.music.acoustics.AcousticsRuntime;
import com.muoniumplayer.core.ncm.music.acoustics.PortableTracks;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

import java.io.File;
import java.util.concurrent.CountDownLatch;

import static org.junit.jupiter.api.Assertions.*;

class Upstream280StemContinuationTest {
    @Test
    @Timeout(45)
    void nextPlayingDeckContinuesWithoutPrefetchUntilCancelled() throws Exception {
        var tracks = PortableTracks.INSTANCE;
        AudioPlayer previous = CloudMusic.player;
        try (var first = new Track(); var next = new Track(); var last = new Track()) {
            try {
                assertFalse(tracks.prefetchNext());
                tracks.toggle();
                CloudMusic.player = first.player;
                tracks.act();
                assertTrue(ProgressiveAudio.stemSourcePending(first.token));

                CloudMusic.player = next.player;
                tick();
                assertFalse(ProgressiveAudio.stemSourcePending(first.token));
                assertFalse(ProgressiveAudio.stemSourcePending(next.token), "Wait for the new deck to start");

                next.player.play();
                tick();
                assertTrue(ProgressiveAudio.stemSourcePending(next.token), "The new track should start automatically");
                assertTrue(tracks.six());
                tracks.act();
                assertFalse(ProgressiveAudio.stemSourcePending(next.token));

                CloudMusic.player = last.player;
                last.player.play();
                tick();
                assertFalse(ProgressiveAudio.stemSourcePending(last.token), "Cancel should stop automatic continuation");
                tracks.act();
                assertTrue(ProgressiveAudio.stemSourcePending(last.token));
                tracks.toggle();
                assertFalse(ProgressiveAudio.stemSourcePending(last.token), "Turning off multi-track should stop the active request");
            } finally {
                if (tracks.enabled()) tracks.toggle();
                CloudMusic.player = previous;
                tick();
            }
        }
    }

    private static void tick() {
        AcousticsRuntime.onClientTick(null);
    }

    private static final class Track implements AutoCloseable {
        final File token;
        final AudioPlayer player;

        Track() throws Exception {
            token = ProgressiveAudio.prepareSource(new PartialStereo(), () -> false, null, false);
            try {
                player = new AudioPlayer(token);
            } catch (Exception | Error failure) {
                ProgressiveAudio.discard(token);
                throw failure;
            }
        }

        @Override public void close() {
            player.close();
        }
    }

    private static final class PartialStereo implements ProgressiveAudio.FrameSource {
        private final CountDownLatch close = new CountDownLatch(1);
        private boolean sent;

        @Override public int frames() { return 48_000 * 20; }
        @Override public int channels() { return 2; }
        @Override public int rate() { return 48_000; }
        @Override public String codec() { return "pcm"; }
        @Override public boolean exact() { return true; }
        @Override public float[] next() throws InterruptedException {
            if (sent) {
                close.await();
                return null;
            }
            sent = true;
            return new float[48_000 * channels()];
        }
        @Override public void close() { close.countDown(); }
    }
}
