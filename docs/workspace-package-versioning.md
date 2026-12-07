# Native identity in JVM-only releases

ModMenuBE checks the provider's loaded module, containing mod folder, manifest
name/entry and exact declared version. These checks remain enabled.

The 0.20.3 release kept the accepted native 0.20.2 DLLs and updated the shared JVM,
but incorrectly changed `manifest.json.version` to 0.20.3. The unchanged DLL
declares 0.20.2, so Workspace registration is rejected. This packaging issue
applies to every edition retaining those binaries, not only Minecraft 26.52.

The repair keeps the native loader manifest at 0.20.2. `mod.json`, the package
inventory and the shared JVM remain at overall release 0.20.3. The automatic
track-change repair is retained. ModMenuBE may display the native manifest version
0.20.2; this is not a rollback of the JVM. A subsequent native release must build
and declare its own matching version.

`tools/workspace_package_identity.py` maps the two verified retained native hashes
to their compiled Workspace version. The public archive audit now rejects a
known retained component with an incompatible loader manifest. Unknown historical
components are outside this regression check, rather than inferred compatible.
This package check does not replace runtime admission or game-profile checks.

`tools/package_workspace_metadata_fix.py` repairs a frozen 0.20.3 distribution,
validates its complete package inventory, preserves every binary/resource/config
descriptor, and updates the inventory for the corrected native manifest. It
creates a new candidate without installing, publishing or changing old packages.

`tests/WorkspacePackageRegression.py` feeds the actual archived descriptors into
the real identity-checked Workspace fixture. It reproduces the original refusal,
tests both load orders after repair, and checks byte-for-byte runtime preservation.
Its underlying fixture exercises five external targets, UI acknowledgements,
return, cancellation, disabled state and expiration. Gameplay acceptance remains
separate from offline registration and handoff checks.
