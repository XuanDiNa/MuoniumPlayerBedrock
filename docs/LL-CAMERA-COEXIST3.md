# 0.21.0 LeviLamina camera3 local candidate

適用 Minecraft 1.26.60.05 / LeviLamina Client 26.60.7 / Lamium 0.9.0。
這是運鏡相容修復的本地候選包，使用者已確認在該測試環境「能用」。內部版本仍為 0.21.0，
以 `VERIFICATION.json` 的 DLL 雜湊及日誌 `revision=ll-coexist3` 識別。

## 安裝與驗收

1. 完全退出 Minecraft，先保留目前使用的 DLL 以供回復。
2. 已有完整 0.21.0 環境：解壓 camera3 ZIP 至實例根目錄，替換 DLL 與 manifest。
   首次安裝請先使用修正載入宣告的 0.21.0 LeviLamina 完整包。
3. 保留原本 Java、JAR、設定、帳號及快取。無需替換 ModMenuBE 或 Lamium。
4. 正常啟用 Lamium 0.9.0，進世界播放音樂、啟用運鏡，關閉介面並等待設定的閒置時間。
5. 確認運鏡開始，玩家輸入可退出，工作頁與 Configure 仍可開啟。
   不需同時啟用 Lamium FreeCamera。

本包也包含正確的 `type: native` manifest，避免原 0.21.0 發布包誤用原版
`preload-native` 宣告，導致 LeviLamina 未呼叫模組生命週期及工作頁未註冊。
若只修復工作頁，使用獨立 manifest 修復包即可，毋須更換 DLL。

## Scope and evidence

The failing native session refused the occupied render entry before any camera
sample could be applied. A read-only live jump-chain capture reached Lamium
0.9.0's render and camera-copy detours. Static registration and original-call
review also identified its FreeCamera setup detour. The prior coexistence
profile admitted only the independently reviewed Lamium 0.7.0 image.

This candidate adds a separate, exact 0.9.0 profile. It checks the full DLL
SHA-256 and size, executable module ownership and target prefixes. The exact
LeviLamina/PreLoader ABI checks, game offsets, guarded bytes, bounded jump-chain
validation and the 0.7.0 profile remain. Unknown owners still refuse. Hooks use
the existing official shared dispatcher and resident original-pointer storage.

The production changes are limited to CinematicLaminaHooks.h,
CinematicLaminaHooks.cpp and owner/revision logging in CinematicBridge.cpp.
No Java code, playback, D3D12 behavior, other plugins or game files changed.

Debug and Release fixtures cover chain forwarding, refusal, rollback, IPC
continuity and exact 0.9.0 image/prefix rejection. The profile fixture maps
foreign images in its own process without running DllMain, TLS or hook code.
The Workspace fixture covers both load orders and valid, unready and invalid
API states. The user confirmed camera3 works in the tested LL 26.60.7 / Lamium
0.9.0 setup. Its matching live log recorded 9,072 applied camera commands with
zero conflicts or faults. This acceptance does not establish D3D12 composition:
that session used layered-window output. The later combined-overlay candidate
is documented separately in D3D12-COMBINED-INTEROP.md.

## Rollback

Restore the original 0.21.0 LeviLamina DLL, keeping the corrected native
manifest. Published runtime packages and the frozen host JAR are unchanged by
this local camera candidate.
