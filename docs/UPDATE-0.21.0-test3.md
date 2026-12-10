# 0.21.0-test3

## 更新與使用

- 原作全局設定新增「快捷鍵」分類：Configure → 快捷鍵 → 開啟快捷鍵設定。
- 在開啟的按鍵綁定頁選「播放」或「語音」分類，點擊要修改的按鍵，按下組合鍵，再按 Apply 儲存。支援開啟播放器、播放／暫停、上／下一首、音響、迷你播放器、HUD 編輯、島內搜尋、麥克風及拒聽，共十項綁定。
- 修正 ModMenuBE 0.2.1 沒有獨立「一般設定」按鈕時找不到快捷鍵的問題。綁定頁開啟期間暫停播放器自己的 Configure 回呼，關閉後恢復，避免反覆跳回原作設定。
- 沿用現有 ModMenuBE。開頁不修改快捷鍵；Apply 儲存，返回／取消放棄尚未套用的修改。音樂及背景任務繼續執行。
- 包含 test2 的原作全局設定與 HUD 編輯入口、更多操作選單及點擊穿透修復，以及新使用者預設世界定位 3D 歌詞。

完全退出遊戲後，將對應 ZIP 解壓到實例根目錄。首次安裝用 full，已具備完整環境用 update；保留既有設定、帳號、歌單與快取。原版四版本使用 vanilla，LeviLamina 26.60.7 使用獨立 levilamina 套件。

請驗收：Configure → 快捷鍵 → 開啟快捷鍵設定 → 播放／語音 → 點擊按鍵並綁定 → Apply。返回後再次打開 Configure，確認仍進入原作全局設定；切出再返回，確認操作恢復。

此為可測試候選版。離線及原生接口測試不代表 Minecraft 實機驗收；玩家／生物遮擋歌詞仍待完善。

## Changes and usage

- Added **Shortcuts** to the original global settings: Configure → Shortcuts → Open shortcut settings.
- Select **Playback** or **Voice**, click a binding, press your key combination, then click **Apply**. Ten actions are available: player, play/pause, next/previous, speaker, mini player, HUD editor, island search, microphone and deafen.
- Fixed access with ModMenuBE 0.2.1, which has no separate Settings button. The player's external Configure callback pauses while the passive settings page is open, then returns when it closes, preventing a navigation loop.
- Keeps the installed ModMenuBE. Opening the page makes no binding changes. Apply saves; Back/Cancel discards unsaved edits. Music and background work continue.
- Includes test2's original settings/HUD entry, More actions and click-through fixes, and default world-positioned 3D lyrics for new users.

Exit Minecraft, then extract the matching archive into the instance root. Use full for a first installation or update with an existing complete runtime. Keep settings, accounts, playlists and cache. Use vanilla for the four supported game versions, or levilamina for Client 26.60.7.

This is a test candidate; Minecraft gameplay acceptance is pending.
