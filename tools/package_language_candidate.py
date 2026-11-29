"""Package only the JVM language candidate over an accepted 0.20.2 installation.

No installation, deletion, upload, native build or user-config copy is performed.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PREFIX='mods/MuoniumPlayerBedrock/'
JAR=PREFIX+'jvm/lib/MuoniumBedrockHost.jar'
PRESERVE='com/muoniumplayer/bedrock/OverlayDiagnostics.class'


def sha(data):return hashlib.sha256(data).hexdigest()


def test_results():
    result={}
    for task in ['languageTest','languageRenderTest','settingsAppearanceTest','languageRegressionTest']:
        files=list((ROOT/'jvm/build/test-results'/task).glob('TEST-*.xml'))
        assert files,('missing test results',task)
        totals=dict(tests=0,failures=0,errors=0,skipped=0)
        for path in files:
            suite=ET.parse(path).getroot()
            for key in totals:totals[key]+=int(suite.attrib.get(key,0))
        assert not totals['failures'] and not totals['errors'],(task,totals)
        result[task]=totals
    return result


def allowed(name):
    return any(name.startswith(prefix) for prefix in [
        'com/muoniumplayer/core/screens/', 'com/muoniumplayer/party/ui/',
        'com/muoniumplayer/core/management/FontManager',
        'com/muoniumplayer/core/management/UiFontLibrary',
        'com/muoniumplayer/core/ncm/music/MusicPlatform',
        'com/muoniumplayer/bedrock/CacheManagerScreen', 'com/muoniumplayer/bedrock/HostToolsScreen',
        'com/muoniumplayer/bedrock/RoomProxyScreen', 'com/muoniumplayer/bedrock/RoomVoice',
        'com/muoniumplayer/bedrock/UiLanguage', 'com/muoniumplayer/bedrock/MusicSourcePreferences',
        'muonium/lang/', 'muonium/fonts/notosanskr_regular.otf', 'muonium/fonts/NOTO-CJK-OFL.txt'])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--javap',default='javap')
    parser.add_argument('--candidate-id',default='language-download-font-local-20261129')
    args=parser.parse_args();results=test_results()
    built=(ROOT/'jvm/build/libs/MuoniumBedrockHost.jar').read_bytes()
    assert built==(ROOT/'jvm/build/install/MuoniumBedrockHost/lib/MuoniumBedrockHost.jar').read_bytes()
    with zipfile.ZipFile(args.baseline) as release:
        baseline=release.read(JAR)
    changed=[];preserved=[];data=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(baseline)) as old,zipfile.ZipFile(io.BytesIO(built)) as new,zipfile.ZipFile(data,'w') as out:
        assert len(new.namelist())==len(set(new.namelist()))
        assert not set(old.namelist())-set(new.namelist()),'Unexpected removed JAR entries'
        for info in new.infolist():
            content=new.read(info.filename)
            different=info.filename not in old.namelist() or old.read(info.filename)!=content
            if different and info.filename==PRESERVE:
                # This checkout already contained an unrelated diagnostic edit.
                # Retain the accepted class, after proving the public ABI agrees.
                signatures=[]
                with tempfile.TemporaryDirectory(prefix='muonium-language-abi-') as temporary:
                    for label,archive in [('accepted',old),('compiled',new)]:
                        path=Path(temporary)/label/info.filename;path.parent.mkdir(parents=True)
                        path.write_bytes(archive.read(info.filename))
                        signatures.append(subprocess.check_output([args.javap,'-public','-s',str(path)]))
                assert signatures[0]==signatures[1],'Diagnostic ABI changed'
                content=old.read(info.filename);preserved.append(info.filename)
            elif different:
                assert allowed(info.filename),('unrelated JAR change',info.filename)
                changed.append(info.filename)
            out.writestr(info,content)
    candidate=data.getvalue()
    with zipfile.ZipFile(io.BytesIO(candidate)) as jar:
        assert jar.testzip() is None
        for tag in ['zh-TW','zh-CN','en-US','ja-JP','ko-KR','de-DE','fr-FR','es-ES','pt-BR','ru-RU','id-ID','vi-VN']:
            assert json.loads(jar.read('muonium/lang/'+tag+'.json'))
        assert sha(jar.read('muonium/fonts/notosanskr_regular.otf'))=='6bcb2a0703aa137e874fc2dffa85f6c21ba9a67fa329e81b8c801663af7e992a'
    runtime=ROOT/'jvm/build/language-candidate/MuoniumBedrockHost.jar';runtime.parent.mkdir(parents=True,exist_ok=True);runtime.write_bytes(candidate)
    args.output.mkdir(parents=True,exist_ok=True)
    guide='''# MuoniumPlayerBedrock language candidate

Local candidate for an existing 0.20.2 installation; not a published release.
Fully exit Minecraft, extract this update into the instance root, and overwrite
only the included JVM JAR. Native DLLs, ModMenuBE and existing settings are kept.
The existing vanilla and LeviLamina loader/version requirements still apply.

Open HUD editor → Interface and themes → Settings interface → UI language.
Reopen already open pages to rebuild their labels; no game restart is needed to
change language and the language setting does not restart music.

Check non-Chinese source ordering (YouTube / Spotify / Apple first), Chinese
service notices, saved source preservation, hover explanations, Esc/Alt-Tab,
cache/voice navigation and uninterrupted music. A fresh non-Chinese profile
defaults to YouTube. Existing profiles keep their previously saved source.

This Asian-language follow-up fills all registered UI keys in Traditional and
Simplified Chinese, Japanese, Korean, Indonesian and Vietnamese. The four new
full packs are offline machine-translation drafts with reviewed controls,
terminology and format arguments; they have not had native-speaker review.
They cover the registered advanced HUD, playback/source, voice, cache, camera,
download and font settings. Other pages with hard-coded, unregistered text may
still show Chinese. New languages such as Thai are outside this candidate.

This revision also fixes a blank Korean name in the UI-language dropdown when
an existing CJK font cache lacks Hangul. Bold text keeps the registered bundled
Korean fallback font instead of an unregistered derived AWT handle. No font
cache or user setting needs to be deleted. The regression fixture checks actual
Skia glyphs, visible dropdown pixels and Korean selection in both editor layouts
with bundled fonts and a simulated non-Hangul CJK cache.

This update includes Download manager and Font picker headings, filters,
buttons, component statuses, summaries, font import/load messages and tooltips.
System font names, imported filenames, component IDs and paths stay unchanged.
The native font file picker title also follows the chosen language. Opening
these pages does not start downloads or select a font. Check both pages, Esc,
and switching Chinese to English after opening them once.

It also includes HUD setting labels, descriptions, choices and
hints, including cinematic shots, 3D lyrics, cache and voice; it also expands
sidebar, queue, quality and lyric appearance text. The five remaining European
language packs use English for missing native entries. Specialized effects/account dialogs and
backend errors may still contain Chinese. See LANGUAGE-PACKS.md for boundaries.

No changes to streaming availability, accounts, native hooks or game binaries.
Offline rendering/tests do not constitute Minecraft gameplay acceptance.
'''
    evidence=dict(candidate=args.candidate_id,baseVersion='0.20.2',
        publicRelease=False,gameplayAccepted=False,baselinePackage=args.baseline.name,
        baselinePackageSha256=sha(args.baseline.read_bytes()),acceptedJarSha256=sha(baseline),
        compiledJarSha256=sha(built),candidateJarSha256=sha(candidate),candidateJarBytes=len(candidate),
        tests=results,fullLegacySuite='interrupted during unrelated YouTube streaming retry fixtures; not counted as passed',
        changedJarEntries=changed,preservedUnrelatedAcceptedClasses=preserved,
        nativeDllIncluded=False,modMenuIncluded=False,userSettingsIncluded=False,
        englishCatalogEntries=len(json.loads((ROOT/'jvm/src/main/resources/muonium/lang/en-US.json').read_text(encoding='utf-8'))),
        localeCatalogEntries={p.stem:len(json.loads(p.read_text(encoding='utf-8'))) for p in (ROOT/'jvm/src/main/resources/muonium/lang').glob('*.json')})
    files={JAR:candidate,'TESTING-LANGUAGES.md':guide.encode(),
        'LANGUAGE-PACKS.md':(ROOT/'docs/LANGUAGE-PACKS.md').read_bytes(),
        PREFIX+'licenses/NOTO-CJK-OFL.txt':(ROOT/'licenses/NOTO-CJK-OFL.txt').read_bytes(),
        'LANGUAGE-VERIFICATION.json':(json.dumps(evidence,indent=2)+'\n').encode()}
    provenance=ROOT/'tools/lang/asian/PROVENANCE.json'
    if provenance.exists():files['TRANSLATION-PROVENANCE.json']=provenance.read_bytes()
    target=args.output/'MuoniumPlayerBedrock-0.20.2-update.zip'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name,content in sorted(files.items()):archive.writestr(name,content)
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist())==set(files)
        assert archive.read(JAR)==candidate
    (args.output/'TESTING-LANGUAGES.md').write_text(guide,encoding='utf-8')
    (args.output/'VERIFICATION.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    (args.output/'SHA256SUMS.txt').write_text(sha(target.read_bytes())+'  '+target.name+'\n',encoding='utf-8')
    print(json.dumps(dict(package=str(target),bytes=target.stat().st_size,sha256=sha(target.read_bytes()),
        candidateJarSha256=sha(candidate),tests=results,preserved=preserved),indent=2))


if __name__=='__main__':main()
