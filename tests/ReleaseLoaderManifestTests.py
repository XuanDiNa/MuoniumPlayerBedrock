"""Catch edition mixing that prevents the actual loader from calling the DLL."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from workspace_package_identity import check_loader_manifest


class LoaderManifestTests(unittest.TestCase):
    def manifest(self):
        return dict(name='MuoniumPlayerBedrock', entry='MuoniumPlayerBedrock.dll',
                    version='0.21.0', type='preload-native', platform='client')

    def test_ll_refuses_vanilla_manifest_even_when_versions_match(self):
        with self.assertRaisesRegex(ValueError, 'native'):
            check_loader_manifest(self.manifest(), 'levilamina')

    def test_ll_requires_arke_load_order_without_making_it_mandatory(self):
        manifest = self.manifest()
        manifest['type'] = 'native'
        with self.assertRaisesRegex(ValueError, 'arke'):
            check_loader_manifest(manifest, 'levilamina')
        manifest['optionalDependencies'] = [dict(name='arke')]
        check_loader_manifest(manifest, 'levilamina')

    def test_vanilla_accepts_preload_manifest(self):
        check_loader_manifest(self.manifest(), 'vanilla')

    def test_vanilla_refuses_ll_manifest(self):
        manifest = self.manifest()
        manifest['type'] = 'native'
        with self.assertRaisesRegex(ValueError, 'preload-native'):
            check_loader_manifest(manifest, 'vanilla')

    def test_unknown_edition_is_not_silently_treated_as_vanilla(self):
        with self.assertRaises(ValueError):
            check_loader_manifest(self.manifest(), 'other')


if __name__ == '__main__':
    unittest.main()
