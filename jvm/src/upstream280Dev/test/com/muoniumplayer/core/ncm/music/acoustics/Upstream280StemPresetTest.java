package com.muoniumplayer.core.ncm.music.acoustics;

import com.muoniumplayer.automix.inference.FoliaMusicSeparator.Profile;
import com.muoniumplayer.automix.inference.PortablePlatform;
import com.muoniumplayer.core.ncm.music.AudioPlayer;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.lang.reflect.Field;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

class Upstream280StemPresetTest {
    @TempDir Path temporary;

    @Test
    void consecutiveManualTrackChangesKeepTheLatestDynamicPresetWhenStemsAttach() throws Exception {
        assumeTrue(PortablePlatform.SUPPORTED);
        var constructor = PortableTracks.class.getDeclaredConstructor();
        constructor.setAccessible(true);
        var tracks = constructor.newInstance();
        var previous = CloudMusic.player;
        var field = field(PortableTracks.class, "field");
        var pending = field(PortableTracks.class, "pending");
        var continueOnTrackChange = field(PortableTracks.class, "continueOnTrackChange");
        var wave = makeWave();
        var decks = new AudioPlayer[3];
        try {
            for (int i = 0; i < decks.length; i++) decks[i] = new AudioPlayer(wave.toFile());
            field(PortableTracks.class, "enabled").setBoolean(tracks, true);
            continueOnTrackChange.setBoolean(tracks, true);
            CloudMusic.player = decks[0];
            tracks.tick(false);
            field.set(tracks, TrackField.initial(6).gain(2, -6).preset(TrackField.Preset.CLOCKWISE));
            mixer(tracks).phase = 1.25;

            CloudMusic.player = decks[1];
            tracks.tick(false);
            assertEquals(2, tracks.field().count());
            assertEquals(TrackField.Preset.CLOCKWISE, tracks.field().preset);
            assertEquals(1.25, tracks.phase());
            var interrupted = request(pending);
            pending.set(tracks, interrupted);
            tracks.preset(TrackField.Preset.REVERSE);

            CloudMusic.player = decks[2];
            tracks.tick(false);
            assertEquals(TrackField.Preset.REVERSE, tracks.field().preset);
            assertNull(pending.get(tracks));
            tracks.preset(TrackField.Preset.PULSE);
            tracks.speed(2);
            mixer(tracks).phase = 2.25;
            var request = request(pending);
            var material = StageMaterial.streaming(48_000, Profile.SIX);
            field(request.getClass(), "preview").set(request, material);
            pending.set(tracks, request);

            tracks.tick(false);
            assertEquals(6, tracks.field().count());
            assertEquals(TrackField.Preset.PULSE, tracks.field().preset);
            assertEquals(2, tracks.field().speed);
            assertEquals(-6, tracks.field().gain(2));
            assertEquals(2.25, tracks.phase());

            field(request.getClass(), "result").set(request, material);
            field(request.getClass(), "done").setBoolean(request, true);
            tracks.tick(false);
            assertFalse(tracks.preparing());
            assertTrue(tracks.field().moving());
            assertEquals(TrackField.Preset.PULSE, tracks.field().preset);
            assertEquals(2.25, tracks.phase());
        } finally {
            CloudMusic.player = previous;
            tracks.tick(false);
            for (AudioPlayer deck : decks) if (deck != null) deck.close();
        }
    }

    private static Field field(Class<?> owner, String name) throws ReflectiveOperationException {
        Field field = owner.getDeclaredField(name);
        field.setAccessible(true);
        return field;
    }

    private static Object request(Field pending) throws ReflectiveOperationException {
        var constructor = pending.getType().getDeclaredConstructor(Profile.class);
        constructor.setAccessible(true);
        return constructor.newInstance(Profile.SIX);
    }

    private static PortableMix mixer(PortableTracks tracks) throws ReflectiveOperationException {
        Object deck = field(PortableTracks.class, "bound").get(tracks);
        return (PortableMix) field(deck.getClass(), "mix").get(deck);
    }

    private Path makeWave() throws Exception {
        int rate = 48_000, bytes = rate * 4;
        var wave = ByteBuffer.allocate(44 + bytes).order(ByteOrder.LITTLE_ENDIAN);
        wave.putInt(0x46464952).putInt(36 + bytes).putInt(0x45564157).putInt(0x20746d66).putInt(16);
        wave.putShort((short) 1).putShort((short) 2).putInt(rate).putInt(rate * 4);
        wave.putShort((short) 4).putShort((short) 16).putInt(0x61746164).putInt(bytes);
        return Files.write(temporary.resolve("stereo.wav"), wave.array());
    }
}
