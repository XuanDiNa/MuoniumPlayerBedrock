# MuoniumPlayerBedrock 0.22.0-beta2

此內測版同步 MuoniumPlayer 2.8.0 beta 的新版播放器。想繼續使用 Classic 播放器佈局，請保留 0.21.1。

## 本次修正

- 修正 YouTube「喜歡的歌曲」歌單請求回傳 HTTP 400；支援直接貼入該歌單網址，保留分頁載入。
- 汽水後端的生命週期與安裝器共用啟動鎖，啟動後立即記錄程序歸屬，避免同一播放器重複啟動並搶佔 8787 埠。已有健康的手動後端會沿用。
- 汽水推薦模式在背景等待後端就緒，啟動期間繼續顯示現有清單，不再把正常啟動當成 30 秒的連線失敗。

上述是程式與離線回歸驗證範圍；實際帳號歌單及汽水服務仍需遊戲內驗收。介面大畫面搬運耗時尚待優化；本次未改動原生合成或運鏡掛鉤。

## 功能與使用

- 統一新版播放器介面，加入頁面前進／返回、搜尋歷史、音源快速切換和新版過場動畫。
- 帳號與音源集中管理；非中文介面優先顯示 YouTube、Spotify、Apple Music，中國平台顯示地區／帳號提示。
- 歌單可搜尋、改變顯示排序及批量操作；佇列移除可撤銷。
- HUD 工作室支援對齊吸附、版面撤銷／重做；Ctrl+Z 撤銷，Ctrl+Y 重做。
- 快取增加分類、歌曲明細、位置選擇和可選的純記憶體播放。快取位置變更依頁面提示重啟後生效。
- 同步新版音訊緩衝、歌詞排程、封面處理和背景工作管理。
- 保留 Bedrock 房間語音、麥克風增益、拒聽快捷鍵、距離語音和音樂廣播。

## 安裝

完全退出 Minecraft，依載入器選擇一個套件，解壓至實例根目錄。ModMenuBE 與載入器另外安裝。

- 普通版：Minecraft 1.26.51.01 / 1.26.52.03 / 1.26.60.05。
- LeviLamina 版：Minecraft 1.26.60.05 / LeviLamina Client 26.60.14。
- 首次安裝或缺少 Java 21：選 full。舊版直接升級：選同載入器的 update，無須先下載 0.21.0 或 0.21.1。
- update 包含全部播放器程式、原生橋接、依賴及工作頁宣告，只不含 Java 執行環境。保留使用者設定、帳號、歌單及快取；不要混裝兩種載入器版本。

ModMenuBE → MuoniumPlayerBedrock → 工作頁開啟播放器；Configure 開啟全局設定。全局設定可進入 HUD 編輯與快捷鍵綁定，Esc 逐層返回。

此為本機內測候選包，尚待遊戲內驗收。未安裝至遊戲，未發布為 GitHub 正式版。本次不包含新版 Lamium 運鏡相容；不需替換 Lamium 或 ModMenuBE。實體遮擋歌詞仍待完善。

## English

This beta follows MuoniumPlayer 2.8's unified player UI. Keep 0.21.1 if you prefer the Classic player layout.

Beta 2 fixes the invalid YouTube liked-songs browse ID and accepts liked-playlist links with pagination. Qishui's lifecycle and installer share one process-start gate, preventing duplicate child processes in the same player; a healthy manually started backend is reused. Recommendation loading waits in the background for backend readiness instead of caching a normal cold start as a 30-second connection failure. Real-account service acceptance is pending. Full-frame transfer performance and new Lamium camera compatibility remain outside this fix.

New features include page history, search history, quick source switching, unified accounts, playlist filtering/sorting/batch actions, undo for queue removal, HUD snapping and undo/redo, categorized cache management and optional memory-only playback. Audio buffers, lyrics, artwork and background scheduling follow the new upstream code. Bedrock voice rooms, microphone gain, deafen controls, distance voice and music broadcasting remain available.

Exit Minecraft and extract the matching loader edition into the instance root. Install ModMenuBE and the loader separately. Vanilla supports 1.26.51.01 / 1.26.52.03 / 1.26.60.05; LeviLamina supports 1.26.60.05 / Client 26.60.14. Full includes Java 21. Update supplies every program file and dependency except Java 21, and upgrades older installations directly without an intermediate release. Preserve accounts, settings, playlists and cache. Do not mix loader editions.

Open the player from ModMenuBE's Workspace, or global settings from Configure. Global settings contain HUD editing and key bindings. Esc returns through the interface layers. Ctrl+Z undoes a HUD layout change; Ctrl+Y redoes it.

Local beta candidate; in-game acceptance is pending. No game installation or public beta publication was performed. This update does not include new Lamium camera compatibility. Entity lyric occlusion remains deferred.

## Build provenance

Player: 0.22.0-beta2. Upstream: 2.8.0-beta, dev commit d5779d226dc9dd66c94060c6a2a7f50d3eac4536.
The supplied Fabric JAR identifies itself as 2.8.0; it is a reference artifact, not executed as the Bedrock runtime.

Native bridge and Workspace identity remain paired at 0.21.0. Accepted native DLLs are unchanged and not rebuilt. No Minecraft executable, Lamium or ModMenuBE is modified. Java 21 uses the portable mapped PCM backend; the original Java 25-only FFM and Java-edition game hooks are excluded. Bedrock retains its own frame pacing, render context and D3D11/D3D12 composition; upstream Minecraft OpenGL HUD capture is not substituted into the native hook chain.

Source builds: gradle -p jvm -Pupstream280 --no-daemon installDist. Base vendor snapshots remain content-pinned; reviewed resolutions live under jvm/src/upstream280. Test results and packaged hashes are in VERIFICATION.json.

The Qishui startup regression uses an owned local Node fixture, never the real signing service. Tests accept a Node executable through `muonium.qishui.fixtureNode` (default Windows installation: `C:/Program Files/nodejs/node.exe`).
