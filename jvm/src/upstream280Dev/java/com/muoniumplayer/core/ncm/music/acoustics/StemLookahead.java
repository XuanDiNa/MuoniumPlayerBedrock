package com.muoniumplayer.core.ncm.music.acoustics;

import com.muoniumplayer.automix.inference.FoliaMusicSeparator;
import com.muoniumplayer.automix.inference.FoliaMusicSeparator.Profile;
import com.muoniumplayer.automix.inference.FoliaStemSeparator;
import com.muoniumplayer.automix.model.FoliaModelManager;
import com.muoniumplayer.bedrock.UiLanguage;
import com.muoniumplayer.core.audio.ffmpeg.AudioInput;
import com.muoniumplayer.core.audio.ffmpeg.CancellationToken;
import com.muoniumplayer.core.audio.ffmpeg.FfmpegAudioDecoder;
import com.muoniumplayer.core.audio.ffmpeg.OutputSpec;
import com.muoniumplayer.core.ncm.music.AudioPlayer;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.ncm.music.CloudMusic.NextStemSource;
import com.muoniumplayer.core.settings.MediaStorage;

import java.io.File;
import java.io.IOException;

/** Prepares checkpoints from the next track's completed audio without claiming its player. */
final class StemLookahead {
    volatile boolean enabled;
    private Job next;
    private Job warming;
    private int untilCheck;
    private boolean waitingForAudio;

    private static final class Job {
        final NextStemSource source;
        final Profile profile;
        final CancellationToken cancel = new CancellationToken();
        volatile boolean ready, done;
        volatile String status;

        Job(NextStemSource source, Profile profile, String status) {
            this.source = source;
            this.profile = profile;
            this.status = status;
        }

        boolean matches(NextStemSource candidate) {
            return source.file().equals(candidate.file()) && source.generation() == candidate.generation()
                    && source.queueRevision() == candidate.queueRevision();
        }
    }

    static Profile actual(Profile requested) {
        return requested == Profile.FOUR && FoliaModelManager.stemKind() == FoliaModelManager.Kind.HTDEMUCS
                ? Profile.FOUR : Profile.SIX;
    }

    void warm(Profile requested) {
        if (MediaStorage.memoryOnly() || FoliaMusicSeparator.warm(requested)) return;
        if (warming != null && !warming.done) {
            if (warming.profile == requested) return;
            warming.cancel.cancel();
        }
        warming = new Job(null, requested, "正在预热本地模型");
        run(warming);
    }

    static int frames(File file, CancellationToken cancel) throws IOException {
        try (var decoder = FfmpegAudioDecoder.open(AudioInput.file(file.toPath()), OutputSpec.stereo(StageMaterial.RATE), cancel)) {
            long frames = Math.round(decoder.info().durationMicros() * (StageMaterial.RATE / 1_000_000d));
            if (frames < 1 || frames > Integer.MAX_VALUE) throw new IOException("Invalid stem source length");
            return (int) frames;
        }
    }

    private static void run(Job job) {
        Thread worker = new Thread(() -> {
            try {
                job.cancel.throwIfCancelled();
                Profile profile = actual(job.profile);
                if (job.source == null) {
                    if (FoliaModelManager.runtimeReady() && FoliaModelManager.isInstalled(profile.kind))
                        FoliaMusicSeparator.prewarm(profile, job.cancel);
                    return;
                }
                File file = job.source.file();
                int frames = frames(file, job.cancel);
                System.out.println("[Muonium/Tracks] lookahead=preparing channels=" + profile.channels);
                job.ready = PortableStemCache.prefetch(profile, file.toPath(), frames, job.cancel);
                job.cancel.throwIfCancelled();
                job.status = job.ready ? "下一首开头已就绪" : "预分暂缓 · 切歌后继续分轨";
                System.out.println("[Muonium/Tracks] lookahead=" + (job.ready ? "ready" : "deferred"));
            } catch (Exception | LinkageError failure) {
                if (!job.cancel.isCancelled()) {
                    job.status = failure instanceof FoliaStemSeparator.Busy
                            ? "预分暂缓 · 切歌后继续分轨" : "预分未完成 · 切歌后重试";
                    if (job.source != null)
                        System.out.println("[Muonium/Tracks] lookahead=failed type=" + failure.getClass().getSimpleName());
                }
            } finally {
                job.done = true;
            }
        }, "Muonium-Stem-Lookahead");
        worker.setDaemon(true);
        worker.setPriority(Thread.MIN_PRIORITY);
        worker.start();
    }

    void cancelNext() {
        if (next != null) next.cancel.cancel();
        next = null;
        waitingForAudio = false;
        untilCheck = 0;
    }

    void stop() {
        cancelNext();
        if (warming != null) warming.cancel.cancel();
        warming = null;
    }

    String status() {
        if (next != null) return UiLanguage.tr(next.status);
        if (waitingForAudio) return UiLanguage.tr("等待下一首音频缓存");
        if (warming != null && !warming.done) return UiLanguage.tr(warming.status);
        return null;
    }

    boolean consume(AudioPlayer deck, Profile profile) {
        boolean ready = enabled && next != null && next.ready && next.profile == profile
                && CloudMusic.matchesStemHandover(next.source, deck);
        cancelNext();
        return ready;
    }

    static boolean inRange(float position, float duration) {
        float remaining = duration - position;
        return position >= 8000 && remaining >= 3500 && remaining <= 45000;
    }

    void tick(AudioPlayer current, Profile profile) {
        if (!enabled || MediaStorage.memoryOnly()) {
            cancelNext();
            return;
        }
        if (--untilCheck > 0) return;
        untilCheck = 5;

        NextStemSource candidate = CloudMusic.preparedStemSource(current);
        if (next != null) {
            if (next.profile == profile && (candidate != null ? next.matches(candidate)
                    : CloudMusic.stemPredictionCurrent(current, next.source))) return;
            cancelNext();
        }

        waitingForAudio = false;
        if (!current.isPlayRequested() || !inRange(current.getCurrentTimeMillis(), current.getTotalTimeMillis())) return;
        if (candidate == null) {
            waitingForAudio = CloudMusic.canPredictNextStem(current);
            return;
        }
        if (candidate.file().equals(current.portableStemSource())) return;
        next = new Job(candidate, profile, "正在预分下一首开头");
        run(next);
    }
}
