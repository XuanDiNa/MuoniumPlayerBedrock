"""Rebase the requested 2.8 beta onto the separately preserved 2.7.5 port.

The 0.21.1 release and all native source are untouched. Removed upstream Classic
widgets stay retired, as explicitly selected by the user for this beta.
"""
from pathlib import Path
from functools import cache
import hashlib,json,re,subprocess,sys

from prepare_upstream273 import merge_sources
from prepare_upstream275 import inputs,fingerprint

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'vendor/MuoniumPlayer-2.7.5'
NEW=ROOT/'vendor/MuoniumPlayer-2.8.0-beta'
OUT=ROOT/'jvm/build/generated/platform280'
TESTOUT=ROOT/'jvm/build/generated/test280'
RESOLVED=ROOT/'jvm/src/upstream280'
PIN='d5779d226dc9dd66c94060c6a2a7f50d3eac4536'
VERSION='0.22.0-beta2'
DEV=ROOT/'vendor/MuoniumPlayer-2.8.0-dev'
DEV_PIN='f3cfb499a68f38fdf27ad7b57e21b7b183fb37a5'
DEV_VERSION='0.22.0-beta10'
DEV_RESOLVED=ROOT/'jvm/src/upstream280Dev'

def digest(text):return hashlib.sha256(text.encode()).hexdigest()


def normalize(text):
    # Literal translations and the platform type rename are orthogonal to the
    # upstream refactor. Merge in one namespace, then translate presentation.
    text=re.sub(r'com\.muoniumplayer\.bedrock\.UiLanguage\.tr\(("(?:\\.|[^"\\])*")\)',r'\1',text)
    text=text.replace('net.minecraft.client.Minecraft','com.muoniumplayer.bedrock.BedrockClient')
    return re.sub(r'\bMinecraft\b','BedrockClient',text)


@cache
def presentation_keys():
    keys=set()
    for name in ['en-US.json','upstream273-en-US.json','upstream280-en-US.json']:
        path=ROOT/'jvm/src/main/resources/muonium/lang'/name
        if path.exists():keys.update(json.loads(path.read_text(encoding='utf-8')))
        path=RESOLVED/'resources/muonium/lang'/name
        if path.exists():keys.update(json.loads(path.read_text(encoding='utf-8')))
    return frozenset(keys)


def presentation(rel,text):
    from language_overlay import literals
    if '/core/screens/' not in '/'+rel or rel.endswith(('/HudSettingsModel.java','/NCMPlayerConfig.java',
            '/NCMTheme.java','/FullscreenLyricStyle.java','/ThemeColorSource.java',
            '/FoliaBackgroundOptions.java','/HudItem.java','/StudioPanel.java','/PlaylistSearchIndex.java')):return text
    return literals(text,presentation_keys())


def ensure_base():
    roots=['vendor/MuoniumPlayer-2.5.2','vendor/MuoniumPlayer-2.7.3','vendor/MuoniumPlayer-2.7.5',
           'jvm/src/main','jvm/src/test','jvm/src/upstream273','jvm/src/upstream275']
    paths=[p for folder in roots for p in (ROOT/folder).rglob('*') if p.is_file()]
    paths += [p for p in (ROOT/'tools').glob('*.py') if '280' not in p.name]
    source_hash=fingerprint(paths)
    stamp=ROOT/'jvm/build/generated/platform275/base-generation.json'
    def output_hash():
        return fingerprint([p for folder in ['platform275','test275'] for p in (ROOT/'jvm/build/generated'/folder).rglob('*')
                            if p.is_file() and (p.suffix=='.java' or p.name=='adaptation-report.json')])
    if stamp.exists() and json.loads(stamp.read_text())==dict(inputs=source_hash,outputs=output_hash()):
        print('2.7.5 port: verified base-generation cache',flush=True);return
    subprocess.run([sys.executable,str(ROOT/'tools/prepare_upstream275.py')],cwd=ROOT,check=True)
    assert fingerprint(paths)==source_hash
    stamp.write_text(json.dumps(dict(inputs=source_hash,outputs=output_hash()))+'\n')


