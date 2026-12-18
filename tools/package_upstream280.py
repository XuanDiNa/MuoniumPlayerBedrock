"""Package the 2.8 port with frozen native hosts and complete direct upgrades."""
from pathlib import Path
import argparse,hashlib,io,json,subprocess,tempfile,zipfile,xml.etree.ElementTree as ET
from package_upstream273 import read_archive,check_manifest,archive,PREFIX
from package_upstream275 import protect as protect_original
from package_upgrade_bundle import create as create_update
from verify_public_assets import inspect
from workspace_package_identity import audit_workspace_archive
from prepare_upstream280 import DEV,DEV_PIN,DEV_VERSION,NEW,PIN,VERSION

ROOT=Path(__file__).resolve().parents[1]
TASKS=['upstream280Test','upstream280HotfixTest','upstream280CandidateTest','upstream280HostTest','upstream275Test','upstream275DecoderTest','upstream275HostTest',
       'trackMenuRenderTest','languageTest','languageRenderTest','stageRenderTest','uiUpdatePolicyTest',
       'progressiveRegressionTest','youtubeStreamingTest','sourceDiagnosticsTest','playbackRecoveryTest',
       'roomVoiceTest','roomProxyUiTest','cinematicHostTest','cinematicMotionTest','nativeD3D12RenderTest']
DEV_EXTRA_TASKS=['upstream261RenderTest']

def sha(data):return hashlib.sha256(data).hexdigest().upper()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()

def protect(baseline,evidence):
    # An independently maintained companion was replaced while this task was
    # running. Preserve the original receipt and attribute that exact change;
    # it is never bundled or used to relax any game/native admission guard.
    changes=[]
    receipt=evidence/'external-installation-changes.json'
    if receipt.exists():changes=json.loads(receipt.read_text())
    filtered=dict(baseline,installed=dict(baseline['installed']))
    for change in changes:
        assert change['group']=='installed' and change['path'].endswith('mods\\Lamium\\Lamium.dll')
        assert filtered['installed'][change['path']]==change['before']
        assert sha(Path(change['path']).read_bytes()).lower()==change['current']
        del filtered['installed'][change['path']]
    protect_original(filtered)
    return [dict(file=Path(c['path']).name,before=c['before'],current=c['current'],
                 modifiedByThisTask=False,bundled=False) for c in changes]

