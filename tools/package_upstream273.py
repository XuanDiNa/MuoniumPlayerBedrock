"""Create uninstalled 2.7.3 JVM candidates with the accepted native hosts intact."""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import argparse
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
VERSION='0.21.0-test1'
NATIVE_VERSION='0.20.2'
PIN='9dd8b8637f5cb6150de7cd5cb99c76a002ea75e3'
PREFIX='mods/MuoniumPlayerBedrock/'
TASKS=['test','acousticsRegressionTest','stageRenderTest','nativeD3D12RenderTest',
       'playbackRecoveryTest','worldSpeakerTest','cinematicHostTest','cinematicMotionTest',
       'roomProxyTest','roomProxyUiTest','roomVoiceTest','voiceBroadcastTest',
       'youtubeStreamingTest','sourceDiagnosticsTest','stable260Test',
       'upstream261RenderTest','languageTest','languageRenderTest','upstream273RenderTest']

def sha(data):return hashlib.sha256(data).hexdigest().upper()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')

def read_archive(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None,path
        names=z.namelist();assert len(names)==len(set(n.casefold() for n in names))
        for n in names:
            p=PurePosixPath(n)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n,n
        return {n:z.read(n) for n in names if not n.endswith('/')}

def check_manifest(files):
    key=PREFIX+'PACKAGE-MANIFEST.json';manifest=json.loads(files[key])['files']
    assert set(manifest)==set(files)-{key}
    for n,item in manifest.items():assert item==dict(bytes=len(files[n]),sha256=sha(files[n])),n

def archive(path,files,distribution=False):
    assert not path.exists(),path
    assert len(files)==len(set(n.casefold() for n in files))
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(files.items()):
            p=PurePosixPath(n);assert not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n,n
            z.writestr(n,data)
    actual=read_archive(path);assert actual==files
    if distribution:check_manifest(actual)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--correction-evidence',type=Path)
    a=parser.parse_args();assert not a.output.exists(),'Use a new candidate directory'
    evidence=a.evidence.resolve()
    report=json.loads((ROOT/'jvm/build/generated/platform273/adaptation-report.json').read_text('utf-8'))
    assert report['commit']==PIN and not report['conflicted']
    upstream=json.loads((ROOT/'vendor/MuoniumPlayer-2.7.3/SOURCE-MANIFEST.json').read_text('utf-8'))
    assert upstream['commit']==PIN
    for item in upstream['files']:
        assert sha((ROOT/'vendor/MuoniumPlayer-2.7.3'/item['path']).read_bytes()).lower()==item['sha256'].lower(),item['path']
    results={}
    started=json.loads((evidence/'verification-start.json').read_text('utf-8'))['startedUnix']
    assert 'BUILD SUCCESSFUL' in (evidence/'regression-final.log').read_text('utf-8-sig')
    for task in TASKS:
        suites=[]
        for path in sorted((ROOT/'jvm/build/test-results'/task).glob('TEST-*.xml')):
            assert path.stat().st_mtime>=started,('Stale result',path)
            suite=ET.parse(path).getroot()
            assert int(suite.get('failures'))==int(suite.get('errors'))==0,path
            suites.append(dict(name=suite.get('name'),tests=int(suite.get('tests')),skipped=int(suite.get('skipped'))))
        assert suites,task
        results[task]=dict(tests=sum(s['tests'] for s in suites),skipped=sum(s['skipped'] for s in suites),suites=suites)
    jars={p.name:p.read_bytes() for p in (ROOT/'jvm/build/install/MuoniumBedrockHost/lib').glob('*.jar')}
    assert jars and jars['MuoniumBedrockHost.jar']==(ROOT/'jvm/build/libs/MuoniumBedrockHost.jar').read_bytes()
    import io
    with zipfile.ZipFile(io.BytesIO(jars['MuoniumBedrockHost.jar'])) as z:
        assert z.testzip() is None
        assert 'META-INF/muonium/ffmpeg/muonium-ffmpeg-audio.jar' in z.namelist()
        assert 'com/muoniumplayer/core/screens/hudstudio/HudStudioScreen.class' in z.namelist()
        assert 'com/muoniumplayer/core/screens/ncm/SPlayerSettingsSheet.class' in z.namelist()
        assert 'com/muoniumplayer/core/ncm/music/AutomixSettings.class' not in z.namelist()
        assert all(int.from_bytes(z.read(n)[6:8],'big')==65 for n in z.namelist() if n.endswith('.class'))
    verification=dict(version=VERSION,upstreamVersion='2.7.3',upstreamCommit=PIN,
        generatedUtc=datetime.now(timezone.utc).isoformat(),jvmTasks=results,
        hostJarSha256=sha(jars['MuoniumBedrockHost.jar']),jars=len(jars),
        baselinePackageVersion='0.20.3',nativeHostVersion=NATIVE_VERSION,nativeHooksChanged=False,installedGameModified=False,
        manualMinecraftAcceptance='pending',githubPublication=False,
        notes=['Owned-window rendering is offline validation, not Minecraft gameplay acceptance',
               'Entity-depth lyric occlusion remains deferred',
               'Source availability still depends on platform accounts, rights and network',
               'Accepted native DLLs, manifests and ModMenuBE descriptor are byte-identical'])
    if a.correction_evidence:
        correction=json.loads(a.correction_evidence.read_text('utf-8'))
        assert correction['hostJarSha256']==verification['hostJarSha256']
        assert correction['failures']==0 and correction['errors']==0
        verification['versionLabelCorrection']=correction
        verification['notes'].append('Full regression ran before the version-label correction; current JAR additionally passed targeted language and actual settings rendering checks. See versionLabelCorrection for exact binary delta and validation scope.')
    notes=(ROOT/'docs/UPDATE-0.21.0-test1.md').read_bytes()
    install=(
        '# 0.21.0-test1 安裝與使用 / Installation\n\n'
        '完全退出 Minecraft 後，將對應 ZIP 解壓到實例根目錄。首次安裝用 full；'
        '已有完整環境用 update。原版四版本使用 vanilla；LeviLamina 26.60.7 使用 levilamina。'
        '保留既有設定、帳號、歌單與快取。套件不包含 ModMenuBE，沿用已適用版本。\n\n'
        'Exit Minecraft, then extract the matching ZIP into the instance root. '
        'Use full for a first installation; update requires an existing complete runtime. '
        'Use vanilla for the four supported game versions, or levilamina for Client 26.60.7. '
        'Keep settings and account data. ModMenuBE is installed separately.\n\n'
        '詳見 / Details: [更新內容與測試步驟](UPDATE-0.21.0-test1.md)。\n\n'
        '原生元件仍是已驗收 0.20.2（沿用 0.20.3 套件），整體候選/JVM 為 0.21.0-test1。'
        'Native component 0.20.2 is retained from package 0.20.3; the candidate/JVM is 0.21.0-test1.\n'
    ).encode('utf-8')
    a.output.mkdir(parents=True,exist_ok=False)
    names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
    # Local workflow plans contain machine-specific paths and are not build
    # inputs. Keep them in the checkout, out of the public source distribution.
    sources={n:(ROOT/n).read_bytes() for n in names if n and (ROOT/n).is_file()
             and not n.startswith('docs/superpowers/')}
    assert not any(PurePosixPath(n).parts[0] in {'.git','build','artifacts','releases'} for n in sources)
    source_name=f'MuoniumPlayerBedrock-{VERSION}-source.zip'
    archive(a.output/source_name,sources)
    source_bytes=(a.output/source_name).read_bytes()
    frozen={}
    for edition,pattern in [('vanilla','*vanilla*full.zip'),('levilamina','*levilamina*full.zip')]:
        candidates=list(a.baseline.glob(pattern));assert len(candidates)==1
        baseline=candidates[0];base=read_archive(baseline);check_manifest(base)
        assert json.loads(base[PREFIX+'manifest.json'])['version']==NATIVE_VERSION
        frozen[edition]=dict(archive=baseline.name,sha256=sha(baseline.read_bytes()))
        payload={n:data for n,data in base.items() if not n.startswith(PREFIX+'jvm/lib/')
                 and not n.startswith(PREFIX+'sources/MuoniumPlayerBedrock-')
                 and n!=PREFIX+'PACKAGE-MANIFEST.json'
                 and (n.startswith(PREFIX) or n=='INSTALL.md')}
        for n,data in jars.items():payload[PREFIX+'jvm/lib/'+n]=data
        payload[PREFIX+'sources/'+source_name]=source_bytes
        payload[PREFIX+'docs/UPDATE-0.21.0-test1.md']=notes
        payload[PREFIX+'docs/INSTALL.md']=install
        payload['INSTALL.md']=install
        payload[PREFIX+'NOTICE']=(ROOT/'NOTICE').read_bytes()
        payload[PREFIX+'docs/DEPENDENCIES.md']=(ROOT/'docs/DEPENDENCIES.md').read_bytes()
        payload[PREFIX+'docs/UPSTREAM-273-VERIFICATION.json']=encoded(verification)
        payload['UPDATE-0.21.0-test1.md']=notes
        payload['VERIFICATION.json']=encoded(verification)
        protected={n:sha(data) for n,data in base.items() if n.endswith(('.dll','/manifest.json','/mod.json','/modmenu.settings.json'))}
        assert protected and all(sha(payload[n])==digest for n,digest in protected.items())
        frozen[edition]['protectedFiles']=protected
        for full in [False,True]:
            members=dict(payload)
            if not full:
                members={n:data for n,data in members.items() if not n.startswith(PREFIX+'runtime/')}
            members[PREFIX+'PACKAGE-MANIFEST.json']=encoded(dict(version=VERSION,nativeHostVersion=NATIVE_VERSION,edition=edition,
                files={n:dict(bytes=len(data),sha256=sha(data)) for n,data in members.items()}))
            label='mc26.45-26.51-26.52-26.60' if edition=='vanilla' else 'mc26.60'
            filename=f'MuoniumPlayerBedrock-{VERSION}-{edition}-{label}-'+('full.zip' if full else 'update.zip')
            archive(a.output/filename,members,True)
    verification['baselines']=frozen
    (a.output/'VERIFICATION.json').write_bytes(encoded(verification))
    (a.output/'UPDATE-0.21.0-test1.md').write_bytes(notes)
    hashes={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in a.output.iterdir() if p.is_file()}
    (a.output/'SHA256.json').write_bytes(encoded(hashes))
    print(json.dumps(dict(output=str(a.output),files=hashes),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
