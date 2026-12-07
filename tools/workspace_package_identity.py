"""Check the Workspace declaration of native components retained in JVM updates.

This is a packaging regression check, not a replacement for ModMenuBE's runtime
module, folder, manifest and API ownership checks. Unknown older binaries are
outside this check's scope. Add a new entry only from a verified native build.
"""
import hashlib
import json

PREFIX = 'mods/MuoniumPlayerBedrock/'
NATIVE_WORKSPACE_VERSIONS = {
    # Accepted vanilla and LeviLamina 0.20.2 binaries, reused in package 0.20.3.
    '9f234df9d3d7a9221104f2e87cf1751c31453b3c664dde79dcf754d9f27f5515': '0.20.2',
    'e851cbb9ce0ca2d0b1ea2ed4cdcf33b9a56eba98d8e266e0e8cfa8a616bd7658': '0.20.2',
}


def check_workspace_identity(manifest, native_version):
    if (manifest.get('name') != 'MuoniumPlayerBedrock'
            or manifest.get('entry') != 'MuoniumPlayerBedrock.dll'
            or manifest.get('version') != native_version):
        raise ValueError(
            'Workspace native/manifest identity mismatch: '
            f"manifest version={manifest.get('version')!r}, "
            f'native declaration={native_version!r}. '
            'A JVM-only package version must not overwrite the native identity.')


def audit_workspace_archive(archive):
    dll = PREFIX + 'MuoniumPlayerBedrock.dll'
    manifest = PREFIX + 'manifest.json'
    if dll not in archive.namelist() or manifest not in archive.namelist():
        return None
    digest = hashlib.sha256(archive.read(dll)).hexdigest()
    version = NATIVE_WORKSPACE_VERSIONS.get(digest)
    if version is not None:
        check_workspace_identity(json.loads(archive.read(manifest)), version)
    return version
