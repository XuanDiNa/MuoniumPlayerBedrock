"""Acquire the 2.7.5 source snapshot without changing an accepted input tree."""
from pathlib import Path
import hashlib
import json
import subprocess
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PIN = '9068ce7c052a09e5563a2272ff79704e9d5d5c6c'
BASE_PIN = '9dd8b8637f5cb6150de7cd5cb99c76a002ea75e3'
ART = ROOT / 'artifacts/upstream275-20261215'
TARGET = ROOT / 'vendor/MuoniumPlayer-2.7.5'
BASE = ROOT / 'vendor/MuoniumPlayer-2.7.3'
REPO = 'repos/zihe114514/MuoniumPlayer-multiversion'


def sha(data): return hashlib.sha256(data).hexdigest()


def api(suffix, name):
    data = subprocess.check_output(['gh', 'api', REPO + suffix])
    (ART / name).write_bytes(data)
    return json.loads(data)


def selected(path):
    return path in ('LICENSE', 'NOTICE', 'README.md', 'gradle/ffmpeg-audio.gradle') or any(
        path.startswith(p) for p in ('muonium-common/src/main/', 'muonium-common/src/test/',
        '26.3/src/main/', '26.3/src/test/', 'mpparty-common/src/main/java/',
        'mpserver-core/src/main/java/', 'native/ffmpeg/',
        '1.21.1/src/main/java/com/muoniumplayer/compat/lwjgl2/'))


def main():
    ART.mkdir(parents=True, exist_ok=True)
    tree = api(f'/git/trees/{PIN}?recursive=1', 'tree.json')
    assert tree['sha'] == PIN and not tree.get('truncated')
    comparison = api(f'/compare/{BASE_PIN}...{PIN}', 'compare.json')
    before = json.loads((BASE/'SOURCE-MANIFEST.json').read_text(encoding='utf-8'))
    assert before['commit'] == BASE_PIN
    publications = [dict(item) for item in before['publicationOverrides']]
    substitutions = {item['path']:item['path'] for item in publications}
    # 2.7.4 moved the old proprietary text fonts into test resources. A source
    # distribution must keep those aliases on the approved Noto bytes as well.
    tree_paths={f['path'] for f in tree['tree']}
    for item in before['publicationOverrides']:
        moved=item['path'].replace('/src/main/resources/','/src/test/resources/')
        if moved in tree_paths:
            publications.append(dict(item,path=moved))
            substitutions[moved]=item['path']
    overrides = set(substitutions)
    preserved = overrides | {f['path'] for f in before['files']
                             if '/META-INF/licenses/public-fonts/' in f['path']}
    archive = ART/'upstream.zip'
    if not archive.exists():
        request = urllib.request.Request(
            f'https://codeload.github.com/zihe114514/MuoniumPlayer-multiversion/zip/{PIN}',
            headers={'User-Agent':'MuoniumBedrock-source-sync'})
        with urllib.request.urlopen(request, timeout=90) as response, archive.open('wb') as out:
            while chunk := response.read(1024*1024): out.write(chunk)
    entries = {f['path']:f for f in tree['tree'] if f['type']=='blob' and selected(f['path'])}
    files = []
    with zipfile.ZipFile(archive) as z:
        prefix = z.namelist()[0].split('/')[0]+'/'
        for rel, item in sorted(entries.items()):
            assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
            upstream = z.read(prefix+rel)
            assert hashlib.sha1(b'blob '+str(len(upstream)).encode()+b'\0'+upstream).hexdigest()==item['sha'],rel
            data = (BASE/substitutions[rel]).read_bytes() if rel in overrides else upstream
            dest = TARGET/rel
            if dest.exists():
                previous=dest.read_bytes()
                assert previous==data or rel in overrides and previous==upstream, f'Existing snapshot differs: {rel}'
                if previous!=data:dest.write_bytes(data)
            else:
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            files.append(dict(path=rel,bytes=len(data),sha256=sha(data),upstreamBlob=item['sha']))
    for rel in sorted(preserved-set(entries)):
        data=(BASE/substitutions.get(rel,rel)).read_bytes();dest=TARGET/rel
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        files.append(dict(path=rel,bytes=len(data),sha256=sha(data)))
    manifest=dict(commit=PIN,version='2.7.5',branch='main',files=files,
                  publicationOverrides=publications)
    (TARGET/'SOURCE-MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    summary=dict(commit=PIN,previousCommit=BASE_PIN,files=len(files),bytes=sum(f['bytes'] for f in files),
                 changes=[dict(path=f['filename'],status=f['status']) for f in comparison['files']
                          if selected(f['filename'])],archiveSha256=sha(archive.read_bytes()))
    (ART/'acquisition.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='changes'},indent=2),flush=True)


if __name__=='__main__': main()
