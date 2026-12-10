"""Verify the source migration boundary before compiling the real JVM adapters."""
from pathlib import Path
import sys
import tempfile
import unittest
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
try:
    from prepare_upstream273 import merge_sources
    from upstream273_host_overlay import apply as host_overlay
except ImportError:
    merge_sources = None


class SourceRebaseTest(unittest.TestCase):
    def test_independent_bedrock_and_upstream_edits_are_both_retained(self):
        self.assertIsNotNone(merge_sources, 'The verified upstream rebase boundary is missing')
        base='class Player {\n int volume=50;\n\n\n\n void render() { javaRender(); }\n}\n'
        bedrock=base.replace('javaRender()', 'bedrockRender()')
        upstream=base.replace('volume=50', 'volume=75')
        result,conflicts=merge_sources(bedrock,base,upstream)
        self.assertEqual(0,conflicts)
        self.assertIn('bedrockRender()',result)
        self.assertIn('volume=75',result)

    def test_overlapping_behavior_changes_require_explicit_resolution(self):
        self.assertIsNotNone(merge_sources, 'The verified upstream rebase boundary is missing')
        base='class Player {\n void decode() { oldDecoder(); }\n}\n'
        result,conflicts=merge_sources(base.replace('oldDecoder()', 'bedrockDecoder()'),base,
                                      base.replace('oldDecoder()', 'newDecoder()'))
        self.assertGreater(conflicts,0)
        self.assertIn('<<<<<<<',result)

    def test_unchanged_adaptation_takes_the_complete_upstream_file(self):
        self.assertIsNotNone(merge_sources, 'The verified upstream rebase boundary is missing')
        base='class Player {}\n'
        update='class Player { void nativeDecode() {} }\n'
        result,conflicts=merge_sources(base,base,update)
        self.assertEqual((update,0),(result,conflicts))

    def test_new_snapshot_retains_approved_fonts_and_their_license_texts(self):
        old=ROOT/'vendor/MuoniumPlayer-2.5.2/muonium-common/src/main/resources'
        new=ROOT/'vendor/MuoniumPlayer-2.7.3/muonium-common/src/main/resources'
        for suffix in ['muonium/fonts/sfregular.otf','muonium/fonts/sfbold.otf',
                       'muonium/fonts/pf_normal.ttf','muonium/fonts/pf_middleblack.ttf',
                       'META-INF/licenses/public-fonts/NotoSans-OFL.txt',
                       'META-INF/licenses/public-fonts/NotoSansCJK-OFL.txt',
                       'META-INF/licenses/public-fonts/provenance.json']:
            self.assertTrue((new/suffix).is_file(),suffix)
            self.assertEqual(hashlib.sha256((old/suffix).read_bytes()).digest(),
                             hashlib.sha256((new/suffix).read_bytes()).digest(),suffix)

    def test_host_announcement_policy_remains_the_owned_disabled_implementation(self):
        suffix='com/muoniumplayer/core/update/AnnouncementChecker.java'
        expected=(ROOT/'jvm/src/main/java'/suffix).read_text(encoding='utf-8')
        self.assertEqual(expected,host_overlay(ROOT,suffix,'unwanted upstream feed'))

    def test_queue_focus_cancellation_is_not_declared_twice(self):
        source='class PlayQueuePanel { public void suspendHostInput() {}\n    private void cancelDrag() {} }'
        result=host_overlay(ROOT,'com/muoniumplayer/core/screens/ncm/panels/PlayQueuePanel.java',source)
        self.assertEqual(1,result.count('void suspendHostInput()'))

    def test_new_settings_translate_choice_presentation_without_changing_selection(self):
        from upstream273_language_overlay import apply
        source='String current = entry.getValueText();\nboolean selected=choice.equals(current);\nSPlayerStyle.text(font(u(14), false), choice, x);'
        result=apply('com/muoniumplayer/core/screens/ncm/SPlayerSettingsSheet.java',source)
        self.assertIn('String current = entry.getValueText();',result)
        self.assertIn('choice.equals(current)',result)
        self.assertIn('UiLanguage.hud(choice)',result)


if __name__=='__main__': unittest.main()
