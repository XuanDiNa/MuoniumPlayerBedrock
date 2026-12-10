"""Stage the pinned upstream tree; never overwrite the 2.6.1 adapter base."""
from pathlib import Path
import hashlib
import json
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PIN = '9dd8b8637f5cb6150de7cd5cb99c76a002ea75e3'
ART = ROOT / 'artifacts/upstream273-20261208'
TARGET = ROOT / 'vendor/MuoniumPlayer-2.7.3'
BASE = ROOT / 'vendor/MuoniumPlayer-2.5.2'


def selected(path):
    return path in ('LICENSE', 'NOTICE', 'gradle/ffmpeg-audio.gradle') or any(
        path.startswith(p) for p in ('muonium-common/src/main/', 'muonium-common/src/test/',
        '26.3/src/main/', '26.3/src/test/', 'mpparty-common/src/main/java/',
        'mpserver-core/src/main/java/', 'native/ffmpeg/',
        '1.21.1/src/main/java/com/muoniumplayer/compat/lwjgl2/'))


def main():
    ART.mkdir(parents=True, exist_ok=True)
    tree = json.loads((ROOT/'artifacts/upstream-latest-review-20261208/tree.json').read_text(encoding='utf-8-sig'))
    assert tree['sha'] == PIN and not tree.get('truncated')
    before = json.loads((BASE/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    overrides = {item['path'] for item in before['publicationOverrides']}
    public_fonts=BASE/'muonium-common/src/main/resources/META-INF/licenses/public-fonts'
    preserved = overrides | {p.relative_to(BASE).as_posix() for p in public_fonts.rglob('*') if p.is_file()}
    archive = ART/'upstream.zip'
    if not archive.exists():
        request = urllib.request.Request(f'https://codeload.github.com/zihe114514/MuoniumPlayer-multiversion/zip/{PIN}', headers={'User-Agent':'MuoniumBedrock-source-sync'})
        with urllib.request.urlopen(request, timeout=90) as response, archive.open('wb') as out:
            while chunk := response.read(1024*1024):
                out.write(chunk)
    entries = {f['path']:f for f in tree['tree'] if f['type']=='blob' and selected(f['path'])}
    files=[]
    with zipfile.ZipFile(archive) as z:
        prefix=z.namelist()[0].split('/')[0]+'/'
        for rel,item in sorted(entries.items()):
            assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
            upstream=z.read(prefix+rel)
            assert hashlib.sha1(b'blob '+str(len(upstream)).encode()+b'\0'+upstream).hexdigest()==item['sha'],rel
            data=(BASE/rel).read_bytes() if rel in overrides else upstream
            dest=TARGET/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
            files.append(dict(path=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),upstreamBlob=item['sha']))
    for rel in sorted(preserved-set(entries)):
        data=(BASE/rel).read_bytes();dest=TARGET/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        files.append(dict(path=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    manifest=dict(commit=PIN,version='2.7.3',postTagFixes=True,branch='main',files=files,publicationOverrides=before['publicationOverrides'])
    (TARGET/'SOURCE-MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(commit=PIN,files=len(files),bytes=sum(f['bytes'] for f in files),target=str(TARGET)),indent=2))


if __name__=='__main__': main()
