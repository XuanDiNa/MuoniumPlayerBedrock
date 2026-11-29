"""Localize explicit UI literals, never rendering input, songs or lyric data.

The vendor stays read-only. Settings identifiers/choice values remain raw; only
their editor presentation is translated. Catalog membership is an explicit
allowlist so paths, protocol values and unreviewed constants are not rewritten.
"""
import hashlib
import json
import re
from pathlib import Path

UI = 'com.muoniumplayer.bedrock.UiLanguage'
COMPONENTS = 'com.muoniumplayer.bedrock.UiLanguageComponents'
TOKEN = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
OWNED = ['CacheManagerScreen.java', 'HostToolsScreen.java', 'RoomProxyScreen.java', 'RoomVoice.java']


def once(text, before, after):
    assert text.count(before) == 1, before[:120]
    return text.replace(before, after)


def literals(text, keys, protected=()):
    aliases={'打开播放器 / Player':'打开播放器','HUD 编辑 / Edit HUD':'HUD 编辑',
             '预设管理 / Presets':'预设管理','迷你播放器 / Mini player':'迷你播放器',
             '岛内搜索 / Island search':'岛内搜索','普通设置 / Settings':'设置',
             '关闭 / Close':'关闭界面','播放器工具 / Player tools':'播放器工具'}
    def replace(match):
        token = match[0]
        if any(start<=match.start()<end for start,end in protected):return token
        if not token.startswith('"'):
            return token
        try:
            value = json.loads(token)
        except ValueError:
            return token
        # A switch label must remain a Java compile-time constant.
        if value not in keys or re.search(r'\bcase\s*$', text[max(0, match.start()-20):match.start()]):
            return token
        return UI+'.tr('+json.dumps(aliases.get(value,value),ensure_ascii=False)+')'
    return TOKEN.sub(replace, text)


def source_config(text):
    policy='com.muoniumplayer.bedrock.MusicSourcePreferences'
    text=once(text,'private static MusicPlatform musicSourcePlatform = MusicPlatform.NETEASE;',
              'private static MusicPlatform musicSourcePlatform;')
    text=once(text,'musicSourcePlatform = MusicPlatform.NETEASE;',
              'musicSourcePlatform = '+policy+'.defaultPlatform();')
    text=text.replace('musicSourcePlatform == null ? MusicPlatform.NETEASE : musicSourcePlatform',
                      'musicSourcePlatform == null ? '+policy+'.defaultPlatform() : musicSourcePlatform')
    text=text.replace('platform == null ? MusicPlatform.NETEASE : platform',
                      'platform == null ? '+policy+'.defaultPlatform() : platform')
    return text


def source_menu(text):
    text=once(text,'"无需登录 · 搜索并播放 YouTube 音频"',
              '"搜索并播放 YouTube 音频；部分内容可能需要登录"')
    start=text.index('        gridRow(feed, 0, cell -> officialCell(')
    end=text.index('        gridRow(feed, 3, this::gdCell',start)
    text=text[:start]+'''        final java.util.List<MusicPlatform> sourceOrder =
                com.muoniumplayer.bedrock.MusicSourcePreferences.order();
        for(int rowIndex=0;rowIndex<3;rowIndex++){
            final int first=rowIndex*3;
            gridRow(feed,rowIndex,cell -> officialCell(cell,first,sourceOrder.get(first)),
                    cell -> officialCell(cell,first+1,sourceOrder.get(first+1)),
                    cell -> officialCell(cell,first+2,sourceOrder.get(first+2)));
        }
''' + text[end:]
    text=once(text,'final LabelWidget note = label(card, () -> accountLine(platform), FontManager.pf12);',
        '''final LabelWidget note = label(card, () -> accountLine(platform), FontManager.pf12);
        // The full notice is readable by hovering the card or its subtitle;
        // selecting a source never opens a blocking confirmation dialog.
        card.setTooltip(() -> platform.getDisplayName() + "\\n"
                + com.muoniumplayer.bedrock.MusicSourcePreferences.notice(platform));
        note.setTooltip(() -> accountLine(platform) + "\\n"
                + com.muoniumplayer.bedrock.MusicSourcePreferences.notice(platform));''')
    # Keep rights/region information visible without requiring a tooltip.
    text=once(text,'sectionLabel(strip(feed, LABEL_ROW), "选择音源",',
        '''sectionLabel(strip(feed, LABEL_ROW), com.muoniumplayer.bedrock.UiLanguage.global().chinese()
                ? "选择音源" : "选择音源 · 中国平台可能有地区或账号限制",''')
    text=once(text,'() -> accountLine(platform), FontManager.pf12);',
        '''() -> (!com.muoniumplayer.bedrock.UiLanguage.global().chinese()
                && com.muoniumplayer.bedrock.MusicSourcePreferences.chineseService(platform)
                ? com.muoniumplayer.bedrock.UiLanguage.tr("地区／账号限制") + " · " : "")
                + accountLine(platform), FontManager.pf12);''')
    return text


