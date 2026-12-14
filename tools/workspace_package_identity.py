"""Check the Workspace declaration of native components retained in JVM updates.

This is a packaging regression check, not a replacement for ModMenuBE's runtime
module, folder, manifest and API ownership checks. Unknown older binaries are
outside this check's scope. Add a new entry only from a verified native build.
"""
import hashlib
import json

PREFIX = 'mods/MuoniumPlayerBedrock/'


def check_loader_manifest(manifest, edition):
    if edition not in {'vanilla', 'levilamina'}:
        raise ValueError(f'Unknown loader edition: {edition}')
    expected = 'native' if edition == 'levilamina' else 'preload-native'
    if manifest.get('type') != expected:
        raise ValueError(f'{edition} requires manifest type={expected}')
    if edition == 'levilamina':
        optional = manifest.get('optionalDependencies', [])
        if not isinstance(optional, list) or not any(
                isinstance(item, dict) and item.get('name') == 'arke' for item in optional):
            raise ValueError('LeviLamina requires optional arke load-order declaration')


NATIVE_WORKSPACE_VERSIONS = {
    # LL 26.60.14 ModMenu visibility state; original Configure route retained.
    'b3964df4403c2feac066400bb36ae8cb0edb2b151d37263864a2dab46615124a': '0.21.0',
    # LL 26.60.14 Lamium litematic / ModMenuBE review12 compatibility candidate.
    '103bf88fab8f8e54870332fc050558ebdd73005af708ee4b6f20b6e038d1c380': '0.21.0',
    # LL 26.60.14 verified DXGI stolen-instruction padding repair candidate.
    'a4e536e72406a3684f32243567a04594e84cfbcacba11e587defebbf6e820596': '0.21.0',
    # LL 26.60.14 FPSUnlocker shared-composition repair candidate.
    '46c11eeee5ac950ffa7f909de38ad80495f49cbfcbf87e811346ae9a03089e56': '0.21.0',
    # LL 26.60.14 compatibility candidate; native/JVM identity remains 0.21.0.
    'c6e0ba3f31fef5a085829c1fb7a39569e7f0865e136fa5e7446039ae4209bcd2': '0.21.0',
    # Published 0.21.0: version-only promotion of the accepted test6 binaries.
    'e142f5040af1362797c0e8e4bb8cca19ad4b9355fdd1016f05f9d7e7aca49032': '0.21.0',
    '3b900de337f078298ef464cf81afa632b3239f0166d0e1776a1c5b58ecf21467': '0.21.0',
    # LL camera3 local candidate; user accepted its tested cinematic behavior.
    'f7bdd696f0f5067ffaecd0ffed0df8d6725c76dc267967257eb2746f746ef249': '0.21.0',

    # LL D3D12 combined-overlay candidate; native submission observed in LL 26.60.7.
    '569e99a8c27d978d937a59040104ff3f2510f7f0c6e1082b9eb03e493438a019': '0.21.0',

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
    package = PREFIX + 'PACKAGE-MANIFEST.json'
    if package in archive.namelist():
        edition = json.loads(archive.read(package)).get('edition')
        check_loader_manifest(json.loads(archive.read(manifest)), edition)
    return version
