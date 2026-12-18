package com.muoniumplayer.bedrock;
import com.muoniumplayer.render.skija.SkijaHost;
import io.github.humbleui.skija.*;
import io.github.humbleui.types.Rect;
import org.junit.jupiter.api.Test;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.GL;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;
import static org.junit.jupiter.api.Assertions.*;
class Upstream280CanvasTest {
 @org.junit.jupiter.api.BeforeEach void initializeHost(){if(!com.muoniumplayer.MuoniumPlayerClient.getInstance().isReady())com.muoniumplayer.MuoniumPlayerClient.getInstance().init();}
 @Test void sonnetCanvasUsesNormalAlphaAndAnOwnedClippedSurface()throws Exception {
  assertTrue(GLFW.glfwInit());long window=0;
  try {
   GLFW.glfwDefaultWindowHints();GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_STENCIL_BITS,8);
   window=GLFW.glfwCreateWindow(320,200,"Owned Sonnet canvas",0,0);assertNotEquals(0,window);
   GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
   var client=BedrockClient.getInstance();client.bindWindow(window);client.getWindow().size(320,200,1);
   try(var stage=new StageLyrics();var recorder=new PictureRecorder();var paint=new Paint().setColor(0x80FF0000)) {
    assertTrue(stage.supportsSonnetCanvas());
    assertFalse(stage.drawSonnetCanvas(null,32,16,0,0,32,16,1));
    recorder.beginRecording(Rect.makeWH(32,16)).drawRect(Rect.makeWH(32,16),paint);
    try(var picture=recorder.finishRecordingAsPicture()) {
     assertFalse(stage.drawSonnetCanvas(picture,32,16,0,0,32,16,1));
     SkijaHost.beginFrame(0xFF0000FF);
     try {
      assertFalse(stage.drawSonnetCanvas(picture,0,16,0,0,32,16,1));
      assertTrue(stage.drawSonnetCanvas(picture,32,16,10,10,64,32,1));
     } finally {SkijaHost.endFrame();}
     Path capture=Path.of("captures/sonnet-alpha.png");Files.createDirectories(capture.getParent());SkijaHost.savePng(capture,true);
     var image=ImageIO.read(capture.toFile());int pixel=image.getRGB(20,20);
     assertEquals(255,pixel>>>24);assertEquals(128,(pixel>>>16)&255,3);assertEquals(127,pixel&255,3);
     assertEquals(0xFF0000FF,image.getRGB(150,100));
    }
   }
  } finally {SkijaHost.shutdown();if(window!=0){Callbacks.glfwFreeCallbacks(window);GLFW.glfwDestroyWindow(window);}GLFW.glfwTerminate();SessionMedia.close();}
 }
 @Test void memoryOnlySelectionCannotRestoreAFileCacheFallback()throws Exception {
  var type=com.muoniumplayer.core.settings.MediaStorage.class;
  var memory=type.getDeclaredField("memory");memory.setAccessible(true);boolean before=memory.getBoolean(null);
  var previous=com.muoniumplayer.core.ncm.music.CloudMusic.playThread;
  var songs=java.util.List.of(QueueInputRenderTest.song(125));
  var ownerType=Class.forName("com.muoniumplayer.core.ncm.music.CloudMusic$PlayThread");
  var ctor=ownerType.getDeclaredConstructor(java.util.List.class,int.class);ctor.setAccessible(true);Object owner=ctor.newInstance(songs,0);
  var method=ownerType.getDeclaredMethod("bedrockPrepareAudio",com.muoniumplayer.core.utils.Tuple.class,
   com.muoniumplayer.core.ncm.music.dto.Music.class,java.util.function.BooleanSupplier.class,boolean.class);method.setAccessible(true);
  try {
   memory.setBoolean(null,true);
   var error=assertThrows(java.lang.reflect.InvocationTargetException.class,()->method.invoke(owner,
    new com.muoniumplayer.core.utils.Tuple<>("http://127.0.0.1:1/never-connect","mp3"),songs.getFirst(),
    (java.util.function.BooleanSupplier)()->false,false));
   assertInstanceOf(IllegalStateException.class,error.getCause());
   assertNull(com.muoniumplayer.core.ncm.music.CloudMusic.player);
  } finally {memory.setBoolean(null,before);com.muoniumplayer.core.ncm.music.CloudMusic.playThread=previous;}
 }
 @Test void newUiTranslationsKeepTheSelectedLanguageAndSourcePolicy()throws Exception {
  var language=UiLanguage.global();String previous=language.selection();
  try {
   language.select("en-US");assertEquals("Accounts and sources",UiLanguage.tr("账号与音源中心"));
   assertEquals("Memory-only playback",UiLanguage.tr("仅内存播放"));
   language.select("zh-CN");assertEquals("仅内存播放",UiLanguage.tr("仅内存播放"));
  } finally {language.select(previous);}
 }
}


