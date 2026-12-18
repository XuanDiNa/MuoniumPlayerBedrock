package com.muoniumplayer.bedrock;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class Upstream280AcousticSnapshotTest {
    @Test
    void unknownCellsInsideSnapshotDoNotReflectOrFormAnOpening() {
        byte[] raw = EnvironmentFrameTest.packet();
        for (int y = -16; y <= 16; y++) {
            for (int z = -16; z <= 16; z++) {
                WorldSpeakerTest.cell(raw, 2, y, z, 255);
            }
        }
        var sample = Acoustic261Test.sample(raw);
        assertEquals(0, sample.tapCount());
        assertEquals(0f, sample.enclosure());
        assertNotNull(sample.reflectionView());
    }
}