def model(text):
    anchor='new Group("设置界面", HudSettingsIcons.MODERN_UI,'
    text=once(text,'if (getLabel().toLowerCase().contains(lowerQuery)) return true;',
        '''if (getLabel().toLowerCase(java.util.Locale.ROOT).contains(lowerQuery)) return true;
            if (com.muoniumplayer.bedrock.UiLanguage.tr(getLabel()).toLowerCase(java.util.Locale.ROOT).contains(lowerQuery)) return true;
            if (description != null && com.muoniumplayer.bedrock.UiLanguage.tr(description).toLowerCase(java.util.Locale.ROOT).contains(lowerQuery)) return true;''')
    return once(text,anchor,anchor+'''
                                choice("界面语言", "跟随系统或手动选择。重新打开界面后生效，不停止音乐；缺少翻译时回退英语。",
                                        () -> com.muoniumplayer.bedrock.UiLanguage.global().label(),
                                        () -> com.muoniumplayer.bedrock.UiLanguage.global().next(),
                                        com.muoniumplayer.bedrock.UiLanguage.choices(),
                                        value -> com.muoniumplayer.bedrock.UiLanguage.global().selectLabel(value)),''')


def editor(text):
    # Translate before measuring/trimming, while leaving setting model IDs and
    # choice setters unchanged. Avoid the choice comparison's raw current value.
    for expression in ['category.title','group.title','active.title','row.title',
                       'row.entry.description','entry.description','category.description','category.subtitle','active.subtitle']:
        text=re.sub(r'(?<![\w.])'+re.escape(expression)+r'\b',UI+'.tr('+expression+')',text)
    expressions=['row.entry.getLabel()','entry.getLabel()','setting.getLabel()',
                 'row.entry.getValueText()','entry.getValueText()']
    text=re.sub(r'(?<![\w.])(?:'+'|'.join(re.escape(e) for e in expressions)+r')',
                lambda match:UI+'.hud('+match[0]+')',text)
    # The theme discriminator is model identity, not presentation text.
    text=text.replace('"设置页主题".equals('+UI+'.hud(entry.getLabel()))', '"设置页主题".equals(entry.getLabel())')
    text=text.replace('fr.getStringWidth(choice)', 'fr.getStringWidth('+UI+'.tr(choice))')
    text=text.replace('fr.trim(choice,', 'fr.trim('+UI+'.tr(choice),')
    text=text.replace('fr.trim(hints[index],', 'fr.trim('+UI+'.tr(hints[index]),')
    text=text.replace('HudSettingsModel.formatValue(setting, setting.getValue())',
                      UI+'.hud(HudSettingsModel.formatValue(setting, setting.getValue()))')
    text=text.replace(UI+'.tr(category.title), navX + 36',
                      'FontManager.pf12bold.trim('+UI+'.tr(category.title), Math.max(20, navW - 48)), navX + 36')
    text=text.replace('drawText(FontManager.pf12bold, '+UI+'.hud(row.entry.getLabel()), row.x + 14, row.y + 8, TEXT_PRIMARY);',
              'drawText(FontManager.pf12bold, FontManager.pf12bold.trim('+UI+'.hud(row.entry.getLabel()), Math.max(20, controlLeft - row.x - 24)), row.x + 14, row.y + 8, TEXT_PRIMARY);')
    text=text.replace('searchQuery.trim().toLowerCase()', 'searchQuery.trim().toLowerCase(java.util.Locale.ROOT)')
    return text


def controls(text):
    # Enum identities and provider quality codes stay untouched.
    text=once(text,'return Quality.displayNameOf(quality);','return '+UI+'.tr(Quality.displayNameOf(quality));')
    return text.replace('CloudMusic.playMode.getDisplayName()',UI+'.tr(CloudMusic.playMode.getDisplayName())')


