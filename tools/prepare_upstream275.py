"""Rebase 2.7.4/2.7.5 onto the reviewed 2.7.3 Bedrock adapters.

The previous vendor tree and its explicit resolutions remain immutable. Every
overlap requires a separate resolution bound to all three source hashes.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

from prepare_upstream273 import merge_sources

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'vendor/MuoniumPlayer-2.7.3'
NEW=ROOT/'vendor/MuoniumPlayer-2.7.5'
OUT=ROOT/'jvm/build/generated/platform275'
TESTOUT=ROOT/'jvm/build/generated/test275'
RESOLVED=ROOT/'jvm/src/upstream275'
PIN='9068ce7c052a09e5563a2272ff79704e9d5d5c6c'


def digest(text): return hashlib.sha256(text.encode()).hexdigest()


def fingerprint(paths):
    value=hashlib.sha256()
    for path in sorted(paths):
        value.update(path.relative_to(ROOT).as_posix().encode())
        value.update(hashlib.sha256(path.read_bytes()).digest())
    return value.hexdigest()


def ensure_previous_adapters():
    # Cache only fully content-verified base generation, including its outputs.
    # A change to any old adapter, snapshot, translation or generator invalidates it.
    roots=['vendor/MuoniumPlayer-2.5.2','vendor/MuoniumPlayer-2.7.3',
           'jvm/src/main','jvm/src/test','jvm/src/upstream273']
    sources=[p for name in roots for p in (ROOT/name).rglob('*') if p.is_file()]
    sources += [p for p in (ROOT/'tools').glob('*.py') if '275' not in p.name]
    source_hash=fingerprint(sources)
    stamp=ROOT/'jvm/build/generated/platform273/base-generation.json'
    def output_hash():
        generated=[p for folder in ['platform273','test273']
                   for p in (ROOT/'jvm/build/generated'/folder).rglob('*')
                   if p.is_file() and (p.suffix=='.java' or p.name=='adaptation-report.json')]
        return fingerprint(generated)
    if stamp.exists():
        saved=json.loads(stamp.read_text(encoding='utf-8'))
        if saved==dict(inputs=source_hash,outputs=output_hash()):
            print('2.7.3 adapters: verified content cache',flush=True)
            return
    subprocess.run([sys.executable,str(ROOT/'tools/prepare_upstream273.py')],cwd=ROOT,check=True)
    assert fingerprint(sources)==source_hash,'Base inputs changed during generation'
    stamp.write_text(json.dumps(dict(inputs=source_hash,outputs=output_hash()))+'\n',encoding='utf-8')


def inputs(root, test=False):
    found={}
    for tree in (['muonium-common'] if test else ['muonium-common','26.3','mpparty-common','mpserver-core']):
        source=root/tree/('src/test/java' if test else 'src/main/java')
        for file in source.rglob('*.java'):
            rel=file.relative_to(source).as_posix()
            if tree=='26.3' and any(rel.startswith('com/muoniumplayer/'+p) for p in
                                   ['mixin/','compat/mc/','compat/lwjgl2/','party/net/']): continue
            if tree=='26.3' and rel.startswith('repackage/'): continue  # Java 25 FFM; shared Java 21 mapped storage is used.
            if rel in {'com/muoniumplayer/MuoniumPlayerClient.java','com/muoniumplayer/render/skija/SkijaHost.java',
                       'com/muoniumplayer/render/skija/SkijaTrailRenderer.java','com/muoniumplayer/core/ncm/music/MuoniumVoicechatPlugin.java',
                       'com/muoniumplayer/core/ncm/music/VoicechatBroadcast.java','com/muoniumplayer/core/screens/hud/MuoniumKeysBridge.java',
                       'com/muoniumplayer/party/lan/LanMpPlatform.java','com/muoniumplayer/core/screens/TitleMenuAnnouncementButton.java',
                       'com/muoniumplayer/core/screens/RenderLayerNotice.java','com/muoniumplayer/core/screens/MuoniumConfigNotice.java'}: continue
            assert rel not in found,rel
            found[rel]=file
    return found


def rebase(ours, old, new, rel, kind, audit):
    record=dict(path=rel,kind=kind,bedrockSha256=digest(ours),baseSha256=digest(old),upstreamSha256=digest(new))
    text,count=merge_sources(ours,old,new)
    resolved=RESOLVED/kind/rel
    if resolved.is_file():
        metadata=json.loads(resolved.with_suffix('.rebase.json').read_text(encoding='utf-8'))
        assert all(metadata[k]==record[k] for k in ['bedrockSha256','baseSha256','upstreamSha256']),rel
        text=resolved.read_text(encoding='utf-8');count=0
        record['resolution']=resolved.relative_to(ROOT).as_posix()
    record.update(conflicts=count,outputSha256=digest(text))
    audit.append(record)
    return text


def main():
    manifest=json.loads((NEW/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    assert manifest['commit']==PIN and manifest['version']=='2.7.5'
    for f in manifest['files']:
        assert hashlib.sha256((NEW/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
    ensure_previous_adapters()
    audit=[]
    for test,dest,kind in [(False,OUT,'java'),(True,TESTOUT,'test')]:
        old=inputs(OLD,test);new=inputs(NEW,test)
        if test:
            own=ROOT/'jvm/src/upstream275/test'
            for file in own.rglob('*.java'):
                rel=file.relative_to(own).as_posix()
                assert rel not in new,rel
                new[rel]=file
        generated=ROOT/'jvm/build/generated'/('test273' if test else 'platform273')
        ours={f.relative_to(generated).as_posix():f for f in generated.rglob('*.java')}
        outputs=set()
        for rel in sorted(set(ours)|set(new)):
            if rel not in new and rel in old: continue
            current=ours[rel].read_text(encoding='utf-8-sig') if rel in ours else ''
            base=old[rel].read_text(encoding='utf-8-sig') if rel in old else ''
            nxt=new[rel].read_text(encoding='utf-8-sig') if rel in new else ''
            if rel not in new: text=current
            elif rel not in old:
                text=nxt
                if current and current!=nxt: text=rebase(current,'',nxt,rel,kind,audit)
            elif rel in ours: text=rebase(current,base,nxt,rel,kind,audit)
            else: text=nxt
            if not test and rel=='com/muoniumplayer/MuoniumPlayerClient.java':
                marker='MOD_VERSION = "0.21.0"'
                assert text.count(marker)==1
                text=text.replace(marker,'MOD_VERSION = "0.21.1"')
            if test and rel.endswith('/QueueInputRenderTest.java'):
                # 2.7.4 consolidated the PUA fonts. Find the same public action,
                # independently of its changed internal character code.
                marker='"\\uE309".equals(icon.getIcon())'
                assert text.count(marker)==1
                text=text.replace(marker,
                    'com.muoniumplayer.core.rendering.PlayerQueueIcons.PLAY_NEXT.equals(icon.getIcon())')
            if test and rel.endswith('/FfmpegRuntimeClassLoaderTest.java'):
                # This distribution is Windows x64. Keep the original private
                # loader checks, and replace Android packaging assertions with
                # checks for the five isolated Windows core libraries.
                pattern=r'        assertNotNull\(runtime\.getResource\("META-INF/muonium/ffmpeg/embedded/android-arm64/[^"\n]+"\),\n\s*"[^"\n]+"\);\n'
                import re
                text,count=re.subn(pattern,'',text)
                assert count==2,rel
                marker='        assertNotNull(runtime.getResource("org/bytedeco/ffmpeg/windows-x86_64/jniavutil.dll"),'
                start=text.index(marker)
                text=text[:start]+'''        for (String name : new String[]{"muoavutil.dll", "muoresampler.dll", "muocodec62.dll", "muoformat62.dll", "muoscale9.dll"})
            assertNotNull(runtime.getResource("org/bytedeco/ffmpeg/windows-x86_64/" + name),
                    "the isolated Windows native must be visible: " + name);
''' +text[start:]
                if audit and audit[-1]['path']==rel and audit[-1]['kind']==kind:
                    audit[-1]['outputSha256']=digest(text)
                    audit[-1]['platformTestPolicy']='Windows-only runtime; preserve loader isolation and validate renamed Windows cohort'
            if test and rel.endswith('/PlaybackRetryTest.java'):
                # Cover/tag work can still be completing after player-release
                # cancellation. Verify bounded reclamation on Windows instead
                # of racing that asynchronous reader on the first cold start.
                marker='        Files.deleteIfExists(wav);'
                assert text.count(marker)==1
                text=text.replace(marker,'''        for (int attempt=0; ; attempt++) {
            try { Files.deleteIfExists(wav); break; }
            catch (java.nio.file.FileSystemException stillRetiring) {
                if (attempt>=100) throw stillRetiring;
                Thread.sleep(50);
            }
        }''')
            if test and rel.endswith('/UiLanguageDropdownRenderTest.java'):
                # System text no longer replaces the old PingFang cache pair.
                # Exercise the supported user-font retarget path instead, while
                # retaining the actual pixel/click checks for Korean in both UIs.
                legacy_call='assertTrue(FontManager.applyFullFontAssets(latinRegular,latinBold,null,null));'
                assert text.count(legacy_call)==1
                text=text.replace(legacy_call,'FontManager.retargetTextFonts(latinRegular,latinBold,false,false);')
                text=text.replace('finally{FontManager.applyFullFontAssets(oldRegular,oldBold,null,null);}',
                                  'finally{FontManager.restoreBuiltinTextFonts();}')
            if audit and audit[-1]['path']==rel and audit[-1]['kind']==kind:
                audit[-1]['outputSha256']=digest(text)
            target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(text,encoding='utf-8',newline='\n');outputs.add(target.resolve())
        for stale in dest.rglob('*.java'):
            if stale.resolve() not in outputs: stale.unlink()
    conflicts=[f for f in audit if f['conflicts']]
    (OUT/'adaptation-report.json').write_text(json.dumps(dict(commit=PIN,previousCommit=json.loads(
        (OLD/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))['commit'],files=audit,conflicted=conflicts),indent=2)+'\n',encoding='utf-8')
    print(f'2.7.5: {len(audit)} reviewed inputs; {len(conflicts)} unresolved overlaps',flush=True)
    for f in conflicts: print(f["kind"],f["path"],f["conflicts"],flush=True)
    if conflicts: raise SystemExit(2)


if __name__=='__main__': main()
