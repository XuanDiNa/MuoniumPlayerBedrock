package com.muoniumplayer.core.ncm.music;

import java.io.File;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class PlaybackBeatProfilesTest {
    final Object deck = new Object();
    final File source = new File("completed-stream.pcm.wav");
    final ArrayDeque<Runnable> work = new ArrayDeque<>();
    final AtomicLong now = new AtomicLong(1);

    @Test void passiveBpmReadsNeitherScheduleNorReuseAnotherTrack() {
        var profile = new FoliaTrackProfile();
        var cache = new PlaybackBeatProfiles.Cache(work::add,
                (owner, file, analyse, valid) -> profile, now::get);
        for (int frame = 0; frame < 600; frame++)
            assertNull(cache.peek(deck, 1, 2, source));
        assertTrue(work.isEmpty());
        cache.read(deck, 1, 2, source, () -> true);
        work.remove().run();
        assertSame(profile, cache.peek(deck, 1, 2, source));
        assertNull(cache.peek(deck, 2, 2, source));
        assertTrue(work.isEmpty());
    }

    @Test void sixHundredVisualReadsQueueOneJobAndDoNoInlineLoading() {
        AtomicInteger calls = new AtomicInteger();
        var profile = new FoliaTrackProfile();
        var cache = new PlaybackBeatProfiles.Cache(work::add, (owner, file, analyse, valid) -> {
            calls.incrementAndGet();
            return profile;
        }, now::get);
        for (int frame = 0; frame < 600; frame++)
            assertNull(cache.read(deck, 1, 2, source, () -> true));
        assertEquals(0, calls.get(), "No filesystem/profile call may run on the frame thread");
        assertEquals(1, work.size());
        work.remove().run();
        for (int frame = 0; frame < 600; frame++)
            assertSame(profile, cache.read(deck, 1, 2, source, () -> true));
        assertEquals(1, calls.get());
        assertTrue(work.isEmpty());
    }

    @Test void missingProfileOnlyAnalysesOnceButCanDiscoverLaterAutomixCache() {
        List<Boolean> attempts = new ArrayList<>();
        var profile = new FoliaTrackProfile();
        var cache = new PlaybackBeatProfiles.Cache(work::add, (owner, file, analyse, valid) -> {
            attempts.add(analyse);
            return attempts.size() >= 3 ? profile : null;
        }, now::get);
        cache.read(deck, 1, 2, source, () -> true);
        work.remove().run();
        for (int frame = 0; frame < 600; frame++) cache.read(deck, 1, 2, source, () -> true);
        assertTrue(work.isEmpty(), "A missing/failed profile must not cause per-frame retries");
        for (int poll = 0; poll < 2; poll++) {
            now.addAndGet(PlaybackBeatProfiles.Cache.RETRY_NANOS);
            cache.read(deck, 1, 2, source, () -> true);
            work.remove().run();
        }
        assertEquals(List.of(true, false, false), attempts);
        assertSame(profile, cache.read(deck, 1, 2, source, () -> true));
    }

    @Test void aQueuedPreviousTrackNeverStartsLoading() {
        List<Long> loaded = new ArrayList<>();
        var cache = new PlaybackBeatProfiles.Cache(work::add, (owner, file, analyse, valid) -> {
            loaded.add(file.equals(source) ? 1L : 2L);
            return new FoliaTrackProfile();
        }, now::get);
        cache.read(deck, 1, 2, source, () -> true);
        File next = new File("next.pcm.wav");
        cache.read(deck, 2, 3, next, () -> true);
        work.remove().run();
        work.remove().run();
        assertEquals(List.of(2L), loaded);
    }

    @Test void slowOldLookupCannotBlockFramesOrPublishIntoTheNextTrack() throws Exception {
        var entered = new CountDownLatch(1);
        var release = new CountDownLatch(1);
        var stale = new FoliaTrackProfile();
        var next = new FoliaTrackProfile();
        var revoked = new AtomicBoolean();
        var cache = new PlaybackBeatProfiles.Cache(work::add, (owner, file, analyse, valid) -> {
            if (file.equals(source)) {
                entered.countDown();
                try { assertTrue(release.await(3, TimeUnit.SECONDS)); }
                catch (InterruptedException e) { throw new AssertionError(e); }
                revoked.set(!valid.getAsBoolean());
                return stale;
            }
            return next;
        }, now::get);
        cache.read(deck, 1, 2, source, () -> true);
        Thread worker = new Thread(work.remove(), "profile-fixture");
        worker.start();
        File nextFile = new File("next.pcm.wav");
        try {
            assertTrue(entered.await(2, TimeUnit.SECONDS));
            assertTimeoutPreemptively(Duration.ofSeconds(1), () -> {
                for (int frame = 0; frame < 600; frame++)
                    assertNull(cache.read(deck, 2, 3, nextFile, () -> true));
            });
        } finally { release.countDown(); worker.join(3000); }
        assertFalse(worker.isAlive());
        assertTrue(revoked.get(), "A track change revokes work already in flight");
        work.remove().run();
        assertSame(next, cache.read(deck, 2, 3, nextFile, () -> true));
    }

    @Test void becomingCompleteAndChangingSessionEachInvalidateTheOldProfile() {
        var cache = new PlaybackBeatProfiles.Cache(work::add,
                (owner, file, analyse, valid) -> new FoliaTrackProfile(), now::get);
        cache.read(deck, 1, 2, source, () -> true);
        work.remove().run();
        assertNull(cache.read(deck, 1, 2, new File("replacement.pcm.wav"), () -> true));
        work.remove().run();
        assertNull(cache.read(deck, 2, 2, new File("replacement.pcm.wav"), () -> true));
        assertEquals(1, work.size());
    }

    @Test void disabledOrStalePlaybackCancelsQueuedWork() {
        AtomicInteger calls = new AtomicInteger();
        AtomicBoolean playing = new AtomicBoolean(true);
        var cache = new PlaybackBeatProfiles.Cache(work::add, (owner, file, analyse, valid) -> {
            calls.incrementAndGet(); return new FoliaTrackProfile();
        }, now::get);
        cache.read(deck, 1, 2, source, playing::get);
        playing.set(false);
        work.remove().run();
        cache.read(deck, 2, 3, source, () -> true);
        cache.clear();
        work.remove().run();
        assertEquals(0, calls.get());
    }

    @Test void lookupFailureDoesNotTriggerRepeatedFullAnalysis() {
        List<Boolean> attempts = new ArrayList<>();
        var cache = new PlaybackBeatProfiles.Cache(work::add, (owner, file, analyse, valid) -> {
            attempts.add(analyse);
            throw new IllegalStateException("bad profile fixture");
        }, now::get);
        for (int poll = 0; poll < 3; poll++) {
            cache.read(deck, 1, 2, source, () -> true);
            work.remove().run();
            now.addAndGet(PlaybackBeatProfiles.Cache.RETRY_NANOS);
        }
        assertEquals(List.of(true, false, false), attempts);
    }

    @Test void cancellingAfterDecoderCreationReleasesEveryTemporaryDeck(@TempDir Path temp) throws Exception {
        var modelsField = FoliaModelManager.class.getDeclaredField("modelsDir");
        modelsField.setAccessible(true);
        File modelsBefore = (File) modelsField.get(null);
        boolean loudnessBefore = TrackLoudnessNormalization.isEnabled();
        Path wav = temp.resolve("cancelled-analysis.wav");
        int bytes = 44100 * 2;
        ByteBuffer pcm = ByteBuffer.allocate(44 + bytes).order(ByteOrder.LITTLE_ENDIAN);
        pcm.put("RIFF".getBytes()).putInt(36 + bytes).put("WAVEfmt ".getBytes()).putInt(16)
                .putShort((short) 1).putShort((short) 1).putInt(44100).putInt(88200)
                .putShort((short) 2).putShort((short) 16).put("data".getBytes()).putInt(bytes);
        Files.write(wav, pcm.array());
        Path models = Files.createDirectory(temp.resolve("model-fixture"));
        // isInstalled only inspects metadata here. Cancellation precedes all
        // inference, so this placeholder is never read as a real model.
        try (var file = new RandomAccessFile(models.resolve("beat_this.onnx").toFile(), "rw")) {
            file.setLength(FoliaModelManager.Kind.BEAT_THIS.bytes);
        }
        var playersField = TrackLoudnessNormalization.class.getDeclaredField("PLAYERS");
        playersField.setAccessible(true);
        var players = (java.util.Set<?>) playersField.get(null);
        var load = PlaybackBeatProfiles.class.getDeclaredMethod("load", Object.class,
                File.class, boolean.class, java.util.function.BooleanSupplier.class);
        load.setAccessible(true);
        try {
            modelsField.set(null, models.toFile());
            TrackLoudnessNormalization.setEnabled(false);
            // Initialize shared engine/effect tasks before measuring per-deck tasks.
            var warmup = new AudioPlayer(wav.toFile());
            warmup.close();
            var engine = repackage.processing.sound.Engine.getEngine();
            var synthField = repackage.processing.sound.Engine.class.getDeclaredField("synth");
            synthField.setAccessible(true);
            var synth = synthField.get(engine);
            var tasksField = repackage.com.jsyn.engine.SynthesisEngine.class.getDeclaredField("audioTasks");
            tasksField.setAccessible(true);
            var tasks = (java.util.List<?>) tasksField.get(synth);
            int initialPlayers = players.size(), initialTasks = tasks.size();
            for (int track = 0; track < 5; track++) {
                var checks = new AtomicInteger();
                java.util.function.BooleanSupplier valid = () -> checks.incrementAndGet() == 1;
                assertNull(load.invoke(null, deck, wav.toFile(), true, valid));
                assertEquals(2, checks.get(), "Cancel after the decoder has been constructed");
                assertEquals(initialPlayers, players.size(), "Temporary decks must leave the loudness registry");
                assertEquals(initialTasks, tasks.size(), "Changing tracks must not accumulate engine callbacks");
            }
            Files.delete(wav); // Windows must no longer have an open decoder handle.
        } finally {
            modelsField.set(null, modelsBefore);
            TrackLoudnessNormalization.setEnabled(loudnessBefore);
        }
    }
}
