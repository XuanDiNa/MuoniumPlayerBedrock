"""Package only the beat-profile fix over the published 0.20.2 JVM.

No native DLL, installation, account/settings copy, deletion or upload.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
JAR = 'mods/MuoniumPlayerBedrock/jvm/lib/MuoniumBedrockHost.jar'
BASE_SHA = 'ccfcb0d4b4fd77b62982ef19f20075f09e1ead4188b4c7bf1cb84e000bca24af'
PREFIX = 'com/muoniumplayer/core/ncm/music/'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def allowed(name):
    return name in [PREFIX + 'BeatPulseSource.class', PREFIX + 'CineBeatSource.class'] or (
        name.startswith(PREFIX + 'PlaybackBeatProfiles') and name.endswith('.class'))


def results():
    evidence = {}
    for task in ['trackChangeWorkTest', 'playbackRecoveryTest', 'cinematicMotionTest', 'stable260Test']:
        reports = list((ROOT / 'jvm/build/test-results' / task).glob('TEST-*.xml'))
        assert reports, ('Missing test results', task)
        counts = dict(tests=0, failures=0, errors=0, skipped=0)
        for report in reports:
            suite = ET.parse(report).getroot()
            for name in counts:
                counts[name] += int(suite.get(name, 0))
        assert counts['tests'] and not counts['failures'] and not counts['errors'], (task, counts)
        evidence[task] = counts
    return evidence


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    tests = results()
    with zipfile.ZipFile(args.baseline) as archive:
        baseline = archive.read(JAR)
    assert sha(baseline) == BASE_SHA, 'Unexpected published baseline; do not mix releases'
    built = (ROOT / 'jvm/build/libs/MuoniumBedrockHost.jar').read_bytes()
    buffer = io.BytesIO()
    changed = []
    with zipfile.ZipFile(io.BytesIO(baseline)) as old, zipfile.ZipFile(io.BytesIO(built)) as new:
        assert len(new.namelist()) == len(set(new.namelist()))
        replacements = {name for name in new.namelist() if allowed(name)}
        assert {PREFIX + name + '.class' for name in ['BeatPulseSource', 'CineBeatSource', 'PlaybackBeatProfiles']} <= replacements
        with zipfile.ZipFile(buffer, 'w') as output:
            for info in old.infolist():
                before = old.read(info.filename)
                content = new.read(info.filename) if info.filename in replacements else before
                if content != before:
                    changed.append(dict(name=info.filename, before=sha(before), after=sha(content)))
                output.writestr(info, content)
            for name in sorted(replacements - set(old.namelist())):
                content = new.read(name)
                output.writestr(name, content, compress_type=zipfile.ZIP_DEFLATED)
                changed.append(dict(name=name, before=None, after=sha(content)))
    candidate = buffer.getvalue()
    with zipfile.ZipFile(io.BytesIO(baseline)) as old, zipfile.ZipFile(io.BytesIO(candidate)) as new:
        assert new.testzip() is None
        assert not set(old.namelist()) - set(new.namelist())
        actual = {name for name in new.namelist() if name not in old.namelist() or old.read(name) != new.read(name)}
        assert actual == {entry['name'] for entry in changed}
        assert all(allowed(name) for name in actual)
        assert new.read('com/muoniumplayer/bedrock/OverlayDiagnostics.class') == old.read('com/muoniumplayer/bedrock/OverlayDiagnostics.class')
    target = ROOT / 'jvm/build/track-change-candidate/MuoniumBedrockHost.jar'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(candidate)
    args.output.mkdir(parents=True, exist_ok=True)
    guide = '''# MuoniumPlayerBedrock 0.20.3-test1 自動切歌修正候選

適用已安裝 0.20.2 完整包的原版四版本與 LeviLamina 版本。
這是共用 JVM 更新包；原生 DLL、manifest、ModMenuBE 及既有設定沿用原安裝。
完全退出遊戲後，解壓至實例根目錄，替換 mods/MuoniumPlayerBedrock/jvm/lib/MuoniumBedrockHost.jar。
不需要開啟智能混音或預先下載下一首，也不會替你更改這些選項。

修正節拍/運鏡讀取路徑漏查智能混音總開關，避免關閉後仍建額外解碼器做分析。
智能混音開啟時，節拍、BPM 與運鏡共用背景讀取的分析結果，逐幀只取記憶體資料。
單首分析不會因失敗而逐幀重投；換歌/停播會使舊請求失效，臨時解碼器在收尾時釋放。

測試：保持原有設定，正常遊玩並讓原來的音源自動切歌 3 次以上，觀察切歌前後的遊戲掉幀。
再確認一般播放、歌詞、手動上一首/下一首與運鏡節拍正常。
如仍卡頓，保留該輪播放器日誌和卡頓時間，繼續查封面/歌詞等其他切歌成本。

已通過離線回歸；尚未在你的 Minecraft 畫面驗證，不能保證所有切歌掉幀已消失。
未安裝、未發布 GitHub，也未修改任何遊戲映像或原生掛鉤。
回退：退出遊戲後，從原 0.20.2 完整包還原同一 JAR 即可。
'''
    evidence = dict(candidate='0.20.3-test1', baselinePackage=str(args.baseline),
                    baselinePackageSha256=sha(args.baseline.read_bytes()), baselineJarSha256=sha(baseline),
                    compiledJarSha256=sha(built), candidateJarSha256=sha(candidate),
                    candidateJarBytes=len(candidate), changedJarEntries=changed, tests=tests,
                    unrelatedBaselineEntriesPreserved=True, nativeDllIncluded=False, modMenuIncluded=False,
                    userSettingsIncluded=False, installed=False, published=False, gameplayAccepted=False)
    content = {JAR: candidate, 'TESTING.md': guide.encode('utf-8'),
               'VERIFICATION.json': (json.dumps(evidence, indent=2) + '\n').encode('utf-8')}
    package = args.output / 'MuoniumPlayerBedrock-0.20.3-test1-update.zip'
    with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, data in content.items():
            archive.writestr(name, data)
    with zipfile.ZipFile(package) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(content)
        assert archive.read(JAR) == candidate
    (args.output / 'TESTING.md').write_text(guide, encoding='utf-8')
    (args.output / 'VERIFICATION.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    (args.output / 'SHA256SUMS.txt').write_text(sha(package.read_bytes()) + '  ' + package.name + '\n', encoding='utf-8')
    print(json.dumps(dict(package=str(package), bytes=package.stat().st_size,
                          sha256=sha(package.read_bytes()), changedClasses=len(changed), tests=tests), indent=2))


if __name__ == '__main__':
    main()
