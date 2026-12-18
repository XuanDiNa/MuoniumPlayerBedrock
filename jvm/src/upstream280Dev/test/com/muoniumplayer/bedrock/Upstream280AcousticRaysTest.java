package com.muoniumplayer.bedrock;

import com.muoniumplayer.core.ncm.music.acoustics.AcousticRayDebug;
import io.github.humbleui.skija.EncodedImageFormat;
import io.github.humbleui.skija.Surface;
import org.joml.Vector4f;
import org.junit.jupiter.api.Test;

import javax.imageio.ImageIO;
import java.io.ByteArrayInputStream;

import static org.junit.jupiter.api.Assertions.*;

class Upstream280AcousticRaysTest {
    @Test void clipsCrossingsBeforePerspectiveDivision() {
        var camera = WorldSpeakerTest.camera(7, 0);
        var clip = camera.projection().mul(camera.viewRotation());
        var a = new Vector4f(-1, .2f, -1, 1);
        var b = new Vector4f(.2f, .2f, 3, 1);
        assertTrue(WorldAcousticRays.project(clip, a, b));
        assertTrue(a.isFinite() && b.isFinite());
        assertTrue(Math.abs(a.x) <= 1.0001 && Math.abs(a.y) <= 1.0001);
        assertTrue(Math.abs(b.x) <= 1.0001 && Math.abs(b.y) <= 1.0001);

        a.set(0, 0, -2, 1);
        b.set(1, 0, -1, 1);
        assertFalse(WorldAcousticRays.project(clip, a, b));
        a.set(20, 0, 2, 1);
        b.set(20, 1, 3, 1);
        assertFalse(WorldAcousticRays.project(clip, a, b));
    }

    @Test void drawsRealBedrockSampleInMatchingWorldAndRetainsFrozenPaths() throws Exception {
        var camera = WorldSpeakerTest.camera(7, 0);
        var environment = WorldSpeakerTest.environment();
        var renderer = new WorldAcousticRays();
        AcousticRayDebug.setEnabled(true);
        try {
            var sample = EnvironmentGeometry.sample(environment, null);
            var paths = sample.debugPaths();
            assertNotNull(paths);
            var publish = AcousticRayDebug.class.getDeclaredMethod("publish", AcousticRayDebug.Paths.class);
            publish.setAccessible(true);
            publish.invoke(null, paths);
            assertSame(paths, WorldAcousticRays.visible(camera, environment, true));
            assertNull(WorldAcousticRays.visible(camera, environment, false));
            assertNull(WorldAcousticRays.visible(null, environment, true));
            assertNull(WorldAcousticRays.visible(WorldSpeakerTest.camera(8, 0), environment, true));
            assertNull(WorldAcousticRays.visible(WorldSpeakerTest.camera(7, 1), environment, true));

            AcousticRayDebug.toggleFreeze();
            assertTrue(AcousticRayDebug.frozen());
            assertSame(paths, WorldAcousticRays.visible(camera, environment, true));
            try (var surface = Surface.makeRasterN32Premul(640, 360)) {
                var canvas = surface.getCanvas();
                canvas.clear(0);
                renderer.draw(canvas, camera, 640, 360, paths);
                try (var image = surface.makeImageSnapshot(); var png = image.encodeToData(EncodedImageFormat.PNG)) {
                    var pixels = ImageIO.read(new ByteArrayInputStream(png.getBytes()));
                    int hitPixels = 0;
                    for (int y = 0; y < 360; y++) {
                        for (int x = 0; x < 640; x++) {
                            int px = pixels.getRGB(x, y);
                            if ((px >>> 24) > 100 && (px >> 16 & 255) > 190 && (px & 255) < 140) hitPixels++;
                        }
                    }
                    assertTrue(hitPixels > 10, "Sampled wall hits should be visible in the playfield");
                    assertEquals(0, pixels.getRGB(0, 0) >>> 24);
                }
            }
            AcousticRayDebug.toggleFreeze();
            assertNull(WorldAcousticRays.visible(camera, environment, true));
        } finally {
            AcousticRayDebug.setEnabled(false);
        }
    }

    @Test void panelPlacesAndRemovesWithoutTheShortcutAndDropsStaleRequests() {
        var panel = new WorldSpeakerPanel();
        var speaker = new WorldSpeaker();
        var camera = WorldSpeakerTest.camera(7, 0);
        var environment = WorldSpeakerTest.environment();
        var empty = EnvironmentFrame.decode(EnvironmentFrameTest.packet(), 1001, 7);
        speaker.update(camera, false, true);
        panel.update(speaker, camera, environment, true, true, true);
        assertTrue(panel.status().ready());
        panel.request(false);
        panel.update(speaker, camera, environment, true, true, false);
        assertNull(speaker.anchor(), "A click must not place after focus is lost");
        panel.request(false);
        panel.update(speaker, camera, environment, true, true, true);
        assertTrue(panel.status().placed());
        assertEquals(3.5, speaker.anchor().z(), 1e-5);
        panel.request(false);
        panel.update(speaker, camera, empty, true, true, true);
        assertTrue(panel.status().missed());
        assertTrue(panel.status().placed(), "A failed move preserves the existing source");
        panel.request(true);
        panel.update(speaker, camera, null, true, true, true);
        assertNull(speaker.anchor());

        panel.update(speaker, camera, environment, true, true, true);
        panel.request(false);
        var nextCamera = WorldSpeakerTest.camera(8, 0);
        speaker.update(nextCamera, false, true);
        panel.update(speaker, nextCamera, environment, true, true, true);
        assertFalse(panel.status().ready());
        assertNull(speaker.anchor(), "A click from the previous world must be dropped");
    }
}
