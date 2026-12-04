package com.muoniumplayer.core.ncm.music;

import com.muoniumplayer.core.utils.other.multithreading.BackgroundWork;
import java.io.File;
import java.util.concurrent.Executor;
import java.util.function.BooleanSupplier;
import java.util.function.LongSupplier;

/** Shared, asynchronous profile lookup for visual beat consumers. */
final class PlaybackBeatProfiles {
    private static final Cache LIVE = new Cache(
            task -> BackgroundWork.submit(task), PlaybackBeatProfiles::load, System::nanoTime);

    private PlaybackBeatProfiles() { }

    static void clear() { LIVE.clear(); }

    /** A BPM display remains a passive reader and cannot start analysis. */
    static FoliaTrackProfile peek(CloudMusic.PlaybackSnapshot snapshot) {
        if (!AutomixSettings.isEnabled() || !AutomixSettings.isFoliaEngine()
                || snapshot == null || !snapshot.playing || snapshot.player == null) return null;
        File source = snapshot.player.getSourceFile();
        return source == null ? null : LIVE.peek(snapshot.player, snapshot.sessionId, snapshot.songId, source);
    }

    static FoliaTrackProfile current(CloudMusic.PlaybackSnapshot snapshot) {
        // The selected engine survives switching mix OFF. It is not permission
        // to open another decoder or analyse a song for a visual effect.
        if (!AutomixSettings.isEnabled() || !AutomixSettings.isFoliaEngine()
                || snapshot == null || !snapshot.playing || snapshot.player == null) {
            LIVE.clear();
            return null;
        }
        File source = snapshot.player.getSourceFile();
        if (source == null) {
            LIVE.clear();
            return null;
        }
        return LIVE.read(snapshot.player, snapshot.sessionId, snapshot.songId, source,
                () -> stillCurrent(snapshot, source));
    }

    private static boolean stillCurrent(CloudMusic.PlaybackSnapshot expected, File source) {
        if (!AutomixSettings.isEnabled() || !AutomixSettings.isFoliaEngine()) return false;
        var now = CloudMusic.getSnapshot();
        return now != null && now.playing && now.player == expected.player
                && now.sessionId == expected.sessionId && now.songId == expected.songId
                && source.equals(now.player.getSourceFile());
    }

    private static FoliaTrackProfile load(Object owner, File source,
                                         boolean analyse, BooleanSupplier valid) {
        // File metadata, JSON parsing and decoding all stay on BackgroundWork.
        if (!FoliaModelManager.isInstalled(FoliaModelManager.Kind.BEAT_THIS)) return null;
        FoliaTrackProfile cached = FoliaTrackProfiler.peek(source);
        if (cached != null || !analyse || !valid.getAsBoolean()
                || !source.isFile() || source.length() > AutomixSettings.maxDeckBytes()) return cached;
        AudioPlayer deck = null;
        try {
            deck = new AudioPlayer(source);
            deck.setTrackName(source.getName());
            if (!valid.getAsBoolean()) return null;
            return FoliaTrackProfiler.loadOrAnalyse(deck, false);
        } finally {
            // Each temporary deck registers engine/loudness tasks. Leaving it
            // open kept one extra decoder and task set alive after every song.
            if (deck != null) deck.close();
        }
    }

    @FunctionalInterface interface Loader {
        FoliaTrackProfile load(Object owner, File source, boolean analyse, BooleanSupplier valid);
    }

    /** One current track, one pending lookup, and at most one analysis attempt. */
    static final class Cache {
        static final long RETRY_NANOS = 2_000_000_000L;
        private final Executor executor;
        private final Loader loader;
        private final LongSupplier clock;
        private volatile Entry current;

        Cache(Executor executor, Loader loader, LongSupplier clock) {
            this.executor = executor;
            this.loader = loader;
            this.clock = clock;
        }

        FoliaTrackProfile peek(Object owner, long sessionId, long songId, File source) {
            Entry entry = current;
            return entry != null && entry.owner == owner && entry.sessionId == sessionId
                    && entry.songId == songId && entry.source.equals(source) ? entry.profile : null;
        }

        synchronized FoliaTrackProfile read(Object owner, long sessionId, long songId,
                                            File source, BooleanSupplier valid) {
            Entry entry = current;
            if (entry == null || entry.owner != owner || entry.sessionId != sessionId
                    || entry.songId != songId || !entry.source.equals(source)) {
                entry = new Entry(owner, sessionId, songId, source, valid);
                current = entry;
            }
            if (entry.profile != null) return entry.profile;
            if (!entry.pending && clock.getAsLong() >= entry.retryAt) {
                entry.pending = true;
                Entry request = entry;
                try {
                    executor.execute(() -> resolve(request));
                } catch (RuntimeException rejected) {
                    entry.pending = false;
                    entry.retryAt = clock.getAsLong() + RETRY_NANOS;
                }
            }
            return entry.profile;
        }

        void clear() { current = null; }

        private boolean valid(Entry entry) {
            return current == entry && entry.valid.getAsBoolean();
        }

        private void resolve(Entry entry) {
            try {
                if (!valid(entry)) return;
                boolean analyse = !entry.attempted;
                entry.attempted = true;
                FoliaTrackProfile result = loader.load(entry.owner, entry.source, analyse, () -> valid(entry));
                if (result != null && valid(entry)) entry.profile = result;
            } catch (RuntimeException | LinkageError failure) {
                System.out.println("[TransparentMode] Beat profile unavailable: " + failure.getClass().getSimpleName());
            } finally {
                synchronized (this) {
                    entry.retryAt = clock.getAsLong() + RETRY_NANOS;
                    entry.pending = false;
                }
            }
        }

        private static final class Entry {
            final Object owner;
            final long sessionId, songId;
            final File source;
            final BooleanSupplier valid;
            volatile FoliaTrackProfile profile;
            boolean pending, attempted;
            long retryAt = Long.MIN_VALUE;

            Entry(Object owner, long sessionId, long songId, File source, BooleanSupplier valid) {
                this.owner = owner;
                this.sessionId = sessionId;
                this.songId = songId;
                this.source = source;
                this.valid = valid;
            }
        }
    }
}