def lyric_options(text):
    # Display metadata is translated on read, not when its static tables load.
    text=text.replace('spec.label',UI+'.tr(spec.label)')
    for expression in ['FoliaBackgroundOptions.readOption(spec)', 'FoliaBackgroundOptions.actionValue(spec)',
                       'FoliaBackgroundOptions.formatValue(spec, value)']:
        text=text.replace(expression,UI+'.tr('+expression+')')
    for name in ['FLUID_STYLE_NAMES','LAYER_OPACITY_LABELS','FLUID_SLIDER_LABELS',
                 'TILT_COLOR_NAMES','CAPPELLA_AVATAR_NAMES']:
        text=re.sub(r'\b'+name+r'\[[^\]]+\]',lambda m:UI+'.tr('+m[0]+')',text)
    return text


def component_pages(text, font_picker=False):
    if not font_picker:
        for expression in ['FILTER_LABELS[slot]', 'labels[slot]']:
            text=text.replace('() -> '+expression,'() -> '+UI+'.tr('+expression+')')
        text=once(text,'new LabelWidget(item.name(),', 'new LabelWidget(() -> '+COMPONENTS+'.component(item.name()),')
        text=text.replace('value.detail() + " · "',COMPONENTS+'.component(value.detail()) + " · "')
        text=text.replace('current.actionLabel() : ""',UI+'.tr(current.actionLabel()) : ""')
        text=once(text,'installed + " 已就绪 · " + missing + " 未安装 · " + active + " 个任务"',
                  COMPONENTS+'.format("%d 已就绪 · %d 未安装 · %d 个任务", installed, missing, active)')
        text=once(text,'waiting + " 个任务等待网络恢复 · 部分数据已保留，可继续下载"',
                  COMPONENTS+'.format("%d 个任务等待网络恢复 · 部分数据已保留，可继续下载", waiting)')
    else:
        for expression in ['SECTIONS[section]', 'captions[index]']:
            text=text.replace('() -> '+expression,'() -> '+UI+'.tr('+expression+')')
        text=text.replace('activeFont().getDisplayName()',COMPONENTS+'.fontName(activeFont())')
        text=once(text,'font::getDisplayName','() -> '+COMPONENTS+'.fontName(font)')
        text=text.replace('font.getDisplayName() + " · " + font.describe()',
                          COMPONENTS+'.fontName(font) + " · " + '+COMPONENTS+'.fontDescription(font)')
        text=once(text,'if (font.getDisplayName().toLowerCase(Locale.ROOT).contains(needle)) return true;',
            'if (font.getDisplayName().toLowerCase(Locale.ROOT).contains(needle)) return true;\n'
            '        if ('+COMPONENTS+'.fontName(font).toLowerCase(Locale.ROOT).contains(needle)) return true;')
        text=once(text,'"可选字体 " + counts[filterMotion.section()] + " 款 · 点选即应用"',
                  COMPONENTS+'.format("可选字体 %d 款 · 点选即应用", counts[filterMotion.section()])')
        text=once(text,'"找到 " + matches + " 款字体 · 中文名与英文族名均可搜索"',
                  COMPONENTS+'.format("找到 %d 款字体 · 中文名与英文族名均可搜索", matches)')
        text=once(text,'return UiFontLibrary.getStatus();','return '+COMPONENTS+'.fontStatus(UiFontLibrary.getStatus());')
        text=once(text,'"SF Pro + 苹方 · 随 mod 打包"','"Noto Sans + Noto Sans CJK · 随 mod 打包"')
    return text


