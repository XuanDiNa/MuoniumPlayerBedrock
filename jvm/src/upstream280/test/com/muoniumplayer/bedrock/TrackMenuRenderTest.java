package com.muoniumplayer.bedrock;
import com.muoniumplayer.automix.model.FoliaModelNotice;


import com.muoniumplayer.MuoniumPlayerClient;
import com.muoniumplayer.compat.lwjgl2.Mouse;
import com.muoniumplayer.core.ncm.music.CloudMusic;
import com.muoniumplayer.core.rendering.ui.AbstractWidget;
import com.muoniumplayer.core.rendering.ui.container.Panel;
import com.muoniumplayer.core.screens.ncm.NCMScreen;
import com.muoniumplayer.core.screens.ncm.NCMPlayerConfig;
import com.muoniumplayer.core.screens.ncm.SPlayerStyle;
import com.muoniumplayer.core.screens.ncm.panels.CssTransition;
import com.muoniumplayer.core.screens.ncm.panels.DropdownMenu;
import com.muoniumplayer.render.skija.SkijaHost;
import com.sun.jna.Pointer;
import com.sun.jna.platform.win32.User32;
import com.sun.jna.platform.win32.WinDef;
import java.nio.file.*;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.*;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.GL;
import static org.junit.jupiter.api.Assertions.*;

