# MuoniumPlayerBedrock 0.22.0-beta10

這是 Bedrock 內測版，基於 MuoniumPlayer 2.8 開發分支的 `f3cfb499`。Classic 介面可繼續使用 0.21.1。

## 多音軌修正

手動切歌時會保留動態空間預設的設定與旋轉進度。等待新曲分軌時修改的預設與運動速度，會在四軌或六軌接入時沿用，連續手動切歌也適用。

開啟多音軌並分軌後，可啟用「智能預分下一首」。接近曲尾時，播放器可直接從下一首已完成的音訊快取預分開頭，智能混音關閉時也可使用。多音軌頁會顯示等待音訊快取、正在預分或開頭已就緒。若趕不上切歌，下一首先播放原聲，再按既有多音軌模式接續分軌。

開啟多音軌並開始四軌或六軌分離後，切歌會沿用所選模式。新曲準備分軌時會先播放原聲。取消分軌、返回雙聲道或關閉多音軌即可停止自動接續。

beta6 修正 768 MiB 遊戲內 Java 堆積下，一般長度的歌曲未達模型處理階段就因舊門檻退出分軌的問題。播放器按分軌 PCM 實際配置量檢查餘裕，並記錄等待快取、開始分軌和處理結果。

房間語音在裝置中斷後會處理清理期間收到的重新開啟操作。

邊下載邊播的歌曲可以使用同一份音訊快取分軌。若在快取完成前按下「邊聽邊分」，播放器會等下載完成後自動開始分軌。切歌或按下取消會清除這次分軌請求。

保留來源取樣率的串流也可使用多音軌，例如 44.1 kHz 的立體聲歌曲。

## 更新內容

- 音效工作台更新 ViPER 壓縮、環繞、混響和卷積處理。卷積頁可調整原音與效果的比例。
- 場景聲學沿用 Bedrock 方塊快照，接入新版反射方向、餘音過渡和聲學診斷。開啟「場景聲學 → 封閉空間 → 聲學採樣診斷」後退出播放器，即可在世界中查看藍色反射、綠色回傳、黃色命中點和橘色開口路徑。「凍結目前採樣」會固定畫面中的路徑，聲音繼續即時更新。
- 世界音源可在「音效工作台 → 場景聲學」放置、移動或移除。先在世界裡對準六格內的方塊，再打開播放器按「放置音源」。放置後音樂以該位置為聲源。移除後回到隨身播放。
- 音效工作台新增隨身多音軌。相容曲目可在背景分離音軌，分別調整位置、增益與靜音。首次使用視模型安裝狀態下載推理所需檔案。
- 調整播放器設定、音源與歌單版面，延後載入歌單愛心動畫。保留音源的地區提示與依介面語言排序。
- 同步原版好友房間的中繼流程。中繼需可用的服務；Bedrock 的直連房間、語音與代理設定可照常使用。
- 保留 beta2 的 YouTube 喜歡歌曲歌單與汽水後端啟動修正。

Bedrock 診斷射線使用世界疊加層，牆後線段也可能可見。Java 版的世界雙箱／六箱佈置與聽音位校準仍待移植。遊戲內音效、帳號與實際中繼服務待驗收。

## 安裝與使用

- 普通版支援 Minecraft 1.26.51.01、1.26.52.03、1.26.60.05。
- LeviLamina 版支援 Minecraft 1.26.60.05、LeviLamina Client 26.60.14。
- 完全退出遊戲，解壓對應載入器的套件至實例根目錄。初次安裝或缺 Java 21 用 `full`，已有 Java 21 可直接用 `update` 覆蓋。載入器與 ModMenuBE 需另行安裝。
- ModMenuBE 的工作頁可開啟播放器，Configure 進入全局設定。可在全局設定進入 HUD 編輯及快捷鍵綁定。按 Esc 逐層返回。

## English

Bedrock beta based on MuoniumPlayer 2.8 development commit `f3cfb499`. Version 0.21.1 remains available for the Classic UI.

Progressive playback reuses its completed cache file for stem separation. Requests made during the download start automatically once the cache is ready, and can be cancelled without stopping playback. Portable stems also support progressive stereo sources that preserve a native sample rate such as 44.1 kHz.

Once stem separation starts with multitrack listening enabled, the selected four- or six-stem mode continues on subsequent tracks. Cancel separation, return to stereo, or turn off multitrack listening to stop automatic continuation.

Manual track changes preserve the dynamic spatial preset and its orbit position. Preset and motion-speed changes made while waiting for stems carry over when the stems are attached.

Enable **Prepare the next track** after starting stem separation. The player can prepare the next track's intro from its completed audio cache near the end of the current track, with or without Smart Mix. The multitrack page shows the preparation status.

- Updated ViPER compression, surround, reverb and convolution, with a dry/wet control.
- Updated reflections and reverb transitions using Bedrock block snapshots. Enable **Acoustic sampling diagnostics** under Scene Acoustics with Enclosed Spaces on, then close the player to see reflection paths, returns, hit points and openings. Freeze retains the visible paths while the audio keeps updating.
- Place, move or remove a world sound source from **Effects Workbench → Scene Acoustics**. Aim at a block within six blocks before opening the player and selecting **Place source**.
- Portable multitrack listening can separate supported tracks in the background and adjust position, gain and mute per stem. The inference model and runtime may need a first-use download.
- Updated settings, music source selection and playlists. Playlist heart animations load on demand.
- Updated optional listening-room relay flow. Bedrock direct rooms, voice and proxy settings remain available.

The Bedrock world overlay can show diagnostic rays through terrain. Java Edition multi-speaker placement and calibration are still pending. In-game testing is pending.

Exit Minecraft, then extract the matching loader edition into the instance root. Vanilla supports 1.26.51.01, 1.26.52.03 and 1.26.60.05. LeviLamina supports 1.26.60.05 with Client 26.60.14. Use `full` for a fresh installation with Java 21, or `update` for a direct upgrade with Java 21 already present. Install ModMenuBE and your loader separately. Open the player from Workspace or global settings from Configure.

## Build

Run `gradle -p jvm -Pupstream280Dev --no-daemon installDist` with Java 21. The revised sources and the resolutions under `jvm/src/upstream280Dev` target upstream commit `f3cfb499a68f38fdf27ad7b57e21b7b183fb37a5`. Native bridge and ModMenuBE Workspace metadata remain paired at 0.21.0. Test evidence and package checks are in `VERIFICATION.json`.
