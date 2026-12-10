"""Repair an edition manifest without changing packaged executable content."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile

from workspace_package_identity import PREFIX, check_loader_manifest, check_workspace_identity


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def sha(data):
    return hashlib.sha256(data).hexdigest().upper()


def repair(source, destination, reference):
    assert not destination.exists(), destination
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(reference) as accepted:
        manifest_key = PREFIX + 'manifest.json'
        package_key = PREFIX + 'PACKAGE-MANIFEST.json'
        package = json.loads(original.read(package_key))
        edition = package['edition']
        before = json.loads(original.read(manifest_key))
        repaired = json.loads(accepted.read(manifest_key))
        repaired['version'] = before['version']
        check_workspace_identity(repaired, package['nativeHostVersion'])
        check_loader_manifest(repaired, edition)
        data = encode(repaired)
        original_names = original.namelist()
        assert len(original_names) == len(set(n.casefold() for n in original_names))
        package['files'][manifest_key] = dict(bytes=len(data), sha256=sha(data))
        report_key = PREFIX + 'docs/LOADER-MANIFEST-REPAIR.json'
        report = encode(dict(version=before['version'], edition=edition,
            oldManifest=before, manifest=repaired, runtimeUnchanged=True,
            description='Restore the edition-specific loader declaration; retain native DLL, Java host and user configuration.',
            gameplayAcceptance='pending'))
        package['files'][report_key] = dict(bytes=len(report), sha256=sha(report))
        metadata = encode(package)
        with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED) as output:
            for info in original.infolist():
                content = data if info.filename == manifest_key else metadata if info.filename == package_key else original.read(info)
                output.writestr(info, content)
            output.writestr(report_key, report)
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(destination) as output:
        assert output.testzip() is None
        for name in original.namelist():
            if name not in {manifest_key, package_key}:
                assert original.read(name) == output.read(name), name
        package = json.loads(output.read(package_key))
        assert set(package['files']) == set(output.namelist()) - {package_key}
        for name, expected in package['files'].items():
            content = output.read(name)
            assert expected == dict(bytes=len(content), sha256=sha(content)), name
        check_loader_manifest(json.loads(output.read(manifest_key)), edition)
    return dict(archive=destination.name, bytes=destination.stat().st_size,
                sha256=sha(destination.read_bytes()), runtimeUnchanged=True,
                manifestBefore=before, manifestAfter=repaired)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(repair(args.source, args.output, args.reference), indent=2))
