# D3D12 Arke / ModMenuBE combined composition candidate

本地修復候選：0.21.0 / `ll-d3d12-combined1`。
適用於 Minecraft 1.26.60.05、LeviLamina Client 26.60.7，及下列已核實的
Arke / ModMenuBE DLL。內部版本仍為 0.21.0，以候選包雜湊與
`D3D12 INTEROP revision=combined1` 日誌識別。這次包含已驗收的
Lamium 0.9.0 運鏡修復。2026-12-10 實機日誌已確認新的合成 DLL 持續提交
原生 D3D12 畫面，運鏡命令也成功套用；畫面細微閃爍仍須由實際觀察確認。

## 安裝與測試

1. 完全退出遊戲，保留目前可用的 DLL 以供回復。
2. 已有完整 0.21.0 LeviLamina 環境：將本候選更新包解壓至實例根目錄，
   替換 `mods/MuoniumPlayerBedrock/` 內的 DLL 與 manifest。
   本包不包含 Java 執行環境，首次安裝請先使用 0.21.0 LeviLamina 完整包。
3. 保留目前的 JAR、設定、帳號與快取，使用目前已驗證的 Arke / ModMenuBE。
4. 啟動後開啟播放器，確認工作頁、Configure、歌詞與電影黑邊持續顯示。
   開關播放器、切出返回及改變視窗大小，確認無新增閃爍。
5. 日誌應先有 `D3D12 INTEROP revision=combined1`，再有
   `D3D12 READY backend=native queue=verified-backbuffer-submission`。
   後續 `D3D12 STATUS native=1` 的 `draws` 增加才表示遊戲中確實持續提交。
   單獨 `D3D12 ARMED` 只代表掛鉤已建立。
6. 運鏡只需確認沒有新增回歸，不必重做已完成的 Lamium 測試。

若無法使用，恢復之前驗收的 camera3 DLL，保留正確的 `type: native`
manifest。提供本輪 `mods/MuoniumPlayerBedrock/logs/` 日誌即可。

## Confirmed cause

The live session had Arke outside ModMenuBE for Present and Present1,
Arke alone for ExecuteCommandLists, and ModMenuBE alone for both resize
functions. The old admission expected one overlay to own every relevant
system entry directly and also lacked the installed Arke image profile.
Initialization therefore refused before native queue selection and retained
layered-window output. Arke's disabled feature setting did not remove its
resident graphics hooks.

The installed chain was observed with read-only process access. Arke's exact
callbacks and original slots were independently reviewed with IDA; ModMenuBE's
existing exact PDB/source profile remains in use. No game offsets changed.

## Exact profiles

Current Arke: 36,545,024 bytes, SHA-256
`83D23F334CC8258E7BDCCBC966FD82CBEC5B4DD7D97EDFE958B8657A4175B152`.

| Arke callback | RVA | Complete body bytes | Original slot RVA |
| --- | --- | --- | --- |
| Present | 0x96240 | 178 | 0x21B11B0 |
| Present1 | 0x96330 | 188 | 0x21B11B8 |
| ExecuteCommandLists | 0x96420 | 60 | 0x21B11C0 |

Registration at 0x91BE0 associates these with swapchain vtable slots 8 and 22,
and command queue slot 10. Present callbacks perform overlay work before the
original call. Execute calls its original first, followed by an optional
secondary callback at 0x21B11C8; that secondary slot is never replaced.

The independently reviewed older Arke image
`98EFECBD6A932F613D3BC1FA8CBD35ABB9B6DB7B58B89994371B8020D3AD7515`
remains supported. ModMenuBE remains pinned to SHA-256
`BB7CBE2C75AF8C63434B86D4D527A4FAD932CB50643D295159418015B935F7EC`;
see [its profile](D3D12-MODMENUBE-INTEROP.md).
These foreign binaries are not included in this candidate.

## Admission and transaction

The bridge validates full DLL hashes, all callback bodies, writable original
slot ownership and executable pointers. For each of five relevant system
functions, it verifies the system patch suffix and a bounded E9 / FF25 chain
to a reviewed callback. At most two reviewed overlay owners are permitted.
Each leaf must forward through a trampoline with original system bytes and a
jump back immediately after those bytes. Unknown owners, arbitrary tails,
cycles, missing originals, changed callback bodies and unknown file identities
refuse admission. ResourceBarrier, Reset, Close and SetColorSpace1 must remain
pristine. All system APIs are discovered through COM, with no Windows RVAs.

Only the deepest reviewed original-call slot is changed for each function.
Thus composition runs after both overlays regardless of their order. Modules
are pinned before slot use. Five compare/exchange operations form a guarded
installation transaction; a conflict restores preceding Muonium writes only
when those slots still contain Muonium callbacks. Later foreign replacements
are preserved. Existing foreign detours and instructions are never rewritten.

The existing queue proof, GPU fence handling, formats and fallback conditions
remain. This repair does not implement entity depth or change lyric occlusion.

## Offline evidence

Debug and Release owned fixtures cover forward/reverse order, Arke alone,
ModMenuBE alone and the older Arke profile. GPU readback checks single alpha
composition after both foreign overlays, preservation outside the player crop,
Present / Present1 and both resize routes. No foreign lifecycle or hook code
is executed; typed test bodies are used only in disposable fixture mappings.

Negative tests cover unknown roots and tails, unknown middle forwarding,
cycles, missing/recursive originals, changed bodies and a byte-different
file with the same callback code. Transaction tests exercise conflicts at all
five positions, sparse ownership and preservation of a later owner's write.
Existing native composition, runtime resolution, D3D11 fallback, transfer,
texture reuse, admission rollback, camera and Workspace checks also run.
See the candidate's `VERIFICATION.json` for exact results and DLL identity.

The 2026-12-10 native session loaded candidate DLL SHA-256
`569E99A8C27D978D937A59040104FF3F2510F7F0C6E1082B9EB03E493438A019`.
It registered Workspace and original Configure, reached verified native D3D12
queue submission, and recorded 17,276 drawn frames with zero failures. Camera
commands were applied 29,956 times with zero conflicts or faults. The host JAR
remained byte-identical. A font-loading startup stall was followed by recovery.

This establishes live submission in the tested setup, while visual stability,
resize behavior and other loader/game combinations retain their own acceptance
boundaries. The session did not exercise either resize route. See
[the verification record](verification/ll-d3d12-combined1.json) for the exact
profiles and test summary.
