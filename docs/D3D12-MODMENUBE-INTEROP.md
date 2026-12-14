# D3D12 / ModMenuBE coexistence profile

This profile enables Muonium composition after a verified ModMenuBE overlay.
It does not change Minecraft RVAs or loosen game-image admission.

The supported x64 ModMenuBE image is exactly 2,215,936 bytes, SHA-256:
`BB7CBE2C75AF8C63434B86D4D527A4FAD932CB50643D295159418015B935F7EC`.
The review12 native-entry build of ModMenuBE 0.3.0 is also supported:
2,201,088 bytes, SHA-256
`A3104FD33B67EC209CFE12CEB2AD10A4982E501BDEB46755EC68A5EA2A52CAE2`.
Its exact-image IDA review and live call-chain snapshot establish the following
additional profile; a version string alone never selects it.

| Callback | RVA | Verified body bytes | Original pointer RVA |
| --- | --- | --- | --- |
| Present | 0xB4BA0 | 128 | 0x209FE8 |
| Present1 | 0xB4C30 | 144 | 0x209FF0 |
| ResizeBuffers | 0xB4CD0 | 212 | 0x209FF8 |
| ResizeBuffers1 | 0xB4DB0 | 589 | 0x20A000 |

Other ModMenuBE builds retain the existing fallback unless separately verified.
This DLL is not bundled with Muonium.

The matching PDB was validated using DIA `loadDataForExe` (RSDS GUID prefix
`7c4d02f1-47f6-45d2`, age 23). Source review confirmed that rendering and its
lock release precede these original-function calls:

| Callback | RVA | Verified body bytes | Original pointer RVA |
| --- | --- | --- | --- |
| Present | 0xB8D40 | 128 | 0x20DB18 |
| Present1 | 0xB8DD0 | 144 | 0x20DB20 |
| ResizeBuffers | 0xB8E70 | 212 | 0x20DB28 |
| ResizeBuffers1 | 0xB8F50 | 589 | 0x20DB30 |

Admission checks the complete file hash, all callback bodies, ownership of the
system detours, and readable nonrecursive original pointers on writable pages
inside the verified image. The module is pinned before slot use. Four pointer
updates use compare/exchange with rollback on conflict. Muonium never rewrites
the foreign callback bodies or removes ModMenuBE's hooks. All remaining system
entries must still be pristine. Combined Arke / ModMenuBE ownership now uses
the per-function plan described in [D3D12-COMBINED-INTEROP.md](D3D12-COMBINED-INTEROP.md).

`D3D12ModMenuInteropTests` maps the exact DLL without running its entry point,
imports or callbacks. It reproduces the detours, verifies admission, then uses
typed stand-ins only in that disposable test mapping. GPU readback checks
composition order, single alpha blending, preservation of the foreign image,
Present/Present1, and both resize routes. Negative fixtures check an unknown
detour, changed callback, missing pointer and recursive pointer. This is offline
evidence; actual Minecraft/ModMenuBE gameplay acceptance is still required.
