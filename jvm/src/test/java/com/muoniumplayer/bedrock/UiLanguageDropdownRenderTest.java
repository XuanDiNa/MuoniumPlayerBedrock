package com.muoniumplayer.bedrock;

import com.muoniumplayer.MuoniumPlayerClient;
import com.muoniumplayer.core.management.FontManager;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.screens.hud.HudSettingsModel;
import com.muoniumplayer.core.settings.HudConfig;
import com.muoniumplayer.render.skija.SkijaHost;
import org.junit.jupiter.api.Test;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.opengl.GL;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

/** Checks actual Skia glyphs, not only AWT's separate canDisplay results. */
class UiLanguageDropdownRenderTest {
    @Test void koreanLanguageChoiceDrawsAndCanBeSelectedInBothEditors()throws Exception{
        assertTrue(GLFW.glfwInit());long window=0;
        var language=UiLanguage.global();String oldLanguage=language.selection();
        var presentation=UiPresentation.global();var oldPresentation=presentation.snapshot();
        int oldCategory=HudConfig.hudEditorLastCategory;
        var queue=CloudMusic.playList;var player=CloudMusic.player;
        try{
            GLFW.glfwDefaultWindowHints();GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_STENCIL_BITS,8);
            window=GLFW.glfwCreateWindow(1280,720,"Owned language choice fixture",0,0);assertNotEquals(0,window);
            GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
            var client=BedrockClient.getInstance();client.bindWindow(window);client.getWindow().size(1280,720,1);
            MuoniumPlayerClient.getInstance().init();
            var output=Path.of("screenshots");Files.createDirectories(output);
            // Some existing CJK caches contain no Hangul. Use registered Latin
            // fonts as that boundary, without copying player caches or relying
            // on a machine's installed fonts. The Korean fallback must suffice.
            var fontCache=FontManager.class.getDeclaredField("fonts");fontCache.setAccessible(true);
            var cached=(Map<String,java.awt.Font>)fontCache.get(null);
            var oldRegular=cached.get("/muonium/fonts/pf_normal.ttf");
            var oldBold=cached.get("/muonium/fonts/pf_middleblack.ttf");
            var latinRegular=FontManager.builtinTextMain(false);var latinBold=FontManager.builtinTextMain(true);
            assertFalse(latinRegular.canDisplay('한'));assertFalse(latinBold.canDisplay('한'));
            presentation.selectMotion(UiPresentation.motions()[2]);
            verifyDropdowns(output,"bundled",queue,player);
            try{
                assertTrue(FontManager.applyFullFontAssets(latinRegular,latinBold,null,null));
                for(char ch:"한국어".toCharArray()){
                    assertTrue(FontManager.pf12.getStringWidthD(String.valueOf(ch))>0,"Regular Korean fallback missing: "+ch);
                    assertTrue(FontManager.pf12bold.getStringWidthD(String.valueOf(ch))>0,"Bold Korean fallback missing with a non-Hangul cache: "+ch);
                }
                verifyDropdowns(output,"non-hangul-cache",queue,player);
            }finally{FontManager.applyFullFontAssets(oldRegular,oldBold,null,null);}
        }finally{
            language.select(oldLanguage);HudConfig.hudEditorLastCategory=oldCategory;
            presentation.selectLayout(UiPresentation.layouts()[oldPresentation.layout()]);
            presentation.selectMotion(UiPresentation.motions()[oldPresentation.motion()]);
            SkijaHost.shutdown();if(window!=0)GLFW.glfwDestroyWindow(window);GLFW.glfwTerminate();
        }
    }
    private static void verifyDropdowns(Path output,String scenario,Object queue,Object player)throws Exception{
        var language=UiLanguage.global();var presentation=UiPresentation.global();var client=BedrockClient.getInstance();
        // Both measuring and drawing must resolve real glyphs in Skia.
        for(char ch:"한국어".toCharArray()){
            assertTrue(FontManager.pf12.getStringWidthD(String.valueOf(ch))>0,"Regular Skia glyph missing: "+ch);
            assertTrue(FontManager.pf12bold.getStringWidthD(String.valueOf(ch))>0,"Bold Skia dropdown glyph missing: "+ch);
        }
        for(String layout:UiPresentation.layouts()){
            language.select("en-US");presentation.selectLayout(layout);client.gui.setScreen(null);
            var categories=HudSettingsModel.categories();
            for(int i=0;i<categories.length;i++)
                if(Arrays.stream(categories[i].groups).flatMap(g->Arrays.stream(g.entries))
                    .anyMatch(e->e.getLabel().equals("界面语言"))){HudConfig.hudEditorLastCategory=i;break;}
            var screen=new HostHudEditor();client.gui.setScreen(screen);
            String query=language.text("界面语言");UiPresentationRenderTest.set(screen,"searchQuery",query);
            ((com.muoniumplayer.compat.mc.GuiTextField)UiPresentationRenderTest.field(screen,"searchInput")).setText(query);
            for(int i=0;i<10;i++)UiPresentationRenderTest.frame(screen);
            HudSettingsModel.Entry entry=null;
            for(Object row:(List<?>)UiPresentationRenderTest.field(screen,"rows"))
                if(UiPresentationRenderTest.rowEntry(row) instanceof HudSettingsModel.Entry e&&e.getLabel().equals("界面语言")){entry=e;break;}
            assertNotNull(entry);assertEquals("한국어",entry.getChoices()[5]);
            UiPresentationRenderTest.set(screen,"openChoice",entry);
            UiPresentationRenderTest.set(screen,"choiceScroll",5);
            for(int i=0;i<4;i++)UiPresentationRenderTest.frame(screen);
            int[] drop=ThemeDropdownRenderTest.drop(screen);assertNotNull(drop);
            int index=ThemeDropdownRenderTest.item(screen,drop,0);assertEquals(5,index);
            Path png=output.resolve("language-korean-choice-"+scenario+"-"+presentation.snapshot().layout()+".png");
            SkijaHost.savePng(png);
            var image=javax.imageio.ImageIO.read(png.toFile());
            int[] start=UiPresentationRenderTest.physicalPoint(screen,drop[0]+12,drop[1]+4);
            int[] end=UiPresentationRenderTest.physicalPoint(screen,drop[0]+drop[2]-36,drop[1]+4+drop[4]);
            int ink=0;
            for(int y=Math.max(0,start[1]);y<Math.min(image.getHeight(),end[1]);y++)
                for(int x=Math.max(0,start[0]);x<Math.min(image.getWidth(),end[0]);x++){
                    int pixel=image.getRGB(x,y);
                    if(((pixel>>16)&255)>120&&((pixel>>8)&255)>120&&(pixel&255)>120)ink++;
                }
            assertTrue(ink>12,"Korean choice must draw visible text pixels: "+scenario+" / "+layout);
            int[] point=UiPresentationRenderTest.physicalPoint(screen,drop[0]+20,drop[1]+4+drop[4]/2);
            screen.clickEvent(point[0],point[1],0);
            assertEquals("ko-KR",language.locale());assertNull(UiPresentationRenderTest.field(screen,"openChoice"));
            assertSame(queue,CloudMusic.playList);assertSame(player,CloudMusic.player);
            client.gui.setScreen(null);
        }
    }
}
