"""Rebase the audited Bedrock adaptations onto the content-pinned 2.7.3 tree.

The old generator remains the reproducible source of the accepted 2.6.1
adaptations. Overlapping upstream changes require a versioned resolution.
No vendor input is edited by this build step.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from upstream273_host_overlay import apply as host_overlay

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'vendor/MuoniumPlayer-2.5.2'
NEXT=ROOT/'vendor/MuoniumPlayer-2.7.3'
OUT=ROOT/'jvm/build/generated/platform273'
RESOLVED=ROOT/'jvm/src/upstream273/java'
PIN='9dd8b8637f5cb6150de7cd5cb99c76a002ea75e3'


def merge_sources(ours,base,theirs):
    if ours==base: return theirs,0
    if theirs==base or ours==theirs: return ours,0
    with tempfile.TemporaryDirectory(prefix='muonium-rebase-') as folder:
        paths=[]
        for label,text in [('bedrock',ours),('base261',base),('upstream273',theirs)]:
            p=Path(folder)/label;p.write_text(text,encoding='utf-8',newline='\n');paths.append(str(p))
        run=subprocess.run(['git','merge-file','--diff3','-p',*paths],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if run.returncode<0 or run.returncode>127:raise RuntimeError(run.stderr.decode('utf-8','replace'))
        return run.stdout.decode('utf-8'),run.returncode


def digest(data):return hashlib.sha256(data).hexdigest()


def main():
    manifest=json.loads((NEXT/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    assert manifest['commit']==PIN and manifest['version']=='2.7.3'
    for f in manifest['files']:
        assert digest((NEXT/f['path']).read_bytes())==f['sha256'],f['path']
    subprocess.run([sys.executable,str(ROOT/'tools/prepare_jvm_sources.py')],check=True,cwd=ROOT)
    oldout=ROOT/'jvm/build/generated/platform'
    oldreport=json.loads((oldout/'adaptation-report.json').read_text(encoding='utf-8'))
    adapted={Path(f['output']).relative_to(oldout.relative_to(ROOT)).as_posix():f for f in oldreport if f['output'].endswith('.java')}
    for retired in ['com/muoniumplayer/core/screens/GuiFfmpegNotice.java',
                    'com/muoniumplayer/core/screens/ncm/FfmpegNoticeOverlay.java']:
        adapted.pop(retired,None)
    # 2.7 moves the automix implementation into its own package. Apply those
    # verified class moves to the adapter and host sources, never guess symbols.
    oldjava=BASE/'muonium-common/src/main/java';newjava=NEXT/'muonium-common/src/main/java'
    byname={}
    for p in newjava.rglob('*.java'):byname.setdefault(p.name,[]).append(p.relative_to(newjava).as_posix())
    moves={}
    for p in oldjava.rglob('*.java'):
        rel=p.relative_to(oldjava).as_posix()
        candidates=[name for name in byname.get(p.name,[]) if name.startswith('com/muoniumplayer/automix/')]
        if not (newjava/rel).exists() and len(candidates)==1:
            moves[rel]=candidates[0]
    def relocate(text):
        for old,new in moves.items():text=text.replace(old[:-5].replace('/','.'),new[:-5].replace('/','.'))
        package=re.search(r'package\s+([\w.]+)\s*;',text)
        if package:
            imports=[]
            for old,new in moves.items():
                symbol=Path(old).stem;newname=new[:-5].replace('/','.')
                if old.rsplit('/',1)[0].replace('/','.')==package[1] and re.search(r'\b'+re.escape(symbol)+r'\b',text):
                    if not newname.rsplit('.',1)[0]==package[1] and 'import '+newname+';' not in text:
                        imports.append('import '+newname+';')
            text=text[:package.end()]+'\n'+'\n'.join(imports)+text[package.end():]
        return text
    original_rel={moves.get(rel,rel):rel for rel in adapted}
    adapted={moves.get(rel,rel):value for rel,value in adapted.items()}
    inputs={}
    for tree in ['muonium-common','26.3','mpparty-common','mpserver-core']:
        src=NEXT/tree/'src/main/java'
        for file in sorted(src.rglob('*.java')):
            rel=file.relative_to(src).as_posix()
            if tree=='26.3' and any(rel.startswith('com/muoniumplayer/'+prefix) for prefix in [
                'mixin/','compat/mc/','compat/lwjgl2/','party/net/']):continue
            if rel in {'com/muoniumplayer/MuoniumPlayerClient.java','com/muoniumplayer/render/skija/SkijaHost.java',
                       'com/muoniumplayer/render/skija/SkijaTrailRenderer.java','com/muoniumplayer/core/ncm/music/MuoniumVoicechatPlugin.java',
                       'com/muoniumplayer/core/ncm/music/VoicechatBroadcast.java','com/muoniumplayer/core/screens/hud/MuoniumKeysBridge.java',
                       'com/muoniumplayer/party/lan/LanMpPlatform.java','com/muoniumplayer/core/screens/TitleMenuAnnouncementButton.java',
                       'com/muoniumplayer/core/screens/RenderLayerNotice.java','com/muoniumplayer/core/screens/MuoniumConfigNotice.java'}:continue
            if rel in inputs:raise ValueError('Duplicate upstream class '+rel)
            inputs[rel]=file
    # Existing incremental HTTP/YouTube decoding remains available beside the
    # new native whole-file decoder. Retain only absent relocated codec classes.
    for file in (oldjava/'repackage').rglob('*.java'):
        rel=file.relative_to(oldjava).as_posix()
        if rel not in inputs:inputs[rel]=file
    OUT.mkdir(parents=True,exist_ok=True)
    audit=[];conflicted=[];outputs=set()
    for rel in sorted(set(inputs)|set(adapted)):
        target=OUT/rel;target.parent.mkdir(parents=True,exist_ok=True);outputs.add(target.resolve())
        upstream=inputs.get(rel);adapter=adapted.get(rel)
        original=upstream.read_text(encoding='utf-8-sig') if upstream else None
        count=0
        record=dict(output=rel,upstream=upstream.relative_to(ROOT).as_posix() if upstream else None)
        if adapter:
            ours=(oldout/original_rel[rel]).read_text(encoding='utf-8-sig')
            src=ROOT/adapter['source']
            # Host-only sources have no upstream peer and remain owned by Bedrock.
            base=src.read_text(encoding='utf-8-sig') if src.is_file() else None
            if original is not None and base is not None:
                # Literal localization is orthogonal to layout migration. Reapply
                # it after merging so changed widget/layout APIs remain visible.
                normalized=re.sub(r'com\.muoniumplayer\.bedrock\.UiLanguage\.tr\(("(?:\\.|[^"\\])*")\)',r'\1',ours)
                text,count=merge_sources(relocate(normalized),relocate(base),original)
                record.update(base=adapter['source'],baseSha256=digest(base.encode()),bedrockSha256=digest(ours.encode()))
            else:text=relocate(ours)
        else:
            text=original.replace('net.minecraft.client.Minecraft','com.muoniumplayer.bedrock.BedrockClient')
            text=re.sub(r'\bMinecraft\b','BedrockClient',text)
        resolution=RESOLVED/rel
        if resolution.is_file():
            metadata=json.loads(resolution.with_suffix('.rebase.json').read_text(encoding='utf-8'))
            assert metadata['upstreamSha256']==digest((original or '').encode()),rel
            assert metadata['bedrockSha256']==record.get('bedrockSha256'),rel
            text=resolution.read_text(encoding='utf-8');record['resolution']=str(resolution.relative_to(ROOT));count=0
        text=relocate(text)
        text=host_overlay(ROOT,rel,text)
        if count:
            conflicted.append(dict(path=rel,conflicts=count))
        target.write_text(text,encoding='utf-8',newline='\n')
        record.update(conflicts=count,upstreamSha256=digest((original or '').encode()),outputSha256=digest(text.encode()))
        audit.append(record)
    for source in (ROOT/'jvm/src/main/java').rglob('*.java'):
        rel=source.relative_to(ROOT/'jvm/src/main/java')
        if (OUT/rel).resolve() in outputs:continue
        text=relocate(source.read_text(encoding='utf-8-sig'))
        text=host_overlay(ROOT,rel.as_posix(),text)
        target=OUT/rel;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(text,encoding='utf-8',newline='\n');outputs.add(target.resolve())
    for stale in OUT.rglob('*.java'):
        if stale.resolve() not in outputs:stale.unlink()
    (OUT/'adaptation-report.json').write_text(json.dumps(dict(commit=PIN,files=audit,conflicted=conflicted),indent=2)+'\n',encoding='utf-8')
    print(f'2.7.3: {len(audit)} source files; {len(conflicted)} require reviewed resolutions',flush=True)
    if conflicted:
        print(json.dumps(conflicted,indent=2))
        raise SystemExit(2)
    # Reuse the same verified package moves for regression fixtures. Keep the
    # accepted 2.6 test tree intact and compile a separate generated test tree.
    testout=ROOT/'jvm/build/generated/test273'
    testinputs={}
    for folder in [NEXT/'muonium-common/src/test/java',ROOT/'jvm/src/test/java',ROOT/'jvm/src/upstream273/test/java']:
        for source in folder.rglob('*.java'):
            testinputs[source.relative_to(folder).as_posix()]=source
    testoutputs=set()
    for rel,source in testinputs.items():
        target=testout/rel;target.parent.mkdir(parents=True,exist_ok=True)
        text=relocate(source.read_text(encoding='utf-8-sig'))
        # Wildcard imports cannot follow classes into a different package.
        package=re.search(r'package\s+[\w.]+\s*;',text)
        imports=[]
        code=re.sub(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*','',text,flags=re.S)
        for old,new in moves.items():
            symbol=Path(old).stem;qualified=new[:-5].replace('/','.')
            if re.search(r'\b'+re.escape(symbol)+r'\b',code) and 'import '+qualified+';' not in text:
                imports.append('import '+qualified+';')
        if rel.endswith('/PlaybackBeatProfilesTest.java'):
            text=text.replace('file.setLength(FoliaModelManager.Kind.BEAT_THIS.bytes);',
                'var bytesField=FoliaModelManager.Kind.class.getDeclaredField("bytes"); bytesField.setAccessible(true); '
                'file.setLength(bytesField.getLong(FoliaModelManager.Kind.BEAT_THIS));')
        if rel.endswith('/CinematicUiTest.java'):
            # 2.7 groups cinematic settings under Entertainment; locate the
            # real controls rather than requiring the retired category ID.
            text=text.replace('v->v.id.equals("cine")',
                'v->java.util.Arrays.stream(v.groups).flatMap(g->java.util.Arrays.stream(g.entries))'
                '.anyMatch(e->e.getLabel().equals("卡点运镜"))')
        if rel.endswith('/HudIslandStylePresetTest.java'):
            # Bedrock already published SMTC_DELAY/WINDOW at 78/79, before
            # adding capsule width at 80. Keep its existing on-disk IDs.
            text=text.replace('assertEquals(78, slider.ordinal(),','assertEquals(80, slider.ordinal(),')
            text=text.replace('assertEquals(HudSetting.SPIN_BASE_SPEED, HudSetting.values()[slider.ordinal() - 1],',
                              'assertEquals(HudSetting.SMTC_WINDOW, HudSetting.values()[slider.ordinal() - 1],')
        if rel.endswith('/PlayerUiRegressionTest.java'):
            # Upstream click dispatch now hit-tests the actual child bounds,
            # rather than trusting a previous frame's hovering flag.
            text=text.replace('        root.addChild(button);',
                '        shell.setBounds(0,0,200,40);button.setBounds(0,0,30,30);\n        root.addChild(button);')
        if rel.endswith('/HostToolsRenderTest.java'):
            # The explicit settings action now opens the original 2.7 sheet,
            # while registration/discovery still cannot trigger it.
            text=text.replace('if(action==5){assertEquals(1,settings.get());assertNull(client.gui.screen());}',
                'if(action==5){assertEquals(0,settings.get());assertSame(com.muoniumplayer.core.screens.ncm.NCMScreen.getInstance(),client.gui.screen());assertNotNull(com.muoniumplayer.core.screens.ncm.NCMScreen.getInstance().settingsSheet);}')
        if rel.endswith('/PlaybackRetryTest.java'):
            # A failed-track retry starts after the first preparation attempt.
            # 2.7 uses FFmpeg even for local WAV; construct the original deck
            # through that real preparation path, not the retired JSyn shortcut.
            text=text.replace('        original=new AudioPlayer(wav.toFile());', '''        var prepare=Class.forName(CloudMusic.class.getName()+"$PlayThread")
                .getDeclaredMethod("resolvePlayableAudioFile",java.io.File.class,com.muoniumplayer.core.ncm.music.dto.Music.class);
        prepare.setAccessible(true);
        var playable=(java.io.File)prepare.invoke(null,wav.toFile(),song);
        original=new AudioPlayer(playable);''')
            text=text.replace('        assertNotSame(original,CloudMusic.player,', '''        if(CloudMusic.player==original)Thread.getAllStackTraces().forEach((thread,stack)->{
            System.err.println("RETRY_DIAGNOSTIC "+thread.getName()+" "+thread.getState());
            for(var frame:stack)System.err.println("    "+frame);
        });
        assertNotSame(original,CloudMusic.player,''')
        if rel.endswith('/IslandSearchRenderTest.java'):
            text=text.replace('com.muoniumplayer.core.screens.ncm.panels.NavigateBar.class.getDeclaredMethod("railSlotCount",double.class)',
                'Class.forName("com.muoniumplayer.core.screens.ncm.panels.ClassicNavigateBar").getDeclaredMethod("railSlotCount",double.class)')
        if rel.endswith('/QueueScreenRenderTest.java'):
            text=text.replace('var controls=(AbstractWidget<?>)field(screen,"controlsBar");',
                'var controls=(AbstractWidget<?>)field(field(screen,"controlsBar"),"classicDelegate");')
        if rel.endswith('/UiPresentationRenderTest.java'):
            # Upstream moved the track card out of the first settings category.
            # Exercise the real relocated toggle after the independent scroll check.
            text=text.replace('                Object toggle=null;', '''                var model=com.muoniumplayer.core.screens.hud.HudSettingsModel.categories();
                for(int category=0;category<model.length;category++)
                    if(java.util.Arrays.stream(model[category].groups)
                        .flatMap(group->java.util.Arrays.stream(group.entries))
                        .anyMatch(entry->entry.getLabel().equals("歌曲信息栏")))set(screen,"categoryIndex",category);
                for(int i=0;i<30;i++)frame(screen);
                Object toggle=null;''')
        if rel.endswith(('/D3D12DisplayRenderTest.java','/NativeD3D12RenderTest.java')):
            text=re.sub(r'Path\.of\("\.\./\.\./\.\./build/windows/x64/release/([^"/]+)"\)',
                r'Path.of(System.getProperty("muonium.nativeFixtureDirectory"),"\1")',text)
        if rel.endswith('/Stable260RenderTest.java'):
            text=text.replace('Object rail = QueueScreenRenderTest.field(screen, "playlistsPanel");',
                'Object rail = QueueScreenRenderTest.field(screen, "playlistsPanel");\n'
                '            rail = QueueScreenRenderTest.field(rail, "classicDelegate");')
        if rel.endswith('/StreamingTransitionTest.java'):
            marker='        Method m=o.getClass().getDeclaredMethod(name,types);'
            text=text.replace(marker,'''        if(name.equals("armTrack") && types.length==4) {
            var preparationType=Class.forName(o.getClass().getName()+"$ArmPreparation");
            var constructor=preparationType.getDeclaredConstructor();constructor.setAccessible(true);
            Object preparation=constructor.newInstance();set(o,"armPreparation",preparation);set(o,"arming",true);
            var method=o.getClass().getDeclaredMethod(name,preparationType,types[0],types[1],types[2],types[3]);
            method.setAccessible(true);Object result=method.invoke(o,preparation,args[0],args[1],args[2],args[3]);
            Object analysis=get(preparation,"analysis");
            if(analysis instanceof java.util.concurrent.Future<?> pending)pending.get(20,java.util.concurrent.TimeUnit.SECONDS);
            return result;
        }
''' +marker)
        legacy_layout_fixtures={'QueueScreenRenderTest.java','Stable260RenderTest.java',
            'QueueInputRenderTest.java','OverlayCloseRenderTest.java',
            'InstallNoticeLifecycleTest.java','CacheManagerRenderTest.java'}
        if source.name in legacy_layout_fixtures:
            # These retained fixtures inspect the Classic widget tree. The new
            # 2.7 fixture separately exercises both Classic and Muonium Next.
            text=text.replace('class '+source.stem+' {','class '+source.stem+''' {
    @org.junit.jupiter.api.BeforeEach void selectClassicFixtureLayout() {
        com.muoniumplayer.core.screens.ncm.NCMPlayerConfig.setUiStyle(
            com.muoniumplayer.core.screens.ncm.NCMPlayerConfig.UiStyle.CLASSIC);
    }
''',1)
        if package and imports:text=text[:package.end()]+'\n'+'\n'.join(imports)+text[package.end():]
        target.write_text(text,encoding='utf-8',newline='\n');testoutputs.add(target.resolve())
    for stale in testout.rglob('*.java'):
        if stale.resolve() not in testoutputs:stale.unlink()


if __name__=='__main__':main()
