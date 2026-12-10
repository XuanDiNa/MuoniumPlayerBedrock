"""Check the Workspace declaration of native components retained in JVM updates.

This is a packaging regression check, not a replacement for ModMenuBE's runtime
module, folder, manifest and API ownership checks. Unknown older binaries are
outside this check's scope. Add a new entry only from a verified native build.
"""
import hashlib
import json

PREFIX = 'mods/MuoniumPlayerBedrock/'
NATIVE_WORKSPACE_VERSIONS = {
    # Shortcut-only descriptor candidate; offline checks passed, gameplay pending.
    'c974dea7fcd411f71e312b1d11c061a061b9cd709bc022ee41dac66069676e45': '0.21.0-test4',
    'b68e1d735a7b0b5d045b53a4f2e52007a083b7525107892dab0cc7889fe4a86e': '0.21.0-test4',

    # Explicit shortcut settings route; offline tests passed, gameplay pending.
    '6fd2ff41167d16230fd2c89499f80847801c78f6c5b7b1d0ba6050cf298df5e6': '0.21.0-test3',
    '7642f085a65fd4e7b1f1440298bf7b6569f83684327473631261fa8ddf5c3574': '0.21.0-test3',

    # Accepted vanilla and LeviLamina 0.20.2 binaries, reused in package 0.20.3.
    '9f234df9d3d7a9221104f2e87cf1751c31453b3c664dde79dcf754d9f27f5515': '0.20.2',
    'e851cbb9ce0ca2d0b1ea2ed4cdcf33b9a56eba98d8e266e0e8cfa8a616bd7658': '0.20.2',
    # Original-settings Configure candidate; both DLLs passed native API tests
    # and unsupported-host admission checks. Minecraft acceptance is pending.
    'a4517b532274e92b262d2f3c62b4b8659ddeba2aaf9253e1e5a204a8798b1b10': '0.21.0-test2',
    'd15eda02bee904efb711d1d85b857ec70f7b78830eebd790a6951b8181c64722': '0.21.0-test2',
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
