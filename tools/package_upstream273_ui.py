"""Package the tested original-settings/menu candidate without changing an installation."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, json, subprocess, xml.etree.ElementTree as ET
from package_upstream273 import ROOT, PREFIX, PIN, sha, encoded, archive, read_archive, check_manifest

VERSION='0.21.0-test2'
JVM_TASKS=['trackMenuRenderTest','upstream273RenderTest','languageTest','stageRenderTest','uiUpdatePolicyTest']
NATIVE_CHANGES={'src/MenuBEBridge.cpp','include/Player.h','include/DefaultPlayerConfig.h','include/Version.h','include/Local3Descriptions.h'}

def main():
    global VERSION
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version',choices=['0.21.0-test2','0.21.0-test3','0.21.0-test4','0.21.0-test5','0.21.0-test6'],default=VERSION)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--previous',type=Path,required=True)
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();VERSION=a.version;assert not a.output.exists()
    started=json.loads((a.evidence/'start.json').read_text('utf-8'))['startedUnix']
    assert 'BUILD SUCCESSFUL' in (a.evidence/'jvm-final.log').read_text('utf-8-sig')
    native=json.loads((a.evidence/'native/results.json').read_text('utf-8'))
    for mode in ['debug','release']:
        assert native[mode] and all(v['exit']==0 for v in native[mode].values())
    assert native['unsupportedHost']['exit']==native['unsupportedLeviHost']['exit']==0
    assert 'passed' in (a.evidence/'native-default-release.log').read_text('utf-8-sig')
    assert '\nOK\n' in (a.evidence/'source-integration.log').read_text('utf-8-sig')
    before=json.loads((ROOT/'artifacts/upstream273-20261208/native-before-ui.json').read_text('utf-8'))
    changed={n for n,digest in before.items() if sha((ROOT/n).read_bytes()).lower()!=digest}
    expected=NATIVE_CHANGES | ({'include/MenuBEBridge.h'} if VERSION in {'0.21.0-test3','0.21.0-test4','0.21.0-test5','0.21.0-test6'} else set())
    if VERSION in {'0.21.0-test5','0.21.0-test6'}: expected |= {'src/D3D12Bridge.cpp','include/ArkeInterop.h'}
    if VERSION=='0.21.0-test6': expected |= {'src/D3D12Composition.cpp'}
    assert changed==expected,changed
    tasks={}
    # The shortcut-only revision changes descriptor/labels/version, without
    # touching render behavior. Its targeted tasks verify those inputs.
    selected_tasks=[t for t in JVM_TASKS if VERSION!='0.21.0-test4' or t!='stageRenderTest']
    if VERSION=='0.21.0-test5':
        selected_tasks=['logFixTest','progressiveRegressionTest','trackMenuRenderTest','upstream273RenderTest',
                        'uiUpdatePolicyTest','roomProxyUiTest','youtubeStreamingTest']
    if VERSION=='0.21.0-test6':
        selected_tasks=['trackMenuRenderTest','upstream273RenderTest','uiUpdatePolicyTest','nativeD3D12RenderTest']
    for task in selected_tasks:
        suites=[]
        for path in (ROOT/'jvm/build/test-results'/task).glob('TEST-*.xml'):
            assert path.stat().st_mtime>=started,(task,'stale result')
            r=ET.parse(path).getroot();v={n:int(r.get(n,'0')) for n in ['tests','failures','errors','skipped']}
            assert v['failures']==v['errors']==0,(task,path.name)
            suites.append(v)
        assert suites,task
        tasks[task]={n:sum(v[n] for v in suites) for n in ['tests','failures','errors','skipped']}
    report=json.loads((ROOT/'jvm/build/generated/platform273/adaptation-report.json').read_text('utf-8'))
    assert report['commit']==PIN and not report['conflicted']
    source_manifest=json.loads((ROOT/'vendor/MuoniumPlayer-2.7.3/SOURCE-MANIFEST.json').read_text('utf-8'))
    assert source_manifest['commit']==PIN
    for item in source_manifest['files']:
        assert sha((ROOT/'vendor/MuoniumPlayer-2.7.3'/item['path']).read_bytes()).lower()==item['sha256'].lower()
    jars={v.name:v.read_bytes() for v in (ROOT/'jvm/build/install/MuoniumBedrockHost/lib').glob('*.jar')}
    assert len(jars)==46
    assert jars['MuoniumBedrockHost.jar']==(ROOT/'jvm/build/libs/MuoniumBedrockHost.jar').read_bytes()
    previous=json.loads((a.previous/'VERIFICATION.json').read_text('utf-8'))
    verify=dict(version=VERSION,upstreamVersion='2.7.3',upstreamCommit=PIN,
        generatedUtc=datetime.now(timezone.utc).isoformat(),hostJarSha256=sha(jars['MuoniumBedrockHost.jar']),jvmTasks=tasks,
        nativeChecks={mode:{name:v['exit'] for name,v in native[mode].items()} for mode in ['debug','release']},
        nativeSourceChanges=sorted(changed),nativeHooksChanged=VERSION in {'0.21.0-test5','0.21.0-test6'},gameHooksChanged=False,installedGameModified=False,
        manualMinecraftAcceptance='pending',githubPublication=False,
        previousFullCampaign=dict(packageVersion=previous['version'],hostJarSha256=previous['hostJarSha256'],
            jvmTasks=previous['jvmTasks'],scope='Earlier 2.7.3 binary; current binary passed the targeted checks above.'))
    if VERSION in {'0.21.0-test5','0.21.0-test6'}:
        graphics=json.loads((a.evidence/'graphics/results.json').read_text('utf-8'))
        assert all(v['exit']==0 for v in graphics.values()) and len(graphics)==(40 if VERSION=='0.21.0-test6' else 30)
        assert 'recreations=4 forcedGC=true focusPreserved=true' in (a.evidence/'smtc-final.log').read_text('utf-8-sig')
        verify.update(graphicsChecks={k:v['exit'] for k,v in graphics.items()},
                      smtcWindowLifecycle=dict(recreations=4,forcedGC=True,focusPreserved=True,mediaPublication=False),
                      modMenuD3D12Profile=json.loads((a.evidence/'modmenu-profile.json').read_text('utf-8')))
        verify['nativeSourceChanges'].append('include/ModMenuD3D12Interop.h')
        if VERSION=='0.21.0-test6':
            metrics=json.loads((a.evidence/'reuse-metrics.json').read_text('utf-8'))
            assert metrics['sourceFrames']==12 and metrics['presentations']==72
            assert metrics['candidateUploadBytes']==metrics['expectedUploadBytes']<metrics['baselineUploadBytes']
            verify['renderReuseFixture']=metrics
            verify['currentUpdate']=dict(baseVersion='0.21.0-test5',graphicsHookAddressesChanged=False,
                gameHookAddressesChanged=False,rendererResourceReuseChanged=True,audioBehaviorChanged=False)
    notes=(ROOT/'docs'/f'UPDATE-{VERSION}.md').read_bytes()
    a.output.mkdir(parents=True)
    names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
    sources={n:(ROOT/n).read_bytes() for n in names if n and (ROOT/n).is_file() and not n.startswith('docs/superpowers/')}
    source_name=f'MuoniumPlayerBedrock-{VERSION}-source.zip';archive(a.output/source_name,sources)
    for edition,pattern,dll in [('vanilla','*vanilla*full.zip','MuoniumPlayerBedrock.dll'),
                                ('levilamina','*levilamina*full.zip','MuoniumPlayerBedrockLL.dll')]:
        bases=list(a.baseline.glob(pattern));assert len(bases)==1
        base=read_archive(bases[0]);check_manifest(base)
        assert all(base[PREFIX+'jvm/lib/'+n]==v for n,v in jars.items() if n!='MuoniumBedrockHost.jar')
        payload={n:v for n,v in base.items() if (n.startswith(PREFIX) or n=='INSTALL.md')
            and not n.startswith(PREFIX+'jvm/lib/') and not n.startswith(PREFIX+'sources/')
            and n!=PREFIX+'PACKAGE-MANIFEST.json'}
        payload.update({PREFIX+'jvm/lib/'+n:v for n,v in jars.items()})
        payload[PREFIX+'sources/'+source_name]=(a.output/source_name).read_bytes()
        payload[PREFIX+'MuoniumPlayerBedrock.dll']=(ROOT/'build/windows/x64/release'/dll).read_bytes()
        binary=json.loads((a.evidence/'native-binaries.json').read_text('utf-8'))[dll]
        assert sha(payload[PREFIX+'MuoniumPlayerBedrock.dll']).lower()==binary['sha256']
        for name in ['manifest.json','mod.json']:
            value=json.loads(base[PREFIX+name]);value['version']=VERSION;payload[PREFIX+name]=encoded(value)
        payload[PREFIX+'modmenu.settings.json']=(ROOT/'modmenu.settings.json').read_bytes()
        payload[PREFIX+'interface/modmenu.settings.json']=(ROOT/'modmenu.settings.json').read_bytes()
        payload[PREFIX+f'docs/UPDATE-{VERSION}.md']=notes
        payload[PREFIX+'docs/VERIFICATION-UI.json']=encoded(verify)
        payload['VERIFICATION.json']=encoded(verify);payload[f'UPDATE-{VERSION}.md']=notes
        payload['INSTALL.md']=notes;payload[PREFIX+'docs/INSTALL.md']=notes
        payload[PREFIX+'NOTICE']=(ROOT/'NOTICE').read_bytes()
        payload[PREFIX+'docs/DEPENDENCIES.md']=(ROOT/'docs/DEPENDENCIES.md').read_bytes()
        payload[PREFIX+'docs/modmenube-migration.md']=(ROOT/'docs/modmenube-migration.md').read_bytes()
        if VERSION in {'0.21.0-test5','0.21.0-test6'}:
            profile=(ROOT/'docs/D3D12-MODMENUBE-INTEROP.md').read_bytes()
            payload[PREFIX+'docs/D3D12-MODMENUBE-INTEROP.md']=profile
            payload['D3D12-MODMENUBE-INTEROP.md']=profile
        assert PREFIX+'MuoniumPlayerBedrock.json' not in payload,'Do not overwrite user preferences'
        assert all(payload[n]==v for n,v in base.items() if n.endswith('.dll') and n!=PREFIX+'MuoniumPlayerBedrock.dll')
        for full in [True,False]:
            members={n:v for n,v in payload.items() if full or not n.startswith(PREFIX+'runtime/')}
            members[PREFIX+'PACKAGE-MANIFEST.json']=encoded(dict(version=VERSION,nativeHostVersion=VERSION,edition=edition,
                files={n:dict(bytes=len(v),sha256=sha(v)) for n,v in members.items()}))
            versions='mc26.45-26.51-26.52-26.60' if edition=='vanilla' else 'mc26.60'
            archive(a.output/(f'MuoniumPlayerBedrock-{VERSION}-{edition}-{versions}-'+('full.zip' if full else 'update.zip')),members,True)
    (a.output/'VERIFICATION.json').write_bytes(encoded(verify));(a.output/f'UPDATE-{VERSION}.md').write_bytes(notes)
    (a.output/'SHA256.json').write_bytes(encoded({v.name:dict(bytes=v.stat().st_size,sha256=sha(v.read_bytes())) for v in a.output.iterdir() if v.is_file()}))
    print(json.dumps(dict(output=str(a.output),jvmTasks=tasks),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
