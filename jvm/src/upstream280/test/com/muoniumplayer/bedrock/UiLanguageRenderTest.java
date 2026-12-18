package com.muoniumplayer.bedrock;


import com.muoniumplayer.MuoniumPlayerClient;
import com.muoniumplayer.core.management.FontManager;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.screens.hud.HudSettingsModel;
import com.muoniumplayer.core.screens.hud.GuiHudEditorPro;
import com.muoniumplayer.core.screens.ncm.MusicSourceOverlay;
import com.muoniumplayer.core.settings.HudConfig;
import com.muoniumplayer.render.skija.SkijaHost;
import org.junit.jupiter.api.Test;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.opengl.GL;
import java.nio.file.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.*;

class UiLanguageRenderTest {
    @Test void localizedSourceMenuAndHudRenderWithQueuePreserved()throws Exception{
        assumeTrue(Boolean.getBoolean("muonium.language.fixture"));
        assertTrue(GLFW.glfwInit());long window=0;
        var language=UiLanguage.global();String previous=language.selection();
        var presentation=UiPresentation.global();var oldPresentation=presentation.snapshot();
        boolean oldWorldLyrics=HudConfig.worldLyricsEnabled;
        int oldCategory=HudConfig.hudEditorLastCategory;
        var queue=CloudMusic.playList;var decoder=CloudMusic.player;
        try{
            GLFW.glfwDefaultWindowHints();GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_STENCIL_BITS,8);
            window=GLFW.glfwCreateWindow(1280,720,"Owned language UI fixture",0,0);assertNotEquals(0,window);
            GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
            var client=BedrockClient.getInstance();client.bindWindow(window);client.getWindow().size(1280,720,1);
            MuoniumPlayerClient.getInstance().init();
            var output=Path.of("screenshots");Files.createDirectories(output);
            for(String tag:UiLanguage.tags()){
                if(tag.equals("system"))continue;
                language.select(tag);
                var menu=new com.muoniumplayer.core.screens.ncm.AccountManagerOverlay();menu.onInit();
                for(int i=0;i<32;i++){
                    SkijaHost.beginFrame(0);
                    try{menu.setBounds(0,0,1280,720);menu.renderWidget(0,0,0);}finally{SkijaHost.endFrame();}
                    Thread.sleep(16);
                }
                SkijaHost.savePng(output.resolve(tag+"-sources.png"));menu.dispose();
                var categories=HudSettingsModel.categories();
                for(int i=0;i<categories.length;i++)if(categories[i].title.equals("界面与主题")){HudConfig.hudEditorLastCategory=i;break;}
                var editor=new HostHudEditor();client.gui.setScreen(editor);
                for(int i=0;i<24;i++){
                    SkijaHost.beginFrame(0);try{editor.drawHostFrame(0);}finally{SkijaHost.endFrame();}Thread.sleep(16);
                }
                SkijaHost.savePng(output.resolve(tag+"-hud.png"));
                var search=GuiHudEditorPro.class.getDeclaredField("searchQuery");search.setAccessible(true);
                search.set(editor,language.text("界面语言"));
                var input=GuiHudEditorPro.class.getDeclaredField("searchInput");input.setAccessible(true);
                ((com.muoniumplayer.compat.mc.GuiTextField)input.get(editor)).setText(language.text("界面语言"));
                for(int i=0;i<20;i++){
                    SkijaHost.beginFrame(0);try{editor.drawHostFrame(0);}finally{SkijaHost.endFrame();}Thread.sleep(16);
                }
                SkijaHost.savePng(output.resolve(tag+"-language.png"));
                var rows=GuiHudEditorPro.class.getDeclaredField("rows");rows.setAccessible(true);
                assertTrue(((java.util.List<?>)rows.get(editor)).stream().anyMatch(row->{
                    try{var field=row.getClass().getDeclaredField("entry");field.setAccessible(true);
                        var item=(HudSettingsModel.Entry)field.get(row);return item!=null&&item.getLabel().equals("界面语言");
                    }catch(ReflectiveOperationException failure){throw new AssertionError(failure);}
                }),"The visible language label must be searchable: "+tag);
                assertSame(queue,CloudMusic.playList);assertSame(decoder,CloudMusic.player);
            }
            language.select("en-US");HudConfig.worldLyricsEnabled=true;
            for(String layout:UiPresentation.layouts()){
                presentation.selectLayout(layout);
                for(String label:new String[]{"桌面歌词对齐","播放器主题","3D 字幕帧率"}){
                    client.gui.setScreen(null);
                    var categories=HudSettingsModel.categories();
                    for(int i=0;i<categories.length;i++){
                        final String target=label;
                        if(java.util.Arrays.stream(categories[i].groups).flatMap(g->java.util.Arrays.stream(g.entries))
                            .anyMatch(e->e.getLabel().equals(target))){HudConfig.hudEditorLastCategory=i;break;}
                    }
                    var editor=new HostHudEditor();client.gui.setScreen(editor);
                    String query=language.text(label);
                    UiPresentationRenderTest.set(editor,"searchQuery",query);
                    ((com.muoniumplayer.compat.mc.GuiTextField)UiPresentationRenderTest.field(editor,"searchInput")).setText(query);
                    for(int i=0;i<10;i++)UiPresentationRenderTest.frame(editor);
                    var rows=(java.util.List<?>)UiPresentationRenderTest.field(editor,"rows");
                    HudSettingsModel.Entry target=null;
                    for(Object row:rows)if(UiPresentationRenderTest.rowEntry(row) instanceof HudSettingsModel.Entry e&&e.getLabel().equals(label)){target=e;break;}
                    assertNotNull(target,"English setting must remain visible: "+label);
                    String original=target.getValueText();String[] choices=target.getChoices();
                    UiPresentationRenderTest.set(editor,"openChoice",target);
                    for(int i=0;i<3;i++)UiPresentationRenderTest.frame(editor);
                    int[] drop=ThemeDropdownRenderTest.drop(editor);assertNotNull(drop);
                    SkijaHost.savePng(output.resolve("en-US-"+presentation.snapshot().layout()+"-"+
                        (label.equals("播放器主题")?"themes":label.equals("桌面歌词对齐")?"alignment":"frame-rate")+".png"));
                    int index=ThemeDropdownRenderTest.item(editor,drop,0);
                    assertTrue(index>=0&&index<choices.length);
                    int[] point=UiPresentationRenderTest.physicalPoint(editor,drop[0]+20,drop[1]+4+drop[4]/2);
                    editor.clickEvent(point[0],point[1],0);
                    assertEquals(choices[index],target.getValueText(),"Translated dropdown must select the raw choice");
                    assertNull(UiPresentationRenderTest.field(editor,"openChoice"));
                    target.setChoice(original);client.gui.setScreen(null);
                    assertSame(queue,CloudMusic.playList);assertSame(decoder,CloudMusic.player);
                }
            }
            // Body renderer must have a Hangul-capable fallback, not empty boxes.
            componentPages(output);
            asianComponentPages(output);
            assertTrue(FontManager.pf12.font.canDisplay('한')||java.util.Arrays.stream(FontManager.pf12.fallBackFonts).anyMatch(f->f.canDisplay('한')));
            assertFalse(SkijaHost.isDisabled());
        }finally{
            language.select(previous);HudConfig.hudEditorLastCategory=oldCategory;
            HudConfig.worldLyricsEnabled=oldWorldLyrics;
            presentation.selectLayout(UiPresentation.layouts()[oldPresentation.layout()]);
            SkijaHost.shutdown();if(window!=0)GLFW.glfwDestroyWindow(window);GLFW.glfwTerminate();
        }
    }
    private static void componentPages(Path output)throws Exception{
        var language=UiLanguage.global();language.select("zh-CN");
        var downloads=new com.muoniumplayer.core.screens.ncm.DownloadManagerOverlay();
        var fonts=new com.muoniumplayer.core.screens.ncm.FontPickerOverlay();
        var active=com.muoniumplayer.core.management.UiFontLibrary.getActive();
        var fontConfig=com.muoniumplayer.core.settings.ConfigPaths.UI_FONT;
        byte[] before=fontConfig.isFile()?Files.readAllBytes(fontConfig.toPath()):null;
        int tasks=com.muoniumplayer.core.download.DownloadCatalog.activeTasks();
        // Initialize static tables in Chinese, then reopen both pages in English.
        downloads.onInit();fonts.onInit();downloads.handleEscape();fonts.handleEscape();
        language.select("en-US");
        downloads=new com.muoniumplayer.core.screens.ncm.DownloadManagerOverlay();downloads.onInit();
        fonts=new com.muoniumplayer.core.screens.ncm.FontPickerOverlay();fonts.onInit();
        for(var page:java.util.List.of(downloads,fonts)){
            for(int i=0;i<40;i++){
                SkijaHost.beginFrame(0);try{page.setBounds(0,0,1280,720);page.renderWidget(-1,-1,0);}finally{SkijaHost.endFrame();}Thread.sleep(16);
            }
            var labels=new java.util.TreeSet<String>();collectLabels(page,labels);
            String name=page==downloads?"downloads":"fonts";
            Files.writeString(output.resolve("en-US-"+name+"-labels.json"),new com.google.gson.Gson().toJson(labels));
            SkijaHost.savePng(output.resolve("en-US-"+name+".png"));
            if(page==downloads){
                assertTrue(labels.containsAll(java.util.List.of("Download manager","All","Installed","Not installed","Tasks","Graphics","Fonts","Audio","Tools")),labels.toString());
                for(String label:labels)assertFalse(hasHan(label),"Untranslated download label: "+label);
            }else{
                assertTrue(labels.containsAll(java.util.List.of("System fonts","My files","Built-in","Choose font file","Font folder","Restore built-in","Built-in font")),labels.toString());
                // OS-provided font names are intentionally not translated.
                for(String label:labels)assertFalse(label.contains("字体")||label.contains("内置")||label.contains("含中文")||label.contains("粗体"),"Untranslated picker label: "+label);
            }
        }
        assertEquals(tasks,com.muoniumplayer.core.download.DownloadCatalog.activeTasks(),"Opening pages must not start downloads");
        assertSame(active,com.muoniumplayer.core.management.UiFontLibrary.getActive(),"Opening the picker must not select a font");
        assertArrayEquals(before,fontConfig.isFile()?Files.readAllBytes(fontConfig.toPath()):null);
        downloads.handleEscape();fonts.handleEscape();
        for(int i=0;i<50;i++){
            SkijaHost.beginFrame(0);try{downloads.renderWidget(-1,-1,0);fonts.renderWidget(-1,-1,0);}finally{SkijaHost.endFrame();}Thread.sleep(16);
        }
        assertTrue(downloads.shouldClose());assertTrue(fonts.shouldClose());
    }
    private static boolean hasHan(String text){return text.codePoints().anyMatch(c->Character.UnicodeScript.of(c)==Character.UnicodeScript.HAN);}
    private static void asianComponentPages(Path output)throws Exception{
        var language=UiLanguage.global();
        var queue=CloudMusic.playList;var player=CloudMusic.player;
        var active=com.muoniumplayer.core.management.UiFontLibrary.getActive();
        for(String tag:java.util.List.of("zh-TW","zh-CN","ja-JP","ko-KR","id-ID","vi-VN")){
            language.select(tag);
            String sample;
            try(var input=UiLanguageRenderTest.class.getResourceAsStream("/muonium/lang/"+tag+".json")){
                var pack=com.google.gson.JsonParser.parseString(new String(input.readAllBytes(),java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
                sample=pack.entrySet().stream().map(e->e.getValue().getAsString()).collect(java.util.stream.Collectors.joining());
            }
            for(int cp:sample.codePoints().filter(Character::isLetter).distinct().toArray())assertTrue(FontManager.pf12.font.canDisplay(cp)||
                java.util.Arrays.stream(FontManager.pf12.fallBackFonts).anyMatch(f->f.canDisplay(cp)),tag+" missing glyph U+"+Integer.toHexString(cp));
            var downloads=new com.muoniumplayer.core.screens.ncm.DownloadManagerOverlay();downloads.onInit();
            var fonts=new com.muoniumplayer.core.screens.ncm.FontPickerOverlay();fonts.onInit();
            for(var page:java.util.List.of(downloads,fonts)){
                for(int i=0;i<24;i++){
                    SkijaHost.beginFrame(0);try{page.setBounds(0,0,1280,720);page.renderWidget(-1,-1,0);}finally{SkijaHost.endFrame();}Thread.sleep(16);
                }
                var labels=new java.util.TreeSet<String>();collectLabels(page,labels);
                String name=page==downloads?"downloads":"fonts";
                SkijaHost.savePng(output.resolve(tag+"-"+name+".png"));
                Files.writeString(output.resolve(tag+"-"+name+"-labels.json"),new com.google.gson.Gson().toJson(labels));
                assertTrue(labels.contains(language.text(page==downloads?"下载管理":"内置字体")),tag+": "+name);
                if(!tag.startsWith("zh-")){
                    assertFalse(labels.contains("Download manager"));assertFalse(labels.contains("Restore built-in"));
                }
            }
            downloads.handleEscape();fonts.handleEscape();
            assertSame(queue,CloudMusic.playList);assertSame(player,CloudMusic.player);
            assertSame(active,com.muoniumplayer.core.management.UiFontLibrary.getActive());
        }
    }
    private static void collectLabels(com.muoniumplayer.core.rendering.ui.AbstractWidget<?> widget,java.util.Set<String> labels)throws Exception{
        if(widget instanceof com.muoniumplayer.core.rendering.ui.widgets.LabelWidget label)labels.add(label.getLabel());
        // Expressive action buttons draw their captured caption directly.
        for(var field:widget.getClass().getDeclaredFields())if(field.getName().equals("val$caption")){
            field.setAccessible(true);labels.add((String)((java.util.function.Supplier<?>)field.get(widget)).get());
        }
        for(var child:widget.getChildren())collectLabels(child,labels);
    }
}
