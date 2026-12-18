package com.muoniumplayer.bedrock;
import com.muoniumplayer.MuoniumPlayerClient;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.ncm.music.dto.Music;
import com.muoniumplayer.core.screens.ncm.NCMScreen;
import com.muoniumplayer.core.screens.ncm.panels.*;
import com.muoniumplayer.core.rendering.ui.AbstractWidget;
import com.muoniumplayer.render.skija.SkijaHost;
import org.junit.jupiter.api.Test;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.GL;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
class QueueInputRenderTest {
 static Object field(Object object,String name)throws Exception {var f=object.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(object);}
 static Music song(int id){return new com.google.gson.Gson().fromJson("{\"id\":"+id+",\"name\":\"Offline "+id+"\",\"dt\":180000}",Music.class);}
 static void frame(Runnable render){SkijaHost.beginFrame();try{render.run();}finally{SkijaHost.endFrame();}}
 @Test void newPopoverKeepsQueueAndCancelsAnUncommittedDragOnFocusLoss()throws Exception {
  assertTrue(GLFW.glfwInit());long window=0;
  try {
   GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_STENCIL_BITS,8);
   window=GLFW.glfwCreateWindow(1280,720,"Owned 2.8 queue",0,0);GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
   var c=BedrockClient.getInstance();c.bindWindow(window);c.getWindow().size(1280,720,1);MuoniumPlayerClient.getInstance().init();
   com.muoniumplayer.automix.model.FoliaModelNotice.markShownThisSession();
   var current=song(111);CloudMusic.playList=new java.util.concurrent.CopyOnWriteArrayList<>(List.of(current));
   CloudMusic.currentlyPlaying=current;CloudMusic.curIdx=0;CloudMusic.clearQueuedNextSongs();
   CloudMusic.playNext(song(222));CloudMusic.playNext(song(333));
   var before=CloudMusic.getQueuedNextSongs().stream().map(Music::getId).toList();var decoder=CloudMusic.player;
   var screen=NCMScreen.getInstance();c.gui.setScreen(screen);QueueScreenRenderTest.settle(screen);
   var surface=(QueuePopover)screen.queueSurface();surface.setOpen(true);QueueScreenRenderTest.settle(screen);
   var content=(PlayQueuePanel)field(surface,"content");var rows=(List<?>)field(content,"rows");assertEquals(2,rows.size());
   var begin=Arrays.stream(PlayQueuePanel.class.getDeclaredMethods()).filter(m->m.getName().equals("beginDrag")).findFirst().orElseThrow();
   begin.setAccessible(true);begin.invoke(content,rows.getFirst(),0d);assertNotNull(field(content,"draggingRow"));
   screen.suspendHostInput();assertNull(field(content,"draggingRow"));
   assertEquals(before,CloudMusic.getQueuedNextSongs().stream().map(Music::getId).toList());assertSame(decoder,CloudMusic.player);
   screen.keyEvent('\0',com.muoniumplayer.compat.lwjgl2.Keyboard.KEY_ESCAPE);QueueScreenRenderTest.settle(screen);
   assertFalse(surface.isOpen());assertSame(screen,c.gui.screen());
   assertEquals(before,CloudMusic.getQueuedNextSongs().stream().map(Music::getId).toList());
  } finally {BedrockClient.getInstance().gui.setScreen(null);CloudMusic.clearQueuedNextSongs();SkijaHost.shutdown();if(window!=0){Callbacks.glfwFreeCallbacks(window);GLFW.glfwDestroyWindow(window);}GLFW.glfwTerminate();SessionMedia.close();}
 }
}
