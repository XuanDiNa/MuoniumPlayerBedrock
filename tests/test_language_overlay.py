import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from language_overlay import literals,editor,controls,lyric_options,component_pages


class LanguageOverlayTest(unittest.TestCase):
    def test_only_explicit_ui_literals_are_translated(self):
        source='label("返回"); label(track.title()); // "返回"\nswitch(x){case "返回":break;} input.setText(userText);'
        result=literals(source,{'返回'})
        self.assertIn('label(com.muoniumplayer.bedrock.UiLanguage.tr("返回"))',result)
        self.assertIn('label(track.title())',result)
        self.assertIn('// "返回"',result)
        self.assertIn('case "返回":',result)
        self.assertIn('input.setText(userText)',result)

    def test_nested_setting_access_is_rewritten_once_and_choice_identity_is_raw(self):
        source='draw(row.entry.getLabel()); width(entry.getLabel()); String current=openChoice.getValueText(); fr.trim(choice,w);'
        result=editor(source)
        self.assertNotIn('row.com.',result)
        self.assertIn('hud(row.entry.getLabel())',result)
        self.assertIn('hud(entry.getLabel())',result)
        self.assertIn('current=openChoice.getValueText()',result)
        self.assertIn('fr.trim(com.muoniumplayer.bedrock.UiLanguage.tr(choice),w)',result)
        self.assertIn('hud(HudSettingsModel.formatValue(setting, setting.getValue()))',
                      editor('String value = HudSettingsModel.formatValue(setting, setting.getValue());'))

    def test_external_option_values_translate_at_the_display_boundary(self):
        result=controls('return Quality.displayNameOf(quality); tooltip(CloudMusic.playMode.getDisplayName());')
        self.assertIn('tr(Quality.displayNameOf(quality))',result)
        self.assertIn('tr(CloudMusic.playMode.getDisplayName())',result)
        result=lyric_options('draw(spec.label); render(FoliaBackgroundOptions.readOption(spec)); draw(TILT_COLOR_NAMES[index]); draw(track.getName());')
        self.assertIn('tr(spec.label)',result)
        self.assertIn('tr(FoliaBackgroundOptions.readOption(spec))',result)
        self.assertIn('tr(TILT_COLOR_NAMES[index])',result)
        self.assertIn('draw(track.getName())',result)

    def test_static_choice_tables_can_be_preserved(self):
        source='static final String[] names={"默认"}; draw("默认");'
        end=source.index(';')+1
        result=literals(source,{'默认'},[(0,end)])
        self.assertIn('names={"默认"}',result)
        self.assertIn('draw(com.muoniumplayer.bedrock.UiLanguage.tr("默认"))',result)

    def test_component_pages_keep_actions_and_model_values_raw(self):
        root=Path(__file__).resolve().parents[1]
        base=root/'vendor/MuoniumPlayer-2.5.2/muonium-common/src/main/java/com/muoniumplayer/core/screens/ncm'
        downloads=component_pages((base/'DownloadManagerOverlay.java').read_text(encoding='utf-8'))
        self.assertIn('current.start();',downloads)
        self.assertIn('item.location() == null ? "" : item.location()',downloads)
        self.assertIn('FILTER_LABELS = {"全部", "已安装", "未安装", "任务中"}',downloads)
        self.assertIn('tr(FILTER_LABELS[slot])',downloads)
        fonts=component_pages((base/'FontPickerOverlay.java').read_text(encoding='utf-8'),True)
        self.assertIn('UiFontLibrary.select(font);',fonts)
        self.assertIn('UiFontLibrary::browseForFile, UiFontLibrary::openExternalDir, UiFontLibrary::restoreBuiltin',fonts)
        self.assertIn('font.getDisplayName().toLowerCase(Locale.ROOT).contains(needle)',fonts)
        self.assertIn('fontName(font).toLowerCase(Locale.ROOT).contains(needle)',fonts)
        self.assertIn('SECTIONS = {"全部", "系统字体", "我的文件", "内置"}',fonts)
        self.assertNotIn('SF Pro + 苹方',fonts)


if __name__=='__main__':unittest.main()
