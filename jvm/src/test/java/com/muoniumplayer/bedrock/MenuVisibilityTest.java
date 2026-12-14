package com.muoniumplayer.bedrock;

import org.junit.jupiter.api.Test;
import java.util.concurrent.atomic.AtomicInteger;
import static org.junit.jupiter.api.Assertions.*;
import com.sun.jna.platform.win32.Kernel32;

class MenuVisibilityTest {
    private static String prefix(){return "Local\\MuoniumBedrock-"+java.util.UUID.randomUUID().toString().replace("-","");}
    @Test void menuStateIsLevelTriggeredAndNeverConsumesActionEvents(){
        String prefix=prefix();
        var state=Kernel32.INSTANCE.CreateEvent(null,true,false,prefix+"-16");assertNotNull(state);
        try(var visibility=new HostMenuVisibility(prefix)){
            assertFalse(visibility.isOpen());assertTrue(Kernel32.INSTANCE.SetEvent(state));
            for(int frame=0;frame<240;frame++)assertTrue(visibility.isOpen(),"reads must not reset the native menu state");
            assertTrue(Kernel32.INSTANCE.ResetEvent(state));assertFalse(visibility.isOpen());
            assertTrue(Kernel32.INSTANCE.SetEvent(state));assertTrue(visibility.isOpen());
        }finally{Kernel32.INSTANCE.CloseHandle(state);}
    }
    @Test void missingOptionalNativeStateKeepsOlderHostsAndAbsentModMenuUsable(){
        try(var visibility=new HostMenuVisibility(prefix())){assertFalse(visibility.isOpen());visibility.close();assertFalse(visibility.isOpen());}
        assertThrows(IllegalArgumentException.class,()->new HostMenuVisibility("Global\\unrelated"));
    }
    @Test void openModMenuSuppressesBoth3dModesAndCloseRestoresWithoutChangingSettings(){
        for(int mode:new int[]{1,2}){
            var settings=HostSettings.parse("{\"lyricsMode\":"+mode+",\"lyricsEnabled\":true,\"hudEnabled\":true}");
            var lyrics=new AtomicInteger();var hud=new AtomicInteger();
            BedrockOverlay.renderPassiveOverlays(settings,true,false,false,lyrics::incrementAndGet,hud::incrementAndGet);
            assertEquals(1,lyrics.get());
            for(int frame=0;frame<120;frame++)
                BedrockOverlay.renderPassiveOverlays(settings,true,false,true,lyrics::incrementAndGet,hud::incrementAndGet);
            assertEquals(1,lyrics.get(),"ModMenu must suppress the 3D draw rather than change the lyric setting");
            assertEquals(121,hud.get(),"unrelated HUD remains independent");
            assertTrue(settings.lyricsEnabled());assertEquals(mode,settings.lyricsMode());
            BedrockOverlay.renderPassiveOverlays(settings,true,false,false,lyrics::incrementAndGet,hud::incrementAndGet);
            assertEquals(2,lyrics.get(),"the first frame after closing restores lyrics");
        }
    }
    @Test void flatLyricsAndCinematicVisibilityKeepTheirExistingPolicy(){
        var flat=HostSettings.parse("{\"lyricsMode\":0,\"lyricsEnabled\":true}");
        var calls=new AtomicInteger();
        BedrockOverlay.renderPassiveOverlays(flat,true,false,true,calls::incrementAndGet,()->{});
        assertEquals(1,calls.get());
        BedrockOverlay.renderPassiveOverlays(flat,true,true,true,calls::incrementAndGet,()->{});
        assertEquals(1,calls.get(),"cinematic hiding still applies to flat lyrics");
    }
}