/** Real Skija widgets and mouse state in our own hidden HWND; no game or global input. */
class TrackMenuRenderTest {
    static long window;
    static NCMScreen screen;
    static Object field(Object o,String n)throws Exception {var f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f.get(o);}
    static void set(Object o,String n,Object v)throws Exception {var f=o.getClass().getDeclaredField(n);f.setAccessible(true);f.set(o,v);}
    static double number(Object o,String n)throws Exception {return ((Number)field(o,n)).doubleValue();}
    static void frame(Runnable draw) {SkijaHost.beginFrame();try {draw.run();}finally {SkijaHost.endFrame();}}
    static void frames(DropdownMenu m,double x,double y)throws Exception {
        for(int i=0;i<14;i++){frame(()->m.renderWidget(x,y,0));Thread.sleep(16);}
    }
    static void button(boolean down) {
        var hwnd=new WinDef.HWND(Pointer.createConstant(GLFWNativeWin32.glfwGetWin32Window(window)));
        User32.INSTANCE.SendMessage(hwnd,down?0x201:0x202,new WinDef.WPARAM(down?1:0),new WinDef.LPARAM(20|(20<<16)));
        assertEquals(down,Mouse.isButtonDown(0),"Owned HWND must exercise the real polling path");
    }
    @BeforeAll static void init()throws Exception {
        System.setProperty("muonium.bedrock.offlineTest","true");assertTrue(GLFW.glfwInit());
        GLFW.glfwDefaultWindowHints();GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_STENCIL_BITS,8);
        window=GLFW.glfwCreateWindow(1440,900,"Owned track menu regression",0,0);assertNotEquals(0,window);
        GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
        var c=BedrockClient.getInstance();c.bindWindow(window);c.getWindow().size(1440,900,1);
        MuoniumPlayerClient.getInstance().init();com.muoniumplayer.automix.model.FoliaModelNotice.markShownThisSession();
        screen=NCMScreen.getInstance();c.gui.setScreen(screen);
        for(int i=0;i<45;i++){frame(()->screen.drawHostFrame(0));Thread.sleep(16);}
    }
    @AfterEach void reset()throws Exception {
        button(false);screen.isModalOverlayActive();
        var bar=(AbstractWidget<?>)field(screen,"controlsBar");
        bar.getChildren().removeIf(w->w instanceof DropdownMenu && w!=uncheckedField(bar,"trackMenu"));
    }
    static Object uncheckedField(Object o,String n){try{return field(o,n);}catch(Exception e){throw new AssertionError(e);}}
    @AfterAll static void close() {
        BedrockClient.getInstance().gui.setScreen(null);SkijaHost.shutdown();
        if(window!=0){Callbacks.glfwFreeCallbacks(window);GLFW.glfwDestroyWindow(window);}GLFW.glfwTerminate();SessionMedia.close();
    }
    static DropdownMenu menu(Panel host,AtomicInteger clicked,boolean above)throws Exception {
        var m=new DropdownMenu();host.addChild(m);
        var items=(DropdownMenu.Items)()->List.of(DropdownMenu.Item.submenu(null,"More actions",
                DropdownMenu.Item.item(null,"Copy song name",clicked::incrementAndGet),
                DropdownMenu.Item.item(null,"Copy song ID",clicked::incrementAndGet)));
        if(above){var anchor=new Panel();host.addChild(anchor);anchor.setBounds(100,12,20,20);m.showAbove(items,null,anchor);m.toFront(host);}
        else m.showAtScreen(items,null,host.getX()+100,host.getY()+100);
        frame(()->m.renderWidget(-100,-100,0));return m;
    }
    static double rowX(DropdownMenu m)throws Exception{return m.getX()+number(m,"menuX")+SPlayerStyle.px(20);}
    static double rowY(DropdownMenu m)throws Exception{return m.getY()+number(m,"menuY")+SPlayerStyle.px(20);}
    @Test void submenuAnimatesAndItsVisibleChildCanBeClicked()throws Exception {
        var host=new Panel();host.setBounds(0,0,700,500);var clicked=new AtomicInteger();var m=menu(host,clicked,false);
        double x=rowX(m),y=rowY(m);assertTrue(m.onMouseClicked(x-m.getX(),y-m.getY(),0));frames(m,x,y);
        assertTrue(((CssTransition)field(m,"submenuReveal")).value()>.9,"More actions must become visible");
        double sx=m.getX()+number(m,"submenuX")+SPlayerStyle.px(20),sy=m.getY()+number(m,"submenuY")+SPlayerStyle.px(20);
        frames(m,sx,sy);Files.createDirectories(Path.of("captures"));SkijaHost.savePng(Path.of("captures/more-actions.png"),true);
        assertTrue(m.onMouseClicked(sx-m.getX(),sy-m.getY(),0));assertEquals(1,clicked.get());assertFalse(m.isOpen());
    }
    @Test void crossingTheSubmenuGapDoesNotCollapseIt()throws Exception {
        var host=new Panel();host.setBounds(0,0,700,500);var m=menu(host,new AtomicInteger(),false);
        frames(m,rowX(m),rowY(m));
        double gapX=m.getX()+number(m,"menuX")+number(m,"menuWidth")+SPlayerStyle.px(2);
        frame(()->m.renderWidget(gapX,uncheckedNumber(m,"submenuY")+m.getY()+SPlayerStyle.px(20),0));
        assertEquals(0,field(m,"submenuIndex"),"Four-pixel transit gap must keep the child open");m.close();
    }
    static double uncheckedNumber(Object o,String n){try{return number(o,n);}catch(Exception e){throw new AssertionError(e);}}
    @Test void playerBarSubmenuStaysWithinTheExpandedMenuHitArea()throws Exception {
        var host=new Panel();host.setBounds(0,500,700,40);var m=menu(host,new AtomicInteger(),true);
        var anchor=new Panel();host.addChild(anchor);anchor.setBounds(100,12,20,20);
        m.showAbove(()->List.of(DropdownMenu.Item.item(null,"Add to playlist",()->{}),
                DropdownMenu.Item.item(null,"Output",()->{}),DropdownMenu.Item.item(null,"Speed",()->{}),
                DropdownMenu.Item.item(null,"Reload",()->{}),DropdownMenu.Item.item(null,"Search",()->{}),
                DropdownMenu.Item.submenu(null,"More actions",DropdownMenu.Item.item(null,"Copy name",()->{}),
                        DropdownMenu.Item.item(null,"Copy ID",()->{}))),null,anchor);
        frame(()->m.renderWidget(-100,-100,0));
        double row=m.getY()+number(m,"menuY")+SPlayerStyle.px(4+32*5+16);
        frames(m,rowX(m),row);
        assertTrue(Math.abs(m.getY()+number(m,"submenuY")-row)<SPlayerStyle.px(60),
                "Toolbar submenu must align near More actions, rather than clamp to its forty-pixel parent bar");
        assertTrue(number(m,"submenuY")+number(m,"submenuHeight")<=m.getHeight(),"All child actions must stay inside the upward-expanded widget");m.close();
    }
    @Test void openDropdownAndTheWholeDismissPressBelongToTheOverlay()throws Exception {
        var bar=(Panel)field(screen,"controlsBar");var m=menu(bar,new AtomicInteger(),false);
        assertTrue(screen.isModalOverlayActive(),"Row and toolbar dropdowns must gate raw seek/volume polling");
        button(true);assertTrue(screen.isModalOverlayActive());
        var progress=(AbstractWidget<?>)field(bar,"progressStrip");set(progress,"pressed",true);
        frame(()->progress.renderWidget(bar.getX()+bar.getWidth()*.6,bar.getY(),0));
        assertEquals(false,field(progress,"pressed"),"Actual polling progress widget must cancel a menu-owned press");
        assertEquals(true,field(progress,"prevLeftDown"),"Dismissal remains owned until release");m.close();
        frames(m,-100,-100);
        assertTrue(m.isHidden());
        assertTrue(screen.isModalOverlayActive(),"A held dismissal cannot become a fresh seek after fade-out");
        button(false);assertFalse(screen.isModalOverlayActive(),"A new click must work after release");
    }
    @Test void dropdownClickDoesNotReachAnIndependentUnderlyingTree()throws Exception {
        var bar=(Panel)field(screen,"controlsBar");var m=menu(bar,new AtomicInteger(),false);
        var old=field(screen,"currentPanel");var hits=new AtomicInteger();
        var underneath=new com.muoniumplayer.core.screens.ncm.NCMPanel(){@Override public void onInit(){} @Override public boolean onMouseClicked(double x,double y,int b){hits.incrementAndGet();return true;}};
        underneath.setBounds(0,0,1440,900);underneath.setClickable(true);set(screen,"currentPanel",underneath);
        try {
            var dispatch=NCMScreen.class.getDeclaredMethod("dispatchClick",double.class,double.class,int.class,boolean.class,int.class);dispatch.setAccessible(true);
            dispatch.invoke(screen,10d,10d,0,false,-1);
            assertEquals(0,hits.get(),"Popup dismissal must not also click the content tree");assertFalse(m.isOpen());
        } finally {set(screen,"currentPanel",old);m.close();}
    }
    @Test void settingsEntryOpensOriginalSheetWithoutStartingBackgroundActions()throws Exception {
        Object player=CloudMusic.player,queue=CloudMusic.playList;
        int downloads=com.muoniumplayer.core.download.DownloadCatalog.activeTasks();var legacyRequests=new AtomicInteger();
        HostToolsScreen.ordinarySettings(legacyRequests::incrementAndGet);
        var tools=new HostToolsScreen();BedrockClient.getInstance().gui.setScreen(tools);
        try {
            tools.actionPerformed(new com.muoniumplayer.compat.mc.GuiButton(5,0,0,20,20,"Settings"));
            assertSame(screen,BedrockClient.getInstance().gui.screen(),"Settings entry must open the original player UI");
            assertNotNull(screen.settingsSheet,"Original global settings sheet must be open");
            for(int i=0;i<30;i++){frame(()->screen.drawHostFrame(0));Thread.sleep(16);}
            Files.createDirectories(Path.of("captures"));SkijaHost.savePng(Path.of("captures/original-global-settings.png"),true);
            screen.suspendHostInput();assertNotNull(screen.settingsSheet);
            assertSame(player,CloudMusic.player);assertSame(queue,CloudMusic.playList);
            assertEquals(downloads,com.muoniumplayer.core.download.DownloadCatalog.activeTasks());assertEquals(0,legacyRequests.get());
        } finally {
            BedrockClient.getInstance().gui.setScreen(screen);
            if(screen.settingsSheet!=null){screen.keyEvent('\0',com.muoniumplayer.compat.lwjgl2.Keyboard.KEY_ESCAPE);for(int i=0;i<30;i++){frame(()->screen.drawHostFrame(0));Thread.sleep(16);}}
        }
    }
    @Test void originalSettingsExposeAnExplicitShortcutEntry() {
        var requests=new AtomicInteger();HostToolsScreen.ordinarySettings(requests::incrementAndGet);
        try {
            var categories=com.muoniumplayer.core.screens.hud.HudSettingsModel.categories();
            var category=java.util.Arrays.stream(categories).filter(c->c.id.equals("host-shortcuts")).findFirst();
            assertTrue(category.isPresent(),"Original settings must expose a visible Shortcuts category");
            var entry=category.get().groups[0].entries[0];
            assertEquals(0,requests.get(),"Opening settings must not implicitly navigate");
            var invoke=entry.getClass().getMethod("activate");invoke.invoke(entry);
            assertEquals(1,requests.get(),"An explicit shortcut action must enqueue exactly one host settings request");
        } catch(ReflectiveOperationException e) {throw new AssertionError(e);}
        finally {HostToolsScreen.ordinarySettings(null);}
    }
    @Test void escapeAndFocusLossCancelMenusWithoutClosingThePlayer()throws Exception {
        var bar=(Panel)field(screen,"controlsBar");var m=menu(bar,new AtomicInteger(),false);
        screen.keyEvent('\0',com.muoniumplayer.compat.lwjgl2.Keyboard.KEY_ESCAPE);
        assertFalse(m.isOpen());assertSame(screen,BedrockClient.getInstance().gui.screen());
        frames(m,-100,-100);m.showAtScreen(()->List.of(DropdownMenu.Item.item(null,"Copy",()->fail("Focus loss cannot run an action"))),null,30,30);
        set(screen,"pendingClickActive",true);screen.suspendHostInput();
        assertFalse(m.isOpen());assertEquals(false,field(screen,"pendingClickActive"));
        assertSame(screen,BedrockClient.getInstance().gui.screen());
    }
}
