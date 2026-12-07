Windows x64 的 Minecraft Bedrock 客戶端音樂播放器，移植自 [MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion)，感謝原作者的支持。

### 本次修復

- **修復 0.20.3 工作頁無法使用**：修正發布包的版本資料，恢復播放器與 HUD 編輯等入口。此問題來自 0.20.3 套件，與 Minecraft 遊戲版本無關；原版四版本及 LeviLamina 的完整包／更新包均已更正。
- **已下載舊 0.20.3 的用戶**：請重新下載對應更新包，完全退出遊戲後解壓至實例根目錄，完整覆蓋 `mods/MuoniumPlayerBedrock/`，包括 `manifest.json`；保留原有設定，無須更新 ModMenuBE。
- 選單可能顯示原生元件版本 **0.20.2**，這是正常的；播放器套件與自動切歌修復仍為 **0.20.3**。
- 修復遊玩時自動切歌造成明顯卡頓的問題：智能混音關閉時，不再觸發額外的節拍分析。
- 節拍與運鏡共用背景分析快取，避免逐幀讀檔及重複分析；切歌後釋放臨時解碼器。
- 直接安裝對應更新包即可，無須開啟智能混音、預下載下一首或重設設定。

### 功能

- **多音源與歌單**：網易雲、QQ、波點、酷狗、汽水、Bilibili、YouTube Music、Spotify、Apple Music；依平台提供搜尋、登入、推薦及帳號歌單。
- **播放與快取**：漸進播放、智能混音、響度均衡、下載管理；可查看快取、自選資料夾與容量上限。「預下載下一首」與「保留音樂快取」預設關閉。
- **HUD 與外觀**：迷你播放器、靈動島、2D／世界定位 3D 歌詞、歌詞刷新率、字型選擇、主題與動畫；保留舊版 HUD 編輯及新版設定中心。
- **場景效果**：環境／材質聲學、固定音源、電影運鏡與電影黑邊；支援 D3D11／D3D12 遊戲內合成。
- **一起聽與語音**：直連房間、可選穿透、連線延遲顯示；純客戶端房間語音、距離衰減、方向與方塊遮擋、當前音樂廣播。可選麥克風／耳機裝置、調整麥克風增益，並綁定開麥及拒聽快捷鍵。
- **介面語言**：繁體中文、簡體中文、English、日本語、한국어、Bahasa Indonesia、Tiếng Việt，以及德、法、西、葡萄牙（巴西）、俄語入口。已補齊英語與上述亞洲語言的登錄設定文字、下載管理及字型選擇；修復韓語名稱空白。歐洲語言尚未翻譯的文字使用英語，部分專用對話框仍可能顯示中文。
- **相容性修正**：LeviLamina 版已包含同版遊戲因啟動器標記差異被誤拒載入的修復。

### 下載與安裝

**平台：Windows x64。ModMenuBE 與對應載入器需另行安裝。**

| 適用環境 | 首次安裝（含 Java 21） | 已有完整環境 |
| --- | --- | --- |
| 原版 1.26.45.01／1.26.51.01／1.26.52.03／1.26.60.05 | [原版完整包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.20.3/MuoniumPlayerBedrock-0.20.3-vanilla-mc26.45-26.51-26.52-26.60-full.zip) | [原版更新包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.20.3/MuoniumPlayerBedrock-0.20.3-vanilla-mc26.45-26.51-26.52-26.60-update.zip) |
| 1.26.60.05／LeviLamina 26.60.7 | [LeviLamina 完整包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.20.3/MuoniumPlayerBedrock-0.20.3-levilamina-mc26.60-full.zip) | [LeviLamina 更新包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.20.3/MuoniumPlayerBedrock-0.20.3-levilamina-mc26.60-update.zip) |

