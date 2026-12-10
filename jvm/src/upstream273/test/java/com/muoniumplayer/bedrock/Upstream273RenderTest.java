package com.muoniumplayer.bedrock;

import com.muoniumplayer.MuoniumPlayerClient;
import com.muoniumplayer.compat.mc.GuiScreen;
import com.muoniumplayer.compat.mc.SettingsHostAccess;
import com.muoniumplayer.compat.lwjgl2.Keyboard;
import com.muoniumplayer.core.download.DownloadCatalog;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.screens.ncm.NCMScreen;
import com.muoniumplayer.core.screens.ncm.NCMPlayerConfig;
import com.muoniumplayer.core.screens.hudstudio.HudStudioScreen;
import com.muoniumplayer.render.skija.SkijaHost;
import java.nio.file.*;
import org.junit.jupiter.api.Test;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.GL;
import static org.junit.jupiter.api.Assertions.*;

/** Actual owned-window rendering of both layouts and the new HUD studio. */
class Upstream273RenderTest {
    static void render(GuiScreen screen,int frames)throws Exception {
        for(int i=0;i<frames;i++) {
            SkijaHost.beginFrame();
            try { screen.drawHostFrame(0); } finally { SkijaHost.endFrame(); }
            Thread.sleep(16);
        }
    }
    @Test void bothPlayerLayoutsAndHudStudioReturnWithoutReplacingPlaybackOrStartingDownloads()throws Exception {
        assertTrue(GLFW.glfwInit());long window=0;
        var language=UiLanguage.global();String previousLanguage=language.selection();
        try {
            GLFW.glfwDefaultWindowHints();GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);
            GLFW.glfwWindowHint(GLFW.GLFW_STENCIL_BITS,8);
            window=GLFW.glfwCreateWindow(1440,900,"Owned upstream 2.7.3 UI regression",0,0);
            assertNotEquals(0,window);GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
            var client=BedrockClient.getInstance();client.bindWindow(window);client.getWindow().size(1440,900,1);
            MuoniumPlayerClient.getInstance().init();
            com.muoniumplayer.automix.model.FoliaModelNotice.markShownThisSession();
            Object decoder=CloudMusic.player,queue=CloudMusic.playList;
            int active=DownloadCatalog.activeTasks(),waiting=DownloadCatalog.waitingTasks();
            for(String locale:new String[]{"zh-CN","en-US"}) {
              language.select(locale);
              for(var style:NCMPlayerConfig.UiStyle.values()) {
                NCMPlayerConfig.setUiStyle(style);
                var screen=NCMScreen.getInstance();screen.reloadUiStyle();client.gui.setScreen(screen);render(screen,45);
                var rail=(com.muoniumplayer.core.screens.ncm.panels.NavigateBar)QueueScreenRenderTest.field(screen,"playlistsPanel");
                assertEquals(style==NCMPlayerConfig.UiStyle.SPLAYER,rail.isSPlayerLayout());
                screen.openSettings();render(screen,45);assertNotNull(screen.settingsSheet);
                Path settingsCapture=Path.of("captures/settings-"+style.name().toLowerCase()+"-"+locale+".png");
                Files.createDirectories(settingsCapture.getParent());SkijaHost.savePng(settingsCapture,true);
                screen.suspendHostInput();render(screen,2);assertSame(screen,client.gui.screen());
                screen.keyEvent('\0',Keyboard.KEY_ESCAPE);render(screen,45);assertNull(screen.settingsSheet);
                assertSame(screen,client.gui.screen());
                Path capture=Path.of("captures/player-"+style.name().toLowerCase()+"-"+locale+".png");
                Files.createDirectories(capture.getParent());SkijaHost.savePng(capture,true);
                SettingsHostAccess.openHudStudio();assertInstanceOf(HudStudioScreen.class,client.gui.screen());
                GuiScreen studio=client.gui.screen();assertTrue(studio.transparentHost());render(studio,45);
                studio.suspendHostInput();render(studio,2);assertSame(studio,client.gui.screen());
                SkijaHost.savePng(Path.of("captures/studio-"+style.name().toLowerCase()+"-"+locale+".png"),true);
                studio.keyEvent('\0',Keyboard.KEY_ESCAPE);render(studio,45);assertSame(screen,client.gui.screen());
                assertSame(decoder,CloudMusic.player);assertSame(queue,CloudMusic.playList);
                assertEquals(active,DownloadCatalog.activeTasks());assertEquals(waiting,DownloadCatalog.waitingTasks());
                client.gui.setScreen(null);
              }
            }
        } finally {
            language.select(previousLanguage);
            BedrockClient.getInstance().gui.setScreen(null);SkijaHost.shutdown();
            if(window!=0){Callbacks.glfwFreeCallbacks(window);GLFW.glfwDestroyWindow(window);}
            GLFW.glfwTerminate();SessionMedia.close();
        }
    }
}
