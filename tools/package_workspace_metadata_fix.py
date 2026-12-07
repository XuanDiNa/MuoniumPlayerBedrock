"""Create an uninstalled 0.20.3 Workspace metadata repair from a frozen package.

The native DLL and JVM are kept byte-for-byte. The native loader manifest keeps
the native component version; mod.json and the package retain the overall 0.20.3
release version. Run with --baseline and a new --output ZIP path.
"""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile

from package_upstream261 import PREFIX, archive, encoded, manifest_check, read_archive, sha
from workspace_package_identity import NATIVE_WORKSPACE_VERSIONS, audit_workspace_archive

JAR = PREFIX + 'jvm/lib/MuoniumBedrockHost.jar'
ACCEPTED_JAR = 'bac0b0886ab379e2d5d955689224288939179ec02bc5b9aebd6cec78138c446f'
GUIDE = '''# 0.20.3 Workspace repair

完全退出 Minecraft，將對應環境的更新包解壓至實例根目錄，合併 mods。
重新啟動後：ModMenuBE → MuoniumPlayerBedrock → 工作頁，測試播放器及 HUD 編輯，
再按 Esc 返回。開頁不會自動播放；普通設定仍透過 Configure 開啟。

本候選修正 0.20.3 打包時的原生版本資料錯位。原生 DLL 是已驗收的 0.20.2，
所以載入清單保留 0.20.2；整體套件與共用 JVM 仍是 0.20.3，保留自動切歌修復。
不更換 ModMenuBE、原生 DLL、Java 執行環境或既有設定。
工作頁遊戲內驗收待測；離線註冊／開啟／返回測試不代表實機驗收。

Exit Minecraft completely. Extract the matching update into the instance root.
Open ModMenuBE → MuoniumPlayerBedrock → Workspace and check Player / HUD editor
and Esc return. Configure remains ordinary settings; discovery starts no playback.

The native loader manifest must identify the unchanged native 0.20.2 DLL.
The package/JVM stay at 0.20.3, including the accepted track-change fix.
ModMenuBE, native binaries, Java and user settings are preserved.
Workspace gameplay acceptance is pending.
'''


def repair(baseline, output):
    files = read_archive(baseline)
    manifest_check(files)
    dll_name = PREFIX + 'MuoniumPlayerBedrock.dll'
    native_hash = hashlib.sha256(files[dll_name]).hexdigest()
    native_version = NATIVE_WORKSPACE_VERSIONS[native_hash]
    assert hashlib.sha256(files[JAR]).hexdigest() == ACCEPTED_JAR, 'Unexpected JVM component'
    native_manifest = json.loads(files[PREFIX + 'manifest.json'])
    assert native_manifest['name'] == 'MuoniumPlayerBedrock'
    assert native_manifest['entry'] == 'MuoniumPlayerBedrock.dll'
    assert native_manifest['version'] == '0.20.3'
    assert json.loads(files[PREFIX + 'mod.json'])['version'] == '0.20.3'
    original = dict(files)
    native_manifest['version'] = native_version
    files[PREFIX + 'manifest.json'] = encoded(native_manifest)
    files['WORKSPACE-REPAIR.md'] = GUIDE.encode('utf-8')
    candidate = json.loads(files['CANDIDATE.json'])
    candidate.update(githubPublication=False, workspaceMetadataRepair=True,
                     workspaceGameplayAcceptance='pending', nativeComponentVersion=native_version)
    files['CANDIDATE.json'] = encoded(candidate)
    inventory_name = PREFIX + 'PACKAGE-MANIFEST.json'
    inventory = json.loads(files[inventory_name])
    inventory.update(nativeComponentVersion=native_version, workspaceMetadataRepair=True)
    inventory['files'] = {n: dict(bytes=len(data), sha256=sha(data))
                          for n, data in sorted(files.items()) if n != inventory_name}
    files[inventory_name] = encoded(inventory)
    changed = {n for n in files if files[n] != original.get(n)}
    assert changed == {PREFIX + 'manifest.json', 'WORKSPACE-REPAIR.md',
                       'CANDIDATE.json', inventory_name}, changed
    output.parent.mkdir(parents=True, exist_ok=True)
    archive(output, files, distribution=True)
    with zipfile.ZipFile(output) as z:
        assert audit_workspace_archive(z) == native_version
    return dict(package=output.name, bytes=output.stat().st_size,
                sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                nativeVersion=native_version, nativeSha256=native_hash,
                jarSha256=ACCEPTED_JAR, changed=sorted(changed),
                runtimePreserved=True, gameplayAcceptance='pending')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(repair(args.baseline, args.output), ensure_ascii=False, indent=2))