1. 完全退出遊戲，依環境選擇套件；原版與 LeviLamina 版擇一安裝。
2. 解壓到實例根目錄並合併 `mods` 資料夾，保留原有設定、帳號、歌單與快取。已有完整環境可用更新包。
3. 安裝相容的 [ModMenuBE](https://github.com/AFAlimru/ModMenuBE)。工作頁需要提供 Workspace V1 API 的版本；配套與 Configure 備援詳見[選單說明](https://github.com/XuanDiNa/MuoniumPlayerBedrock/blob/main/docs/modmenube-migration.md)。

### 怎麼使用

- **開啟播放器／HUD 編輯**：ModMenuBE → MuoniumPlayerBedrock → 工作頁 → 對應按鈕；使用 Configure 備援時從播放器工具頁開啟。按 Esc 返回，快捷鍵可在設定中自行綁定。
- **切換語言／外觀**：HUD 編輯 → 介面與主題 → 設定介面 → 介面語言。切換後重開已開啟的頁面即可，不需重啟遊戲或停止音樂；韓語名稱修復不需刪除字型快取。
- **非中文介面**：音源清單優先顯示 YouTube／Spotify／Apple Music，新設定預設 YouTube；已儲存的音源保持原選擇。中國平台會提示地區、帳號及訂閱限制。
- **一起聽／語音**：一起聽 → 直連房間，建立或加入房間後開啟「房間語音」。選擇麥克風／耳機，可啟用距離語音或「廣播當前音樂」；拒聽會同時停止收聽及送音。房主需在線，跨網路連線需要可達的位址或穿透；無需 Minecraft 伺服器插件。
- **運鏡**：HUD 編輯中開啟電影運鏡，播放音樂並在世界內靜止等待設定時間；玩家操作會退出運鏡。
- **下載與快取**：從播放器開啟下載管理；HUD 編輯中的臨時檔案／快取選項可管理預下載、快取位置及容量。

音源仍受平台版權、登入、訂閱及網路限制；Spotify 透過其他音源匹配播放。YouTube 仍可能起播失敗或途中停止，實體歌詞遮擋與穿透穩定性仍待完善。新亞洲翻譯尚未經母語者完整審閱。

---

Client-side music player for Minecraft Bedrock on Windows x64, ported from [MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion) with the original author's support.

### Fixes in 0.20.3

- **Fixed unavailable Workspace entries in the original 0.20.3 packages.** Corrected package version metadata restores Player, HUD editor and other tools. This is a 0.20.3 packaging issue, independent of the Minecraft version. All vanilla and LeviLamina full/update packages have been corrected.
- **Already downloaded 0.20.3?** Download the matching update again, exit Minecraft, and extract into the instance root. Replace the complete `mods/MuoniumPlayerBedrock/` package, including `manifest.json`. Keep your settings; no ModMenuBE update is required.
- The menu may show native component version **0.20.2**. This is expected; the player package and automatic-track-change fix remain at **0.20.3**.
- Fixed noticeable gameplay stutter during automatic song changes. With smart mixing off, visual beat effects no longer start extra track analysis.
- Beat effects and cinematic camera share background profile results; temporary analysis decoders are released after use.
- Install the matching update package. No need to enable mixing/predownload or reset settings.

### Features

- Multiple music sources, search, account playlists and recommendations where supported.
- Progressive playback, smart mixing, loudness normalization, download manager and configurable cache. Next-track predownload and persistent cache are off by default.
- Mini player, island HUD, 2D/3D world lyrics, lyric frame-rate options, font selection, themes and animations; classic HUD editor and settings center.
- Scene acoustics, fixed sound sources, cinematic camera and letterboxing; D3D11/D3D12 composition.
- Listen-together rooms, latency display and client-only voice: microphone/headphone selection, mic gain, hotkeys, proximity audio, block occlusion and current-music broadcast. No Minecraft server plugin is required; the room host must stay online.
- Twelve language choices. English and the registered Traditional/Simplified Chinese, Japanese, Korean, Indonesian and Vietnamese UI catalogs cover HUD settings, downloads and fonts. Fixed the blank Korean language name. Incomplete European translations fall back to English; some specialized dialogs may still show Chinese.
- Includes the LeviLamina loading fix for supported game installations with launcher metadata differences.

### Install and use

1. Choose the **vanilla** package for Minecraft **1.26.45.01 / 1.26.51.01 / 1.26.52.03 / 1.26.60.05**, or the separate **LeviLamina** package for **1.26.60.05 / LeviLamina 26.60.7**. Download links are in the table above. Full includes Java 21; update requires an existing complete installation.
2. Exit Minecraft, extract into the instance root and merge `mods`. Preserve settings, accounts, playlists and caches. Install compatible ModMenuBE and the loader separately.
3. Open **ModMenuBE → MuoniumPlayerBedrock → Workspace → Player / HUD editor**. Workspace requires its V1 API; Configure fallback details are in the [menu guide](https://github.com/XuanDiNa/MuoniumPlayerBedrock/blob/main/docs/modmenube-migration.md). Esc goes back; bind hotkeys in settings.
4. Change language under **HUD editor → Interface and themes → Settings interface → UI language**. Reopen existing pages to apply; music continues. No font-cache deletion is needed. Non-Chinese UI puts YouTube/Spotify/Apple first and defaults fresh profiles to YouTube; saved source preferences are retained.
5. Use **Listen together → Direct room → Room voice** for voice, proximity audio and music broadcast. Deafen stops both receiving and sending. Cross-network rooms need a reachable address or tunnel.

Playback depends on service rights, account access and network availability. Spotify uses cross-source playback matching. YouTube can still fail to start or stop partway through; entity lyric occlusion and tunnel stability need further work. The new Asian translations have not had full native-speaker review.