def verification(evidence,dev):
    version, upstream_version, pin = (DEV_VERSION,'2.8.0-dev',DEV_PIN) if dev else (VERSION,'2.8.0-beta',PIN)
    base=json.loads((evidence/'baseline.json').read_text());external=protect(base,evidence)
    jar=ROOT/'jvm/build/libs/MuoniumBedrockHost.jar';after=max(base['startedUnix'],jar.stat().st_mtime)
    tests={};skipped=[]
    for task in TASKS+(DEV_EXTRA_TASKS if dev else []):
        suites=[]
        for path in (ROOT/'jvm/build/test-results'/task).glob('TEST-*.xml'):
            assert path.stat().st_mtime>=after,(task,'test predates current player')
            suite=ET.parse(path).getroot();row={k:int(suite.get(k,'0')) for k in ['tests','failures','errors','skipped']}
            assert row['failures']==row['errors']==0,(task,path.name)
            suites.append(row)
            skipped.extend(dict(task=task,test=c.get('name')) for c in suite.findall('testcase') if c.find('skipped') is not None)
        assert suites,(task,'no tests');tests[task]={k:sum(s[k] for s in suites) for k in suites[0]}
    allowed={('upstream275DecoderTest','httpsRejectsUntrustedCertificateAndAcceptsExplicitCa()'),
             ('upstream275DecoderTest','httpsHlsPropagatesCaAndHeadersToNestedPlaylistAesKeyAndSegments()')}
    assert {(x['task'],x['test']) for x in skipped}<=allowed,skipped
    report_path=ROOT/'jvm/build/generated'/('platform280dev' if dev else 'platform280')/'adaptation-report.json'
    report=json.loads(report_path.read_text(encoding='utf-8'))
    assert report['commit']==pin and not report['conflicted']
    vendor=DEV if dev else NEW
    manifest=json.loads((vendor/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    assert manifest['commit']==pin
    for row in manifest['files']:assert sha((vendor/row['path']).read_bytes()).lower()==row['sha256'],row['path']
    data=jar.read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        for name in ['core/ncm/music/OnlineAudio','core/ncm/music/PlaybackControls','core/settings/MediaStorage',
                     'core/screens/ncm/AccountManagerOverlay','core/screens/hudstudio/StudioLayoutHistory']:
            assert 'com/muoniumplayer/'+name+'.class' in z.namelist(),name
        for name in ['ClassicNavigateBar','ClassicControlsBar','ClassicHomePanel']:
            assert not any(n.endswith('/'+name+'.class') for n in z.namelist()),name
        assert version.encode() in z.read('com/muoniumplayer/MuoniumPlayerClient.class')
        assert all(int.from_bytes(z.read(n)[6:8],'big')==65 for n in z.namelist() if n.endswith('.class'))
    deferred=['New Lamium camera compatibility','Full-frame GPU readback performance']
    if dev:deferred.extend(['Native world depth for diagnostic rays','Multi-speaker placement and calibration UI'])
    hotfixes=['YouTube liked-playlist browse ID and URL normalization',
              'Atomic Qishui process start and ownership across lifecycle and installer',
              'Background Qishui recommendation readiness wait']
    if dev:hotfixes.extend(['Progressive playback supplies its complete cache file to the stem separator at the correct timeline rate',
                            'Portable six-stem allocation admits normal songs under the Bedrock host heap limit',
                            'Portable stem separation continues on the next playing track without requiring prefetch',
                            'Stem lookahead can use ordinary next-track audio with Smart Mix disabled',
                            'Portable dynamic presets and orbit speed survive manual track changes during stem separation',
                            'Scene acoustics can draw sampled reflection, return and opening paths in the Bedrock world overlay',
                            'Scene Acoustics has buttons for placing, moving and removing the Bedrock world sound source'])
    proof=dict(version=version,upstreamVersion=upstream_version,upstreamCommit=pin,tests=tests,skippedTests=skipped,
        hostJarSha256=sha(data),nativeHostVersion='0.21.0',nativeDllsRebuilt=False,nativeHooksChanged=False,
        gameExecutablesChanged=False,lamiumModified=False,modMenuModified=False,installedFilesModifiedByTask=False,
        externalCompanionChanges=external,
        manualMinecraftAcceptance='pending',githubPublication=False,classicPlayer='Keep release 0.21.1',
        hotfixes=hotfixes,
        deferred=deferred,
        platformPolicy=['Java 21 portable mapped PCM; no Java 25 FFM',
                        'Bedrock owned GL context and native D3D11/D3D12 composition retained',
                        'New Lamium camera compatibility remains deferred'])
    stem_receipt=evidence/'portable-stem-smoke.json'
    if stem_receipt.exists():
        smoke=json.loads(stem_receipt.read_text(encoding='utf-8'))
        assert smoke['hostJarSha256']==proof['hostJarSha256'],'Stem smoke used a different host JAR'
        proof['portableStemSmoke']=smoke['results']
    return base,proof

def source_tree(base,proof,dev,notes_path):
    files=read_archive(base)
    folders=['vendor/MuoniumPlayer-2.8.0-beta','jvm/src/upstream280']
    if dev:folders.extend(['vendor/MuoniumPlayer-2.8.0-dev','jvm/src/upstream280Dev'])
    for folder in folders:
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:files[p.relative_to(ROOT).as_posix()]=p.read_bytes()
    for name in ['jvm/build.gradle','jvm/upstream273-ffmpeg.gradle','tools/prepare_upstream280.py',
                 'tools/acquire_upstream280.py','tools/package_upstream280.py','tools/package_upgrade_bundle.py',
                 'docs/UPSTREAM-280.md',notes_path]:
        files[name]=(ROOT/name).read_bytes()
    profile='upstream280Dev' if dev else 'upstream280'
    files['BUILD-UPSTREAM-280.md']=(f'Build the player with gradle -p jvm -P{profile} --no-daemon installDist.\n'
        f'The native hosts are frozen. See {notes_path}.\n').encode()
    files['README.md']=(ROOT/notes_path).read_bytes()
    files['docs/PLAYER-VERSION.md']=(f"Player {proof['version']}; upstream {proof['upstreamVersion']} ({proof['upstreamCommit']}).\n"
        'Frozen native bridge and Workspace declarations remain paired at 0.21.0.\n').encode()
    files['docs/PUBLIC-VERIFICATION.json']=encoded(proof)
    return files

def upgrade_check(full,update,old_root,evidence,edition,dev):
    current=read_archive(full);delta=read_archive(update);results=[]
    upgrades=[('0.20.3','0.20.3-workspace-github-20261207'),('0.21.0','0.21.0-20261210'),
              ('0.21.1','0.21.1-update-repair-20261215'),('0.22.0-beta1','0.22.0-beta1-20261216')]
    if dev:upgrades.extend([('0.22.0-beta2','0.22.0-beta2-20261216'),('0.22.0-beta3','0.22.0-beta3-20261217'),
                            ('0.22.0-beta5','0.22.0-beta5-20261217'),('0.22.0-beta6','0.22.0-beta6-20261217'),
                            ('0.22.0-beta7','0.22.0-beta7-20261217'),('0.22.0-beta8','0.22.0-beta8-20261218'),
                            ('0.22.0-beta9','0.22.0-beta9-20261218'),('0.22.0-beta10','0.22.0-beta10-20261218')])
    for version,folder in upgrades:
        old=next((old_root/folder).glob('*'+edition+'*-update.zip'));previous=read_archive(old)
        with tempfile.TemporaryDirectory(prefix='MuoniumBetaUpgrade-') as temp:
            root=Path(temp)
            def put(files,skip_old_sources=False):
                for name,data in files.items():
                    if skip_old_sources and name.startswith(PREFIX+'sources/'):continue
                    target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
            put(previous,skip_old_sources=True)
            sentinels={PREFIX+'MuoniumPlayerBedrock.json':b'{"volume":37,"custom":"keep"}',
                PREFIX+'player-state/config/muonium/hud.json':b'{"customHud":true}',
                PREFIX+'player-state/MuoniumPlayer/auth/session.txt':b'owned-fixture-only',
                PREFIX+'player-state/config/muonium/playlists/owned.json':b'{"tracks":[17]}',
                PREFIX+'cache/keep.audio':b'owned-cache',PREFIX+'logs/keep.log':b'owned-log',
                PREFIX+'runtime/bin/java.exe':b'owned-existing-runtime'}
            put(sentinels);put(delta)
            assert all((root/name).read_bytes()==data for name,data in sentinels.items())
            for name,data in current.items():
                if name.startswith(PREFIX) and not name.startswith(PREFIX+('runtime/')) and name!=PREFIX+'PACKAGE-MANIFEST.json':
                    assert (root/name).read_bytes()==data,(edition,version,name)
            old_jars={n for n in previous if n.startswith(PREFIX+'jvm/lib/') and n.endswith('.jar')}
            new_jars={n for n in delta if n.startswith(PREFIX+'jvm/lib/') and n.endswith('.jar')}
            assert old_jars<=new_jars and len(new_jars)==46
            results.append(dict(edition=edition,fromVersion=version,userDataPreserved=True,allProgramFilesPresent=True,
                                javaRuntimePreserved=True,obsoleteJars=0))
    for late in [False,True]:
        with tempfile.TemporaryDirectory(prefix='MuoniumBetaWorkspace-') as temp:
            root=Path(temp)
            for name in ['manifest.json','modmenu.settings.json','modmenu.json']:(root/name).write_bytes(delta[PREFIX+name])
            run=subprocess.run([str(ROOT/'build/windows/x64/release/MenuBEWorkspaceTests.exe'),
                str(ROOT/'build/windows/x64/release/workspace-mods'),str(root),'0',*(['late'] if late else [])],
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
            (evidence/f'workspace-{edition}-{late}.log').write_bytes(run.stdout);assert run.returncode==0
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['vanilla','levilamina','source','evidence','output']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--dev',action='store_true')
    a=p.parse_args();assert not a.output.exists(),'Use a new output directory'
    baseline,proof=verification(a.evidence,a.dev)
    version=proof['version']
    jars={p.name:p.read_bytes() for p in (ROOT/'jvm/build/install/MuoniumBedrockHost/lib').glob('*.jar')}
    assert len(jars)==46 and sha(jars['MuoniumBedrockHost.jar'])==proof['hostJarSha256']
    notes_path='docs/UPSTREAM-280-DEV.md' if a.dev else 'docs/UPSTREAM-280.md'
    notes=(ROOT/notes_path).read_bytes();a.output.mkdir(parents=True)
    records=[]
    def save(name,files,distribution=False):
        path=a.output/name;archive(path,files,distribution)
        counts={'files':0,'archives':0,'notoFonts':0};inspect(name,path.read_bytes(),counts)
        with zipfile.ZipFile(path) as z:audit_workspace_archive(z)
        records.append(dict(name=name,bytes=path.stat().st_size,sha256=sha(path.read_bytes()),audit=counts));print('Verified '+name,flush=True)
        return path
    source=save('MuoniumPlayerBedrock-'+version+'-source.zip',source_tree(a.source,proof,a.dev,notes_path))
    proof['sourceArchiveSha256']=sha(source.read_bytes());proof['editions']={};proof['upgradeChecks']=[]
    for edition,old in [('vanilla',a.vanilla),('levilamina',a.levilamina)]:
        files=read_archive(old);check_manifest(files)
        package=json.loads(files[PREFIX+'PACKAGE-MANIFEST.json']);assert package['nativeHostVersion']=='0.21.0'
        assert package['edition']==edition
        old_jars={Path(n).name:data for n,data in files.items() if n.startswith(PREFIX+'jvm/lib/') and n.endswith('.jar')}
        assert set(old_jars)==set(jars)
        assert all(old_jars[n]==data for n,data in jars.items() if n!='MuoniumBedrockHost.jar')
        protected={n:data for n,data in files.items() if n.endswith(('.exe','.dll')) or n.startswith(PREFIX+'runtime/')
                   or n in [PREFIX+x for x in ['manifest.json','mod.json','modmenu.json','modmenu.settings.json','interface/modmenu.settings.json']]}
        dll=sha(files[PREFIX+'MuoniumPlayerBedrock.dll']);proof['editions'][edition]=dict(nativeDllSha256=dll,baseline=old.name)
        files[PREFIX+'jvm/lib/MuoniumBedrockHost.jar']=jars['MuoniumBedrockHost.jar']
        for name in ['INSTALL.md','RELEASE-NOTES.md',PREFIX+'README.md',PREFIX+'docs/INSTALL.md',PREFIX+'docs/UPSTREAM-280.md']:files[name]=notes
        files['VERIFICATION.json']=encoded(proof)
        files[PREFIX+'docs/UPSTREAM-280-VERIFICATION.json']=encoded(proof)
        package.update(version=version,upstreamVersion=proof['upstreamVersion'],upstreamCommit=proof['upstreamCommit'],manualGameplay='pending',packageKind='full',
                       sourceCommit=None,sourceDocumentationCommit=None,packagingRevision=1)
        package['files']={n:dict(bytes=len(data),sha256=sha(data)) for n,data in files.items() if n!=PREFIX+'PACKAGE-MANIFEST.json'}
        files[PREFIX+'PACKAGE-MANIFEST.json']=encoded(package)
        assert all(files[n]==data for n,data in protected.items())
        assert not any(n.startswith(('mods/Lamium/','mods/ModMenuBE/')) for n in files)
        versions='mc26.51-26.52-26.60' if edition=='vanilla' else 'mc26.60'
        prefix='MuoniumPlayerBedrock-'+version+'-'+edition+'-'+versions
        full=save(prefix+'-full.zip',files,True);del files
        update=a.output/(prefix+'-update.zip');row=create_update(full,update)
        records.append(dict(name=update.name,**row));print('Verified '+update.name,flush=True)
        proof['upgradeChecks'].extend(upgrade_check(full,update,a.vanilla.parent.parent,a.evidence,edition,a.dev))
    (a.output/'RELEASE-NOTES.md').write_bytes(notes);(a.output/'VERIFICATION.json').write_bytes(encoded(proof))
    (a.output/'SHA256SUMS.txt').write_text(''.join(x['sha256']+'  '+x['name']+'\n' for x in records),encoding='utf-8')
    protect(baseline,a.evidence)
    (a.evidence/'package-final.json').write_bytes(encoded(dict(output=str(a.output),files=records,proof=proof,
        gitPreserved=True,installedFilesUnmodifiedByTask=True,externalChangesRecorded=proof['externalCompanionChanges'])))
    print(json.dumps(dict(version=version,packages=len(records),tests=sum(x['tests'] for x in proof['tests'].values())),indent=2))

if __name__=='__main__':main()
