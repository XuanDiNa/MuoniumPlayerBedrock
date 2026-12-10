"""Reviewed one-time resolutions; build consumes the saved sources and hashes."""
from pathlib import Path
import hashlib,json,re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'jvm/build/generated/platform273'
SAVE=ROOT/'jvm/src/upstream273/java'
CONFLICT=re.compile(r'<<<<<<<[^\n]*\n(.*?)\|\|\|\|\|\|\|[^\n]*\n(.*?)=======\n(.*?)>>>>>>>[^\n]*\n',re.S)


def expression(text,marker):
    start=text.index(marker);opening=text.index('(',start)
    tokens=re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[()]')
    depth=0
    for token in tokens.finditer(text,opening):
        if token[0]=='(':depth+=1
        elif token[0]==')':
            depth-=1
            if depth==0:return start,token.end()
    raise ValueError(marker)


def replace_expr(text,marker,replacement):
    a,b=expression(text,marker);return text[:a]+replacement+text[b:]


def choose(text,choices):
    index=0
    def replacement(m):
        nonlocal index
        choice=choices[index];index+=1
        return m[1] if choice=='ours' else m[3] if choice=='theirs' else choice(m[1],m[2],m[3])
    text=CONFLICT.sub(replacement,text)
    assert index==len(choices),(index,len(choices))
    return text


def settings(upstream):
    # Keep the complete new twelve-category model, then append the Bedrock
    # operations and use the existing cache/voice/presentation configuration.
    old=(ROOT/'jvm/build/generated/platform/com/muoniumplayer/core/screens/hud/HudSettingsModel.java').read_text(encoding='utf-8')
    old=re.sub(r'com\.muoniumplayer\.bedrock\.UiLanguage\.tr\(("(?:\\.|[^"\\])*")\)',r'\1',old)
    text=upstream.replace('import com.muoniumplayer.core.ncm.music.VoicechatBroadcast;','')
    # Bedrock has no chat-screen mouse dispatch. Preserve the explicit mini
    # player and capsule width settings, without exposing inert chat controls.
    for marker in ['toggle("可交互展开",','choice("展开方式",',
                   'slider(HudSetting.ISLAND_MINI_CARD_SCALE,',
                   'slider(HudSetting.ISLAND_MUSIC_CAPSULE_MAX_WIDTH,',
                   'slider(HudSetting.DYNAMIC_ISLAND_MAX_WIDTH,',
                   'choice("挂机多久启动",']:
        start,end=expression(old,marker)
        text=replace_expr(text,marker,old[start:end])
    text=text.replace('短歌词按内容自然伸展，长歌词到最大长度后滚动。',
        '短歌词伸展时胶囊跟着变宽，最大长度到这里为止，超出就滚动显示。')
    a,b=expression(text,'new Category("about",')
    text=text[:a]+'''new Category("about", "关于", "版本与下载", 0xFF9AA6B8, HudSettingsIcons.INFO,
                        new Group("版本与下载", HudSettingsIcons.INFO,
                                action("MuoniumPlayerBedrock 0.21.0-test1",
                                        "打开 Bedrock 版本的下载页。", HudSettingsModel::openDownloadPage)))'''+text[b:]
    text=text.replace('String page = UpdateChecker.downloadPage();',
        'String page = "https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases";')
    extras=[]
    for label in ['临时文件','settings-appearance','voice-broadcast','host-tools']:
        a,b=expression(old,'new Category("'+label+'"');extras.append(old[a:b])
    a,b=expression(text,'new Category("presets",')
    # Preserve the new preset category, but remove its duplicate disk-cache
    # controls: the Bedrock cache owns streaming lifetimes and retain choices.
    a1,b1=expression(text,'new Group("音频缓存",')
    text=text[:a1]+text[b1:]
    text=text.replace(',\n                        )','\n                        )')
    marker='        });\n    }\n'
    pos=text.index(marker,text.index('public static List<Category>')) if 'public static List<Category>' in text else text.index(marker,text.index('new Category('))
    text=text[:pos]+',\n'+',\n'.join(extras)+'\n'+text[pos:]
    # Host-only effects have no Bedrock native implementation.
    for label in ['通透模式','陀螺模式','语音广播']:
        if 'new Group("'+label+'",' not in text:continue
        a,b=expression(text,'new Group("'+label+'",')
        # Remove the adjacent comma while keeping the category's parentheses.
        end=b
        while end<len(text) and text[end].isspace():end+=1
        if text[end:end+1]==',':end+=1
        text=text[:a]+text[end:]
    marker='new Group("位置与形态", HudSettingsIcons.MOVE,'
    a,b=expression(old,'choice("3D 字幕帧率",')
    assert marker in text;text=text.replace(marker,marker+'\n'+old[a:b]+',',1)
    # Ordinary actions and SMTC offsets retain their exact host semantics.
    if 'new Group("外部播放器",' in text:
        a,b=expression(old,'new Group("外部播放器",');text=replace_expr(text,'new Group("外部播放器",',old[a:b])
    # The existing Bedrock theme controls remain beside the new player theme.
    a,b=expression(old,'new Group("设置界面",')
    marker='new Category("外观设置",'
    start=text.index(marker);opening=text.index('HudSettingsIcons.PALETTE,',start)+len('HudSettingsIcons.PALETTE,')
    text=text[:opening]+old[a:b]+',\n'+text[opening:]
    text=text.replace('游戏里按 Ctrl+F 直接搜歌，按键可以在键位设置里改。灵动岛关着也能用。',
                      '从工作页打开岛内搜索，或在 ModMenuBE 绑定快捷键。灵动岛关着也能用。')
    text=text.replace('环绕玩家 / 风景 / 移动生物','环绕玩家 / 风景')
    if 'toggle("追踪生物",' in text:
        a,b=expression(text,'toggle("追踪生物",')
        tail=text[b:];chain=re.match(r'\s*\.lockedWhen\(',tail)
        if chain:
            _,end=expression(tail,'.lockedWhen(');b+=end
        if text[b:b+1]==',':b+=1
        text=text[:a]+text[b:]
    text=text.replace('        NONE,','        NONE,\n        SETTINGS_ACCENT,',1)
    text=text.replace('        public Color getColor() {','''        public Color getColor() {
            if(colorTarget==ColorTarget.SETTINGS_ACCENT)
                return new Color(com.muoniumplayer.bedrock.SettingsAppearance.global().accent(),true);''',1)
    text=text.replace('            if (selected == null) return;','''            if (selected == null) return;
            if(colorTarget==ColorTarget.SETTINGS_ACCENT){com.muoniumplayer.bedrock.SettingsAppearance.global().setAccent(selected.getRGB());return;}''',1)
    # The settings theme and voice categories are host-owned and already
    # localized by their explicit adapters.
    from language_overlay import model
    return model(text)