def generate(root, reference, out, report):
    catalog=json.loads((root/'jvm/src/main/resources/muonium/lang/en-US.json').read_text(encoding='utf-8'))
    keys=set(catalog)
    inputs={}
    base=reference/'muonium-common/src/main/java'
    for path in (base/'com/muoniumplayer/core/screens').rglob('*.java'):
        rel=path.relative_to(base)
        if path.name in {'MuoniumKeysBridge.java'}:
            continue
        inputs[rel]=path
    # Already generated adapters win over vendor source.
    # Only adapters produced during this invocation may override vendor input.
    # Old generated copies can contain our previous pass and must not be adapted
    # a second time on an incremental build.
    for generated in list(report):
        path=root/generated['output']
        if path.suffix!='.java':continue
        rel=path.relative_to(out)
        if '/screens/' in '/'+rel.as_posix() or '/party/ui/' in '/'+rel.as_posix() or path.name=='UiFontLibrary.java':
            inputs[rel]=path
    owned=root/'jvm/src/main/java/com/muoniumplayer/bedrock'
    for name in OWNED:
        inputs[Path('com/muoniumplayer/bedrock')/name]=owned/name
    platform=Path('com/muoniumplayer/core/ncm/music/MusicPlatform.java')
    inputs[platform]=base/platform
    for rel,path in inputs.items():
        original_hash=hashlib.sha256(path.read_bytes()).hexdigest()
        old=path.read_text(encoding='utf-8-sig');text=old
        if path.name=='NCMPlayerConfig.java':text=source_config(text)
        elif path.name=='MusicSourceOverlay.java':text=source_menu(text)
        elif path.name=='HudSettingsModel.java':text=model(text)
        elif path.name=='GuiHudEditorPro.java':text=editor(text)
        elif path.name=='ControlsBar.java':text=controls(text)
        elif path.name=='LyricStyleQuickPanel.java':text=lyric_options(text)
        elif path.name=='DownloadManagerOverlay.java':text=component_pages(text)
        elif path.name=='FontPickerOverlay.java':text=component_pages(text,True)
        elif path.name=='UiFontLibrary.java':
            # Only the native dialog title; stored names, IDs and status payloads stay raw.
            text=once(text,r'open.invoke(null, "\u9009\u62e9\u5b57\u4f53\u6587\u4ef6",',
                      'open.invoke(null, '+UI+'.tr("选择字体文件"),')
        elif path.name in {'FullscreenLyricStyle.java','ThemeColorSource.java'}:
            text=once(text,'return displayName;', 'return '+UI+'.tr(displayName);')
        elif path.name=='MusicPlatform.java':
            text=once(text,'return displayName;', 'return '+UI+'.tr(displayName);')
        elif path.name=='NcmSheet.java':
            text=once(text,'final LabelWidget caption = label(host, () -> text, FontManager.pf12bold);',
                'final LabelWidget caption = label(host, () -> text, FontManager.pf12bold);\n        caption.setTooltip(() -> text);')
            text=once(text,'caption.setColor(NCMScreen.getColor(NCMScreen.ColorType.SECONDARY_TEXT));',
                '''caption.setMaxWidth(Math.max(1, host.getWidth() - PAD - CARD_INSET - 22));
            caption.setWidthLimitType(LabelWidget.WidthLimitType.TRIM_TO_WIDTH);
            caption.setColor(NCMScreen.getColor(NCMScreen.ColorType.SECONDARY_TEXT));''')
        # The settings declaration stays raw so saved IDs, values and comparisons
        # retain their exact previous representation.
        if path.name not in {'HudSettingsModel.java','NCMPlayerConfig.java','MusicPlatform.java',
                             'NCMTheme.java','FullscreenLyricStyle.java','ThemeColorSource.java','FoliaBackgroundOptions.java','UiFontLibrary.java'}:
            protected=[]
            if path.name in {'LyricStyleQuickPanel.java','DownloadManagerOverlay.java','FontPickerOverlay.java'}:
                protected=[m.span() for m in re.finditer(r'static final String\[\]\s+\w+\s*=\s*\{[^;]+\};',text)]
            if path.name in {'DownloadManagerOverlay.java','FontPickerOverlay.java'}:
                # UI text arrays are translated on read, including after reopening.
                protected += [m.span() for m in re.finditer(r'String\[\]\s+(?:labels|captions)\s*=\s*\{[^;]+\};',text)]
            text=literals(text,keys,protected)
        if path.name=='GuiHudEditorPro.java':
            text=text.replace(UI+'.tr("设置页主题").equals(entry.getLabel())','"设置页主题".equals(entry.getLabel())')
        if path.name=='RoomVoice.java':
            # Device catalogs may be cached before a language change. Keep the
            # default device's model label raw, like all OS-provided names.
            text=text.replace('new DeviceChoice("",'+UI+'.tr("系统默认"))','new DeviceChoice("","系统默认")')
        destination=out/rel;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(text,encoding='utf-8')
        relative=destination.relative_to(root).as_posix()
        prior=next((record for record in report if record['output']==relative),None)
        if prior is not None:
            prior['before_language_sha256']=original_hash
            prior['adapted_sha256']=hashlib.sha256(destination.read_bytes()).hexdigest()
            prior['language_adapter']=True
        else:
            report.append({'source':path.relative_to(root).as_posix(),'output':relative,
                           'adapter':'language','original_sha256':original_hash,
                           'adapted_sha256':hashlib.sha256(destination.read_bytes()).hexdigest()})


if __name__=='__main__':
    raise SystemExit('Called by prepare_jvm_sources.py only; no runtime translation service.')
