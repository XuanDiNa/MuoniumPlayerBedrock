"""Exercise published/corrected package metadata through the real Workspace fixture.

Build MenuBEWorkspaceTests and its provider/API fixtures first. This test runs
isolated processes and writes only fixture copies, never a game installation.
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from workspace_package_identity import PREFIX, audit_workspace_archive


def run_case(fixture, package, late, expected):
    with tempfile.TemporaryDirectory(prefix='MuoniumWorkspacePackage-') as temporary:
        root = Path(temporary)
        with zipfile.ZipFile(package) as z:
            for name in ['manifest.json', 'modmenu.settings.json', 'modmenu.json']:
                (root / name).write_bytes(z.read(PREFIX + name))
        command = [str(fixture), str(fixture.parent / 'workspace-mods'), str(root), '0']
        if late:
            command.append('late')
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        assert result.returncode == expected, (package.name, result.stdout, result.stderr)
        if expected:
            assert 'local4 provider must register through the real identity-checked API' in result.stderr
        else:
            assert 'identity-checked workspace passed' in result.stdout
        return dict(package=package.name, loadOrder='provider-first' if late else 'menu-first',
                    exitCode=result.returncode, expectedExitCode=expected,
                    stdout=result.stdout, stderr=result.stderr)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', required=True, type=Path)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.baseline) as old, zipfile.ZipFile(args.candidate) as new:
        try:
            audit_workspace_archive(old)
        except ValueError as e:
            assert 'Workspace native/manifest identity mismatch' in str(e)
        else:
            raise AssertionError('Original published metadata must reproduce the identity failure')
        native_version = audit_workspace_archive(new)
        assert native_version == '0.20.2'
        for name in old.namelist():
            if name.endswith(('.dll', '.exe', '.jar')) or name.startswith(PREFIX + 'runtime/'):
                assert old.read(name) == new.read(name), ('Runtime replaced', name)
        native_manifest = json.loads(old.read(PREFIX + 'manifest.json'))
        native_manifest['version'] = native_version
        assert json.loads(new.read(PREFIX + 'manifest.json')) == native_manifest
        assert old.read(PREFIX + 'mod.json') == new.read(PREFIX + 'mod.json')
        assert old.read(PREFIX + 'modmenu.settings.json') == new.read(PREFIX + 'modmenu.settings.json')
        assert old.read(PREFIX + 'modmenu.json') == new.read(PREFIX + 'modmenu.json')
    cases = [run_case(args.fixture.resolve(), args.baseline, False, 1)]
    cases += [run_case(args.fixture.resolve(), args.candidate, late, 0) for late in [False, True]]
    report = dict(cases=cases, packageGuardRejectsOriginal=True,
                  runtimeByteIdentical=True, settingsDescriptorPreserved=True,
                  gameplayAcceptance='pending')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Workspace package regression passed: original refused, repair accepted in both load orders; runtime preserved.')