def main():
    report=json.loads((OUT/'adaptation-report.json').read_text(encoding='utf-8'))
    for record in report['files']:
        if not record['conflicts']:continue
        rel=record['output'];name=Path(rel).name
        text=(OUT/rel).read_text(encoding='utf-8');chunks=list(CONFLICT.finditer(text))
        choices=['theirs']*len(chunks)
        if name=='BeatPulseSource.java':choices=['ours','ours']
        elif name=='CineBeatSource.java':choices=['ours']
        elif name in ['BilibiliMusicService.java','NCMScreen.java']:choices=['ours']
        elif name=='CloudMusic.java':
            choices=[lambda a,b,c:a+c.split('\n',1)[1], 'ours',
                     lambda a,b,c:c+'\n'.join(a.splitlines()[1:])+'\n',
                     lambda a,b,c:c+'            File bedrockOwnedToken=null;\n',
                     lambda a,b,c:c.replace('if (','if (!com.muoniumplayer.bedrock.PlaybackFiles.global().prefetchEnabled() || '),
                     lambda a,b,c:c.replace('if (','if (!com.muoniumplayer.bedrock.PlaybackFiles.global().prefetchEnabled() || '),
                     lambda a,b,c:a.replace('!armStillValid(armGeneration,armRevision)','!preparationStillValid(preparation,armGeneration,armRevision)')
                         .replace('!armStillValid(armGeneration, armRevision)','!preparationStillValid(preparation,armGeneration,armRevision)'),
                     'theirs','theirs','theirs',
                     lambda a,b,c:c+'                com.muoniumplayer.bedrock.ProgressiveAudio.discard(bedrockOwnedToken);\n',
                     lambda a,b,c:c.replace('AutomixPlanner.plan','StreamingMixPlanner.plan'),'theirs',lambda a,b,c:a+c]
        elif name=='HudSettingsModel.java':
            text=settings((ROOT/record['upstream']).read_text(encoding='utf-8-sig'));choices=None
        elif name=='SampleLoader.java':choices=[lambda a,b,c:'\n'.join(a.splitlines()[:2])+'\n'+c]
        elif name=='HudSetting.java':choices=[lambda a,b,c:'\n'.join(a.splitlines()[:2])+'\n'+c]
        if choices is not None:text=choose(text,choices)
        # Live radio changed its whole lifecycle. Use its complete bounded
        # native decoder/sink implementation, not a splice of two state machines.
        if name=='LiveStreamPlayer.java':text=(ROOT/record['upstream']).read_text(encoding='utf-8-sig')
        if name in ['KuGouMusicService.java','KuGouMusicApi.java','NavigateBar.java','EffectsWorkbench.java']:
            text=(ROOT/record['upstream']).read_text(encoding='utf-8-sig')
        dest=SAVE/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(text,encoding='utf-8',newline='\n')
        metadata={key:record.get(key) for key in ['upstreamSha256','bedrockSha256','baseSha256']}
        dest.with_suffix('.rebase.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
        print('Resolved',rel)


if __name__=='__main__':main()
