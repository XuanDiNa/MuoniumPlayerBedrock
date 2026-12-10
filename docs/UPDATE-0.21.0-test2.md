# 0.21.0-test2

## 更新與使用

- ModMenuBE → MuoniumPlayerBedrock → Configure，直接開啟原作全局設定。設定標題列的「編輯 HUD」可進入新版 HUD 編輯介面；按 Esc 返回。保留既有工作頁入口，無需替換 ModMenuBE。
- 修正歌曲選單「更多操作」子選單不顯示，以及移向子選單時提早收起的問題。
- 修正選單與後方播放進度條、音量控制的點擊穿透；點外面關閉選單的同一次按壓也不會變成拖動播放條。
- 「世界定位 3D 歌詞」成為首次使用／未設定時的預設顯示方式。保留既有使用者選擇。
- 包含先前 0.21.0-test1 的上游 2.7.3 同步與版本顯示修正。

完全退出遊戲後，將對應套件解壓至實例根目錄。首次安裝用 full；已有完整執行環境用 update。原版四個版本共用 vanilla 套件，LeviLamina 26.60 使用獨立套件。套件不覆蓋帳號、歌單、快取或個人設定。

請驗收：開啟 Configure → 全局設定 → 編輯 HUD → Esc 返回；移向「更多操作」並點子項；在播放條上方開選單，確認操作不會跳轉播放進度；切換視窗再返回，確認音樂與背景工作持續。

本次為可測試候選版。離線繪製與原生接口測試不代表 Minecraft 實機驗收；玩家／生物遮擋 3D 歌詞仍待完善。

## Changes and usage

- ModMenuBE → MuoniumPlayerBedrock → Configure now opens the original global settings. Use **Edit HUD** in its header to open the new HUD studio, and Esc to return. Existing Workspace entries remain available; no ModMenuBE replacement is included.
- Fixed invisible **More actions** submenus and premature closing while moving into a submenu.
- Menu clicks, including a held dismissal press, no longer reach the playback seek bar or volume controls behind them.
- World-positioned 3D lyrics are the default for new or unset preferences. Existing choices are preserved.
- Includes the upstream 2.7.3 migration and version-label correction from 0.21.0-test1.

Exit Minecraft, then extract the matching archive into the instance root. Use **full** for a first installation, or **update** with an existing complete runtime. The four vanilla versions share one package; LeviLamina 26.60 uses its own package. Account data, playlists, cache and user configuration are preserved.

This is a test candidate. Owned-window rendering and native API tests do not replace Minecraft gameplay acceptance. Entity occlusion of 3D lyrics remains unfinished.
