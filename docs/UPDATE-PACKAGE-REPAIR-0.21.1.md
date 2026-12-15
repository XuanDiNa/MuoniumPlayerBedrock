# 0.21.1 complete updates

The original common update contained only the player JAR. It is superseded by
separate ordinary and LeviLamina complete program updates. Derive each update
from its audited full archive with tools/package_upgrade_bundle.py: only the
bundled runtime/ subtree is omitted. User settings and account/cache directories
are forbidden. The native DLL and loader/Workspace metadata retain their exact
tested pairing. Program binaries and player behavior have not changed.

Upgrade validation overlays each archive onto real 0.20.3 and 0.21.0 packages
with custom settings/data, verifies every current dependency is present, checks
settings/data/runtime preservation and runs both Workspace loader orders.
These are offline packaging checks; they do not claim new gameplay acceptance.
