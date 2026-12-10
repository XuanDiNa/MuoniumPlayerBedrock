"""Small platform policies for the 2.7 UI; no game hooks or network work here."""
import json
import re


def apply(root,rel,text):
    if rel.endswith('/MpPartyClient.java'):
        # Bedrock has only explicit direct rooms. A persistent local identity
        # must not trigger the Java server-plugin discovery packets.
        marker='return h.selfUuid() != null;'
        assert text.count(marker)==1
        text=text.replace(marker,'return h.canSend() && h.selfUuid() != null;',1)
    if rel.endswith('/HostToolsScreen.java'):
        text=text.replace('    public static void openPlayer(){',
            '    public static boolean bindingSettingsAvailable(){return ordinarySettings!=null;}\n'
            '    public static void openBindingSettings(){if(ordinarySettings!=null)ordinarySettings.run();}\n'
            '    public static void openGlobalSettings(){openPlayer();NCMScreen.getInstance().openSettings();}\n    public static void openPlayer(){',1)
        text=text.replace('            if(i==5)button.enabled=ordinarySettings!=null;','',1)
        text=text.replace('case 5 -> {if(ordinarySettings!=null)ordinarySettings.run();}',
            'case 5 -> openGlobalSettings();',1)
    if rel.endswith('/BedrockOverlay.java'):
        text=text.replace('panel.open(HostToolsScreen.entry());requestFocus=true;',
            'panel.open(NCMScreen.getInstance());NCMScreen.getInstance().openSettings();requestFocus=true;',1)
    if rel.endswith('/DropdownMenu.java'):
        text=text.replace('    public boolean isOpen() {',
            '    public boolean isInputBlocking() { return this.open || this.closing; }\n\n    public boolean isOpen() {',1)
        text=text.replace('        double shown = this.reveal.advance(now);',
            '        double shown = this.reveal.advance(now);\n        this.submenuReveal.advance(now);',1)
        text=text.replace('this.hovered < 0 && this.pointerInSubmenu(localX, localY)',
            'this.hovered < 0 && (this.pointerInSubmenu(localX, localY) || this.pointerInSubmenuGap(localX, localY))',1)
        marker='    private boolean pointerInSubmenu(double localX, double localY) {'
        text=text.replace(marker,'''    private boolean pointerInSubmenuGap(double x, double y) {
        if (this.submenuIndex < 0) return false;
        double left = this.submenuLeft ? this.submenuX + this.submenuWidth : this.menuX + this.menuWidth;
        double right = this.submenuLeft ? this.menuX : this.submenuX;
        double row = this.rowTopOf(this.submenuIndex);
        return x >= left && x <= right && y >= Math.min(row, this.submenuY)
                && y <= Math.max(row + ITEM_HEIGHT, this.submenuY + this.submenuHeight);
    }

''' +marker,1)
        text=text.replace('    private int submenuAt(double localX, double localY) {',
            '    private int submenuAt(double localX, double localY) {\n        if (this.submenuIndex < 0) return -1;',1)
        text=text.replace('                this.setSubmenu(index, System.nanoTime());',
            '                this.setSubmenu(index, System.nanoTime());\n                this.layoutSubmenu();',1)
        text=text.replace('this.getParentHeight() - COLLISION_PADDING - this.submenuHeight',
            '(this.above ? this.getHeight() : this.getParentHeight()) - COLLISION_PADDING - this.submenuHeight',1)
    if rel.endswith('/AnnouncementChecker.java'):
        text=(root/'jvm/src/main/java/com/muoniumplayer/core/update/AnnouncementChecker.java').read_text(encoding='utf-8')
    if rel.endswith('/HudPresetDomain.java'):
        # Classic editor placement belongs to this device and must not be
        # imported from a shared appearance preset.
        text=text.replace('            .exclude("材质迁移标记由原配置维护",',
            '            .exclude("Bedrock editor placement is device-local", "hudEditorLastCategory", '
            '"hudEditorPanelX", "hudEditorPanelY", "hudEditorPanelScaleW", "hudEditorPanelScaleH")\n'
            '            .exclude("材质迁移标记由原配置维护",',1)
    if rel.endswith('/CinematicRuntime.java'):
        start=text.index('        double width=RenderSystem.getLayoutWidth(),height=RenderSystem.getLayoutHeight();')
        end=text.index('    static final class Probe',start)
        # 2.7 CineBars/Transition now use Skija GUI units themselves. The old
        # layout-to-GUI correction would apply the scale twice.
        text=text[:start]+'        CineTransition.render();CineBars.render();\n    }\n'+text[end:]
    if rel.endswith('/ClassicNavigateBar.java'):
        text=text.replace('btnAnnouncement.setUnreadBadge(() -> AnnouncementChecker.hasUnread());','// No remote announcement badge on the owned tools entry.')
        text=text.replace('return "查看公告";', 'return "播放器工具 / Player tools";')
        text=text.replace('NCMScreen.getInstance().openAnnouncements();',
            'com.muoniumplayer.bedrock.BedrockClient.getInstance().gui.setScreen(new com.muoniumplayer.bedrock.HostToolsScreen());')
        text=text.replace('''        if (DownloadCatalog.shouldShowEntry() && railFitsDownloads(railWidth)) return 6;
        return railFitsAnnouncement(railWidth) ? 5 : 4;''','        return 6;')
        text=text.replace('return (railWidth - 2 * RAIL_SURFACE_INSET - 3.0 * 4) / 5.0 >= 18.5;',
                          'return true;')
        text=text.replace('''this.announcementButton.setHidden(!railFitsAnnouncement(this.getWidth() - 16)
                    || DownloadCatalog.shouldShowEntry());''','this.announcementButton.setHidden(false);')
        text=text.replace('btnDownloads.setPosition(railSlotX(DownloadCatalog.shouldShowEntry()\n'
            '                    && railFitsDownloads(Math.max(1, this.getWidth() - 16)) ? 5 : 4, actionWidth), 2);',
            'btnDownloads.setPosition(railSlotX(5, actionWidth), 2);')
        text=text.replace('double iconScale = 1.13 + hoverAnimation * .08 - pressAnimation * .055;',
            'double iconScale = Math.min(1.13 + hoverAnimation * .08 - pressAnimation * .055, Math.max(1d,getWidth()-2d)/17.2d);')
    elif rel.endswith('/NavigateBar.java'):
        text=text.replace('SPlayerIcons.MEGAPHONE','SPlayerIcons.SETTINGS')
        text=text.replace('announcement.setTooltip("公告");','announcement.setTooltip("播放器工具 / Player tools");')
        text=text.replace('() -> "公告",','() -> "播放器工具 / Player tools",')
        text=text.replace('NCMScreen.getInstance().openAnnouncements()',
            'com.muoniumplayer.bedrock.BedrockClient.getInstance().gui.setScreen(new com.muoniumplayer.bedrock.HostToolsScreen())')
        text=text.replace('announcement.setHidden(!AnnouncementChecker.hasUnread());','announcement.setHidden(false);')
        text=text.replace('if (AnnouncementChecker.hasUnread()) width += gap + this.buttonSize();',
            'width += gap + this.buttonSize();')
    if rel.endswith('/HudConfig.java'):
        # The retained Classic editor still owns these saved placement keys.
        fields={'hudEditorLastCategory':('int','0'), 'hudEditorPanelX':('float','-1f'),
                'hudEditorPanelY':('float','-1f'),'hudEditorPanelScaleW':('float','-1f'),
                'hudEditorPanelScaleH':('float','-1f')}
        declarations='''
    public static final String HUD_EDITOR_UI_BUILTIN="builtin", HUD_EDITOR_UI_MCONFIG="mconfig",
            HUD_EDITOR_UI_ONECONFIG="oneconfig", HUD_EDITOR_UI_MODERNUI="modernui";
    public static volatile String hudEditorUi=HUD_EDITOR_UI_BUILTIN;
'''
        declarations+='\n'.join('    public static '+kind+' '+name+'='+default+';' for name,(kind,default) in fields.items())
        text=text.replace('public final class HudConfig {','public final class HudConfig {\n'+declarations,1)
        loads='\n'.join('        '+name+' = '+('getInt' if kind=='int' else 'getFloat')+'(o,"'+name+'",'+name+');' for name,(kind,_) in fields.items())
        text=text.replace('public static void applyJson(JsonObject o) {','public static void applyJson(JsonObject o) {\n'+loads,1)
        saves='\n'.join('            o.addProperty("'+name+'",'+name+');' for name in fields)
        text=text.replace('JsonObject o = new JsonObject();','JsonObject o = new JsonObject();\n'+saves,1)
    if rel.endswith('/HudSettingsModel.java'):
        text=text.replace('        ACTION\n','        INFO,\n        ACTION\n',1)
        text=text.replace('        public final Kind kind;','''        private Supplier<String[]> liveChoices;
        public Entry liveChoices(Supplier<String[]> source) { liveChoices=source; return this; }
        public final Kind kind;''',1)
        text=text.replace('        public String[] getChoices() {','''        public String[] getChoices() {
            if(liveChoices!=null)return liveChoices.get();''',1)
    if rel.endswith('/CloudMusic.java'):
        text=text.replace('activeFade != null','automixPlayback.current() != null').replace('activeFade!=null','automixPlayback.current()!=null')
        text=text.replace('activeFade == null','automixPlayback.current() == null').replace('activeFade==null','automixPlayback.current()==null')
        text=text.replace('                com.muoniumplayer.bedrock.ProgressiveAudio.discard(bedrockOwnedToken);\n','')
        text=text.replace('                if (!analysisSubmitted) finishArmPreparation(preparation);',
                          '                com.muoniumplayer.bedrock.ProgressiveAudio.discard(bedrockOwnedToken);\n                if (!analysisSubmitted) finishArmPreparation(preparation);')
    if rel.endswith('/AutomixPlanner.java'):
        text=text.replace('    static AutomixPlan planClassic(', '    public static AutomixPlan planClassic(',1)
    if rel.endswith('/QueueSurface.java'):
        text=text.replace('public interface QueueSurface {','''public interface QueueSurface {
    /** Cancel a gesture without closing the queue or changing its contents. */
    default void suspendHostInput() {}''',1)
    if rel.endswith('/PlayQueuePanel.java') and 'void suspendHostInput()' not in text:
        text=text.replace('    private void cancelDrag() {','''    @Override public void suspendHostInput() { cancelDrag(); }
    private void cancelDrag() {''',1)
    if rel.endswith('/QueuePopover.java'):
        text=text.replace('public class QueuePopover extends NCMPanel implements QueueSurface {',
            '''public class QueuePopover extends NCMPanel implements QueueSurface {
    @Override public void suspendHostInput() { this.content.cancelDragForEmbed(); }''',1)
    if rel.endswith('/HudStudioScreen.java'):
        marker='    private void step() {'
        assert text.count(marker)==1
        text=text.replace(marker,'''    @Override public boolean transparentHost() { return true; }
    @Override public boolean hostBackClosing() { return clock.closing(); }
    @Override public void suspendHostInput() {
        pressedTarget=null;
        chrome.endGrip();
        if(panelLayout!=null)edit.closeOverlays(panelLayout);
        drag.update(false,0,mouseX,mouseY,bounds);
        super.suspendHostInput();
    }
''' +marker)
    if rel.endswith('/SettingsHostAccess.java'):
        text=text.replace('com.muoniumplayer.bedrock.HostToolsScreen.openHudEditor();','''var client=BedrockClient.getInstance();
        GuiScreen parent=client.gui.screen();
        client.gui.setScreen(new com.muoniumplayer.core.screens.hudstudio.HudStudioScreen(
                ()->client.gui.setScreen(parent)));''')
    if rel.endswith('/MuoniumPlayerClient.java'):
        text=text.replace('MOD_VERSION = "0.20.2"','MOD_VERSION = "0.21.0"')
    if rel.endswith('/MuoniumPlayerExtension.java'):
        # The settings badge, onboarding and preset export identify this port.
        # Upstream provenance stays in SOURCE-MANIFEST.json and release notes.
        marker='public static final String VERSION = "2.7.3";'
        assert text.count(marker)==1
        text=text.replace(marker,'public static final String VERSION = com.muoniumplayer.MuoniumPlayerClient.MOD_VERSION;')
    if '/core/screens/' in '/'+rel and not rel.endswith(('/HudSettingsModel.java','/NCMPlayerConfig.java')):
        from language_overlay import literals
        keys=set(json.loads((root/'jvm/src/main/resources/muonium/lang/en-US.json').read_text(encoding='utf-8')))
        keys.update(json.loads((root/'jvm/src/main/resources/muonium/lang/upstream273-en-US.json').read_text(encoding='utf-8')))
        text=re.sub(r'com\.muoniumplayer\.bedrock\.UiLanguage\.tr\(("(?:\\.|[^"\\])*")\)',r'\1',text)
        # Enum/static table labels are translated by their getters, never at
        # initialization, so reopening after a locale change takes effect.
        if not rel.endswith(('/NCMTheme.java','/FullscreenLyricStyle.java','/ThemeColorSource.java','/FoliaBackgroundOptions.java','/HudItem.java','/StudioPanel.java')):
            text=literals(text,keys)
    from upstream273_language_overlay import apply as settings_language
    return settings_language(rel,text)
