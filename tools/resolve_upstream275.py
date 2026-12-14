"""Reviewed 2.7.5 overlap decisions; inputs are pinned in each resolution."""
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[1]
GENERATED=ROOT/'jvm/build/generated/platform275'
RESOLVED=ROOT/'jvm/src/upstream275/java'
VENDOR=ROOT/'vendor/MuoniumPlayer-2.7.5/muonium-common/src/main/java'


def choose(text, side):
    pattern=r'(?m)^<<<<<<<[^\n]*\n(.*?)^\|\|\|\|\|\|\|[^\n]*\n(.*?)^=======\n(.*?)^>>>>>>>[^\n]*\n'
    text,n=re.subn(pattern,lambda m:m[1 if side=='ours' else 3],text,flags=re.S)
    assert n>0
    return text


def cache():
    text=(VENDOR/'com/muoniumplayer/core/ncm/music/LyricCacheStore.java').read_text(encoding='utf-8')
    text=text.replace('private static final int FORMAT_VERSION = 2;', '''private static final int FORMAT_VERSION = 2;
    // The port retains only a bounded session cache; never write lyrics at a track change.
    private static final java.util.LinkedHashMap<String, String> MEMORY = new java.util.LinkedHashMap<>(32, .75f, true);''')
    start=text.index('        java.nio.file.Path temporary = null;')
    end=text.index('    /** Prevent a late prefetch',start)
    text=text[:start]+'''        JsonObject root = serialize(stableKey, lines);
        root.addProperty("source", source);
        root.addProperty("confidence", confidence.name());
        if (rawJson != null && rawJson.size() > 0 && rawJson.toString().length() <= 256_000)
            root.add("raw", rawJson.deepCopy());
        if (ttlMillis != Long.MAX_VALUE)
            root.addProperty("expires", System.currentTimeMillis() + ttlMillis);
        String value = root.toString();
        if (value.length() > 1_000_000) return;
        synchronized (MEMORY) {
            CachedLyrics previous = loadEntry(stableKey);
            if (previous != null && priority(previous.lines, previous.source, previous.confidence)
                    > priority(lines, source, confidence)) return;
            MEMORY.put(stableKey, value);
            while (MEMORY.size() > 16) MEMORY.remove(MEMORY.keySet().iterator().next());
        }
    }

''' +text[end:]
    start=text.index('        File source = fileFor(stableKey);',text.index('static CachedLyrics loadEntry'))
    end=text.index('            JsonElement parsed',start)
    text=text[:start]+'''        String text;
        synchronized (MEMORY) { text = MEMORY.get(stableKey); }
        if (text == null) return null;
        try {
''' +text[end:]
    start=text.index('    static void invalidate(String stableKey) {')
    end=text.index('\n    // ',start)
    text=text[:start]+'''    static void invalidate(String stableKey) {
        synchronized (MEMORY) { MEMORY.remove(stableKey); }
    }
''' +text[end:]
    text=text.replace('if (fileFor(key).isFile()) return;', 'if (loadEntry(key) != null) return;')
    start=text.index('    private static void prune() {')
    end=text.index('    private static String stringOf',start)
    text=text[:start]+text[end:]
    text=text.replace('歌词时间轴的落盘缓存与播放预取。','歌词时间轴的会话内存缓存与播放预取。')
    return text


def main():
    report=json.loads((GENERATED/'adaptation-report.json').read_text(encoding='utf-8'))
    names={'MuoniumPlayerExtension.java','DownloadCatalog.java','FontManager.java','CloudMusic.java',
           'LyricCacheStore.java','LyricMatchScore.java','LyricMatchText.java','FinishStep.java','AudioPlayer.java'}
    for record in report['files']:
        rel=record['path'];name=Path(rel).name
        if record['kind']!='java' or name not in names: continue
        text=(GENERATED/rel).read_text(encoding='utf-8')
        if name=='LyricCacheStore.java':text=cache()
        elif name=='AudioPlayer.java':
            text=text.replace('boolean isProgressive() { return progressive != null; }',
                              'boolean isProgressive() { return progressive != null || com.muoniumplayer.bedrock.ProgressiveAudio.isProgressive(sourceFile); }')
        elif name in {'MuoniumPlayerExtension.java','DownloadCatalog.java','FontManager.java'}:
            text=choose(text,'ours')
            if name=='FontManager.java':
                text=text.replace('// 完整字体（两份全量苹方）没就位就在后台拉取：进度走灵动岛，装好由渲染线程\n'
                                  '        // 热启用（pollFromRenderThread）。本会话继续用主包里的精简子集，不阻塞启动。',
                                  '// Bundled Noto fallback remains available without a network operation.')
        else:
            text=choose(text,'theirs')
            if name=='CloudMusic.java':
                text=text.replace('if (!isSessionUsable(targetSession)) return false;\n                    preparedPlayer = initializePlayer(selectedFile, song);',
                    'if (!isSessionUsable(targetSession)) { com.muoniumplayer.bedrock.ProgressiveAudio.discard(selectedFile); return false; }\n'
                    '                    preparedPlayer = initializePlayer(selectedFile, song);')
                text=text.replace('            } catch (Throwable e) {\n                com.muoniumplayer.bedrock.ProgressiveAudio.discard(musicFile);',
                                  '            } catch (Throwable e) {\n                com.muoniumplayer.bedrock.ProgressiveAudio.discard(selectedFile);')
            if name=='FinishStep.java':
                text=text.replace('return controller.acousticsEnabled() ? "场景声学" : "保持关闭";',
                                  'return com.muoniumplayer.bedrock.UiLanguage.tr(controller.acousticsEnabled() ? "场景声学" : "保持关闭");')
        assert '<<<<<<<' not in text,rel
        dest=RESOLVED/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(text,encoding='utf-8',newline='\n')
        metadata={k:record[k] for k in ['bedrockSha256','baseSha256','upstreamSha256']}
        dest.with_suffix('.rebase.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
        print('Resolved '+rel)


if __name__=='__main__': main()
