"""Package a Java-only update and two full editions with frozen native hosts."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

from package_upstream273 import read_archive, check_manifest, archive, PREFIX
from workspace_package_identity import audit_workspace_archive
from verify_public_assets import inspect
from prepare_upstream275 import PIN

ROOT=Path(__file__).resolve().parents[1]
TASKS=['upstream275Test','upstream275DecoderTest','upstream275HostTest',
       'upstream273RenderTest','trackMenuRenderTest','languageTest','languageRenderTest','stageRenderTest','uiUpdatePolicyTest',
       'progressiveRegressionTest','youtubeStreamingTest','sourceDiagnosticsTest','playbackRecoveryTest',
       'roomVoiceTest','roomProxyUiTest','cinematicHostTest','cinematicMotionTest','nativeD3D12RenderTest']
LABEL='0.21.0-upstream275-test1'


def sha(data):return hashlib.sha256(data).hexdigest().upper()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()


def protect(baseline):
    assert subprocess.check_output(['git','--no-optional-locks','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==baseline['head']
    assert sha(Path(baseline['index']).read_bytes()).lower()==baseline['indexSha256']
    for category in ['protected','installed']:
        for path,digest in baseline[category].items():
            assert sha(Path(path).read_bytes()).lower()==digest,(category,path)


def source_overlay():
    # Supply current host adapters, test sources, resolutions and the complete
    # new snapshot. The retained source archives supply the unchanged old trees
    # and frozen native source. Never include local investigations or installers.
    source={}
    for folder in ['vendor/MuoniumPlayer-2.7.5','jvm/src/main','jvm/src/test','jvm/src/upstream273','jvm/src/upstream275']:
        for file in (ROOT/folder).rglob('*'):
            if file.is_file():source[file.relative_to(ROOT).as_posix()]=file.read_bytes()
    pending=['prepare_upstream275','resolve_upstream275','acquire_upstream275','prepare_upstream273',
             'prepare_jvm_sources','package_upstream275','package_upstream273','verify_public_assets','workspace_package_identity']
    seen=set()
    while pending:
        name=pending.pop()
        if name in seen:continue
        seen.add(name);path=ROOT/'tools'/(name+'.py')
        if not path.is_file():continue
        data=path.read_bytes();source[path.relative_to(ROOT).as_posix()]=data
        for node in ast.walk(ast.parse(data.decode('utf-8-sig'))):
            if isinstance(node,ast.ImportFrom) and node.module:pending.append(node.module)
            if isinstance(node,ast.Import):pending.extend(n.name for n in node.names)
    # Some policy generators are executed by name rather than imported.
    for file in (ROOT/'tools').glob('*overlay.py'):
        source[file.relative_to(ROOT).as_posix()]=file.read_bytes()
    for name in ['jvm/build.gradle','jvm/upstream273-ffmpeg.gradle','jvm/settings.gradle',
                 'tools/upstream25.json','BUILDING.md','NOTICE','docs/DEPENDENCIES.md','docs/UPSTREAM-275.md']:
        source[name]=(ROOT/name).read_bytes()
    source['APPLY-UPSTREAM-275.md']=b'''Apply this overlay after the complete 0.21.0 source and the native fix overlays bundled with your edition.
Build the companion with gradle -p jvm -Pupstream275 --no-daemon installDist.
The native DLLs are frozen; do not rebuild them to install this Java update.
The 2.7.3 and 2.6.1 vendor trees remain the exact source-merge bases.
No Lamium source or binary update is part of this candidate.
'''
    return source


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vanilla',type=Path,required=True)
    parser.add_argument('--levilamina',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists(),'Use a new candidate directory'
    baseline=json.loads((args.evidence/'baseline.json').read_text(encoding='utf-8'))
    protect(baseline)
    # Every campaign must have exercised the current host binary, not merely
    # have run sometime during this session before an audio change.
    tested_after=max(baseline['startedUnix'],(ROOT/'jvm/build/libs/MuoniumBedrockHost.jar').stat().st_mtime)
    tests={};skipped=[]
    for task in TASKS:
        suites=[]
        for file in (ROOT/'jvm/build/test-results'/task).glob('TEST-*.xml'):
            assert file.stat().st_mtime>=tested_after,(task,'result predates the current host JAR')
            suite=ET.parse(file).getroot()
            result={k:int(suite.get(k,'0')) for k in ['tests','failures','errors','skipped']}
            assert not result['failures'] and not result['errors'],(task,file.name)
            suites.append(result)
            for case in suite.findall('testcase'):
                if case.find('skipped') is not None:
                    skipped.append(dict(task=task,className=suite.get('name'),test=case.get('name')))
        assert suites,(task,'no executed suites')
        tests[task]={k:sum(s[k] for s in suites) for k in suites[0]}
    allowed_skips={
        ('upstream275DecoderTest','httpsRejectsUntrustedCertificateAndAcceptsExplicitCa()'),
        ('upstream275DecoderTest','httpsHlsPropagatesCaAndHeadersToNestedPlaylistAesKeyAndSegments()')}
    assert {(s['task'],s['test']) for s in skipped}<=allowed_skips,skipped
    migration=json.loads((ROOT/'jvm/build/generated/platform275/adaptation-report.json').read_text(encoding='utf-8'))
    assert migration['commit']==PIN and not migration['conflicted']
    source_manifest=json.loads((ROOT/'vendor/MuoniumPlayer-2.7.5/SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    assert source_manifest['commit']==PIN
    for item in source_manifest['files']:
        assert sha((ROOT/'vendor/MuoniumPlayer-2.7.5'/item['path']).read_bytes()).lower()==item['sha256']
    jars={p.name:p.read_bytes() for p in (ROOT/'jvm/build/install/MuoniumBedrockHost/lib').glob('*.jar')}
    assert jars['MuoniumBedrockHost.jar']==(ROOT/'jvm/build/libs/MuoniumBedrockHost.jar').read_bytes()
    proof=dict(candidate=LABEL,nativeVersion='0.21.0',upstreamVersion='2.7.5',upstreamCommit=PIN,
               tests=tests,skippedTests=skipped,hostJarSha256=sha(jars['MuoniumBedrockHost.jar']),
               nativeHooksChanged=False,nativeDllsRebuilt=False,gameExecutablesChanged=False,
               lamiumModified=False,modMenuModified=False,installedFilesModified=False,
               manualMinecraftAcceptance='pending',githubPublished=False,
               sourceResolutions=[r['path'] for r in migration['files'] if r.get('resolution')],
               platformExclusions=['Java 25-only FFM storage (portable Java 21 mapped backend used)',
                   'Android packaging and Java edition game hooks'],baselines={})
    proof['skippedReason']='Two OpenSSL ca_file fixtures do not apply to the bundled Windows Schannel backend; Windows trust was not modified.'
    args.output.mkdir(parents=True)
    records=[]
    def save(name,files,distribution=False):
        path=args.output/name;archive(path,files,distribution)
        counters={'files':0,'archives':0,'notoFonts':0}
        inspect(name,path.read_bytes(),counters)
        with zipfile.ZipFile(path) as z:audit_workspace_archive(z)
        row=dict(name=name,bytes=path.stat().st_size,sha256=sha(path.read_bytes()),publicAssetAudit=counters)
        records.append(row);print('Verified '+name,flush=True)
        return path.read_bytes()
    source_name='MuoniumPlayerBedrock-'+LABEL+'-source-overlay.zip'
    source_bytes=save(source_name,source_overlay())
    notes=(ROOT/'docs/UPSTREAM-275.md').read_bytes()
    editions={}
    for edition,path in [('vanilla',args.vanilla),('levilamina',args.levilamina)]:
        base=read_archive(path);check_manifest(base)
        old_jars={Path(n).name:b for n,b in base.items() if n.startswith(PREFIX+'jvm/lib/') and n.endswith('.jar')}
        assert old_jars.keys()==jars.keys()
        assert all(old_jars[n]==data for n,data in jars.items() if n!='MuoniumBedrockHost.jar')
        proof['baselines'][edition]=dict(archive=path.name,archiveSha256=sha(path.read_bytes()),
            dllSha256=sha(base[PREFIX+'MuoniumPlayerBedrock.dll']))
        files=dict(base);files[PREFIX+'jvm/lib/MuoniumBedrockHost.jar']=jars['MuoniumBedrockHost.jar']
        files[PREFIX+'sources/'+source_name]=source_bytes
        for n in ['INSTALL.md','UPDATE-0.21.0.md',PREFIX+'README.md',PREFIX+'docs/INSTALL.md',PREFIX+'docs/UPDATE-0.21.0.md']:
            files[n]=notes
        files[PREFIX+'docs/UPSTREAM-275.md']=notes
        files[PREFIX+'NOTICE']=(ROOT/'NOTICE').read_bytes()
        files[PREFIX+'docs/DEPENDENCIES.md']=(ROOT/'docs/DEPENDENCIES.md').read_bytes()
        protected={n:b for n,b in base.items() if n.endswith(('.dll','.exe')) or n.startswith(PREFIX+'runtime/')
                   or n in [PREFIX+'manifest.json',PREFIX+'modmenu.settings.json',PREFIX+'mod.json',PREFIX+'modmenu.json']
                   or n.startswith(PREFIX+'jvm/lib/') and not n.endswith('/MuoniumBedrockHost.jar')}
        assert all(files[n]==data for n,data in protected.items())
        assert all(n.startswith(PREFIX) or '/' not in n for n in files),'Other plugin payload'
        assert not any(n.startswith(('mods/Lamium/','mods/ModMenuBE/')) for n in files)
        editions[edition]=(files,json.loads(base[PREFIX+'PACKAGE-MANIFEST.json']))
    for edition,(files,package) in editions.items():
        files['VERIFICATION.json']=encoded(proof)
        files[PREFIX+'docs/UPSTREAM-275-VERIFICATION.json']=encoded(proof)
        package.update(candidate=LABEL,upstreamVersion='2.7.5',upstreamCommit=PIN,manualGameplay='pending')
        package['files']={n:dict(bytes=len(data),sha256=sha(data)) for n,data in files.items() if n!=PREFIX+'PACKAGE-MANIFEST.json'}
        files[PREFIX+'PACKAGE-MANIFEST.json']=encoded(package)
        versions='mc26.51-26.52-26.60' if edition=='vanilla' else 'mc26.60-ll26.60.14'
        save('MuoniumPlayerBedrock-'+LABEL+'-'+edition+'-'+versions+'-full.zip',files,True)
    # One common JAR update can serve both current native editions, with no
    # manifest/config changes and no companion-plugin replacements.
    update={PREFIX+'jvm/lib/MuoniumBedrockHost.jar':jars['MuoniumBedrockHost.jar'],
            'INSTALL.md':notes,'VERIFICATION.json':encoded(proof)}
    save('MuoniumPlayerBedrock-'+LABEL+'-update.zip',update)
    (args.output/'INSTALL.md').write_bytes(notes)
    (args.output/'VERIFICATION.json').write_bytes(encoded(proof))
    (args.output/'SHA256SUMS.txt').write_text(''.join(r['sha256']+'  '+r['name']+'\n' for r in records),encoding='utf-8')
    protect(baseline)
    (args.evidence/'package-final.json').write_bytes(encoded(dict(output=str(args.output),files=records,
                protectedInstallations=True,gitPreserved=True,proof=proof)))
    print(json.dumps(dict(output=str(args.output),tests=tests,files=[{k:v for k,v in r.items() if k!='publicAssetAudit'} for r in records]),indent=2))


if __name__=='__main__':main()
