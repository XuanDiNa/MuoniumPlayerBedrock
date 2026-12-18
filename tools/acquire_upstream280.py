"""Acquire one of the two pinned 2.8.0 source snapshots."""
import argparse
import json

import acquire_upstream275 as acquire
from prepare_upstream280 import DEV, DEV_PIN, NEW, PIN

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dev', action='store_true')
    dev = parser.parse_args().dev
    acquire.PIN = DEV_PIN if dev else PIN
    acquire.TARGET = DEV if dev else NEW
    acquire.ART = acquire.ROOT / ('artifacts/upstream280-dev-20261217' if dev else 'artifacts/upstream280-20261215')
    if dev:
        acquire.BASE_PIN = PIN
        acquire.BASE = NEW
    else:
        acquire.BASE_PIN = '9068ce7c052a09e5563a2272ff79704e9d5d5c6c'
        acquire.BASE = acquire.ROOT / 'vendor/MuoniumPlayer-2.7.5'
    acquire.main()
    path = acquire.TARGET / 'SOURCE-MANIFEST.json'
    value = json.loads(path.read_text(encoding='utf-8'))
    value.update(version='2.8.0-dev' if dev else '2.8.0-beta', branch='dev', userRequestedBeta=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