def verify_snapshot(root, pin, version):
    manifest=json.loads((root/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    assert manifest['commit']==pin and manifest['version']==version
    for item in manifest['files']:
        assert hashlib.sha256((root/item['path']).read_bytes()).hexdigest()==item['sha256'],item['path']


def apply_dev(files, before, after, kind):
    decisions=[]
    skip_path=DEV_RESOLVED/'deferred.json'
    deferred=json.loads(skip_path.read_text(encoding='utf-8')) if skip_path.exists() else {}
    def read(path):
        return normalize(path.read_text(encoding='utf-8-sig')) if path else ''
    overrides={path.relative_to(DEV_RESOLVED/kind).as_posix()
               for path in (DEV_RESOLVED/kind).rglob('*.java')}
    for rel in sorted(set(before)|set(after)|overrides):
        base,upstream=read(before.get(rel)),read(after.get(rel))
        if base==upstream and rel not in overrides:continue
        if base==upstream and rel not in files and kind!='test':
            raise ValueError(f'Dev adapter has no Bedrock base: {rel}')
        ours=files.get(rel,'')
        record=dict(path=rel,kind=kind,bedrockSha256=digest(ours),baseSha256=digest(base),upstreamSha256=digest(upstream))
        if rel in deferred:
            record.update(conflicts=0,deferred=deferred[rel])
            decisions.append(record)
            continue
        resolution=DEV_RESOLVED/kind/rel
        if resolution.is_file():
            metadata=json.loads(resolution.with_suffix('.rebase.json').read_text(encoding='utf-8'))
            assert all(metadata[k]==record[k] for k in ['bedrockSha256','baseSha256','upstreamSha256']),rel
            text=resolution.read_text(encoding='utf-8')
            conflicts=0
            record['resolution']=resolution.relative_to(ROOT).as_posix()
        else:
            text,conflicts=merge_sources(ours,base,upstream)
        if text:files[rel]=text
        else:files.pop(rel,None)
        record.update(conflicts=conflicts,outputSha256=digest(text))
        decisions.append(record)
    return decisions


def main(dev=False):
    verify_snapshot(NEW,PIN,'2.8.0-beta')
    if dev:verify_snapshot(DEV,DEV_PIN,'2.8.0-dev')
    ensure_base();audit=[];conflicts=[];retired=[]
    changes=[]
    for test,dest,kind in [(False,OUT,'java'),(True,TESTOUT,'test')]:
        if dev:dest=dest.with_name(dest.name+'dev')
        before=inputs(OLD,test);after=inputs(NEW,test)
        previous=ROOT/'jvm/build/generated'/('test275' if test else 'platform275')
        ours={p.relative_to(previous).as_posix():p for p in previous.rglob('*.java')}
        if test:
            for p in (RESOLVED/'test').rglob('*.java'):
                rel=p.relative_to(RESOLVED/'test').as_posix()
                if rel not in after and not p.with_suffix('.rebase.json').exists():after[rel]=p
        files={}
        for rel in sorted(set(ours)|set(after)):
            if rel not in after and rel in before:
                retired.append(dict(kind=kind,path=rel));continue
            current=ours[rel].read_text(encoding='utf-8-sig') if rel in ours else ''
            base=before[rel].read_text(encoding='utf-8-sig') if rel in before else ''
            upstream=after[rel].read_text(encoding='utf-8-sig') if rel in after else ''
            count=0
            if rel not in after:text=current
            elif current:text,count=merge_sources(normalize(current),normalize(base),normalize(upstream))
            else:text=normalize(upstream)
            record=dict(path=rel,kind=kind,bedrockSha256=digest(current),baseSha256=digest(base),
                        upstreamSha256=digest(upstream))
            resolution=RESOLVED/kind/rel
            if resolution.is_file() and resolution.with_suffix('.rebase.json').is_file():
                metadata=json.loads(resolution.with_suffix('.rebase.json').read_text())
                assert all(metadata[k]==record[k] for k in ['bedrockSha256','baseSha256','upstreamSha256']),rel
                text=resolution.read_text(encoding='utf-8');count=0
                record['resolution']=resolution.relative_to(ROOT).as_posix()
            files[rel]=text
            if count:conflicts.append(dict(path=rel,kind=kind,conflicts=count))
            record.update(conflicts=count,outputSha256=digest(text));audit.append(record)
        if dev:
            delta=apply_dev(files,inputs(NEW,test),inputs(DEV,test),kind)
            changes.extend(delta)
            conflicts.extend(x for x in delta if x['conflicts'])
        outputs=set()
        current_audit=delta if dev else audit
        audit_by_path={item['path']:item for item in current_audit if item['kind']==kind}
        for rel,text in files.items():
            if not test:text=presentation(rel,text)
            if not test and rel=='com/muoniumplayer/MuoniumPlayerClient.java':
                marker='MOD_VERSION = "0.21.0"';assert text.count(marker)==1
                text=text.replace(marker,'MOD_VERSION = "'+(DEV_VERSION if dev else VERSION)+'"')
            if rel in audit_by_path and 'outputSha256' in audit_by_path[rel]:
                audit_by_path[rel]['outputSha256']=digest(text)
            path=dest/rel;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(text,encoding='utf-8',newline='\n');outputs.add(path.resolve())
        for stale in dest.rglob('*.java'):
            if stale.resolve() not in outputs:stale.unlink()
    report=dict(commit=DEV_PIN if dev else PIN,version='2.8.0-dev' if dev else '2.8.0-beta',
                portVersion=DEV_VERSION if dev else VERSION,files=audit,conflicted=conflicts,retired=retired,devChanges=changes)
    report_path=OUT.with_name(OUT.name+'dev') if dev else OUT
    (report_path/'adaptation-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f"{report['version']}: {len(audit)} files; {len(conflicts)} unresolved overlaps; {len(retired)} retired upstream files",flush=True)
    for item in conflicts:print(item['kind'],item['path'],item['conflicts'],flush=True)
    if conflicts:raise SystemExit(2)


if __name__=='__main__':main('--dev' in sys.argv[1:])
