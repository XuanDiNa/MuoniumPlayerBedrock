"""Create an edition-specific upgrade from a verified complete distribution.

The upgrade contains all program files and metadata. Only the bundled Java
runtime is omitted, so installing an intervening mod release is never required.
User settings and session data must be absent from both input and output.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import zipfile

from package_upstream273 import read_archive, check_manifest, archive, PREFIX
from workspace_package_identity import audit_workspace_archive

RUNTIME = PREFIX + 'runtime/'
USER_DIRS = {'player-state', 'logs', 'cache', 'auth', 'config'}


def validate(files):
    check_manifest(files)
    manifest = json.loads(files[PREFIX + 'PACKAGE-MANIFEST.json'])
    assert manifest['edition'] in {'vanilla', 'levilamina'}
    for name in files:
        rel = PurePosixPath(name)
        assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in name and ':' not in name
        if name.startswith(PREFIX):
            tail = name[len(PREFIX):]
            assert tail.split('/')[0] not in USER_DIRS, name
            assert tail != 'MuoniumPlayerBedrock.json', 'Never replace saved player settings'
        else:
            assert '/' not in name, 'Do not include another plugin or root directory'
    assert len([n for n in files if n.startswith(PREFIX+'jvm/lib/') and n.endswith('.jar')]) == 46
    for name in ['MuoniumPlayerBedrock.dll', 'manifest.json', 'mod.json',
                 'modmenu.json', 'modmenu.settings.json', 'interface/modmenu.settings.json',
                 'jvm/lib/MuoniumBedrockHost.jar', 'jvm/voice/MuoniumVoice.dll', 'tunnel/cloudflared.exe']:
        assert PREFIX + name in files, 'Missing complete-upgrade payload: ' + name
    return manifest


def create(full, output):
    files = read_archive(full)
    package = validate(files)
    runtime = {n:b for n,b in files.items() if n.startswith(RUNTIME)}
    assert runtime and RUNTIME+'bin/java.exe' in runtime, 'Expected complete Java runtime in full package'
    payload = {n:b for n,b in files.items() if not n.startswith(RUNTIME)}
    package['packageKind'] = 'update'
    package['upgrade'] = dict(containsCompleteProgram=True,intermediateReleaseRequired=False,
                             bundledJavaRuntime=False,userSettingsIncluded=False,edition=package['edition'])
    package['files'] = {n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest().upper())
                        for n,b in payload.items() if n != PREFIX+'PACKAGE-MANIFEST.json'}
    payload[PREFIX+'PACKAGE-MANIFEST.json'] = (json.dumps(package,ensure_ascii=False,indent=2)+'\n').encode()
    validate(payload)
    # Every executable, dependency, declaration and helper matches the complete
    # distribution. This check cannot silently turn the update into a JAR delta.
    assert set(files)-set(payload) == set(runtime)
    assert all(payload[n] == b for n,b in files.items()
               if n in payload and n != PREFIX+'PACKAGE-MANIFEST.json')
    archive(output,payload,distribution=True)
    with zipfile.ZipFile(output) as z:
        version = audit_workspace_archive(z)
        assert version == package['nativeHostVersion'], 'Unreviewed native/Workspace identity'
    return dict(edition=package['edition'],files=len(payload),jars=46,runtimeFilesOmitted=len(runtime),
                bytes=output.stat().st_size,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                nativeDllSha256=hashlib.sha256(payload[PREFIX+'MuoniumPlayerBedrock.dll']).hexdigest())


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(create(args.full,args.output),indent=2))
