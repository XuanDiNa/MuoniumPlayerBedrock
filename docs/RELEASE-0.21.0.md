Windows x64 的 Minecraft Bedrock 客戶端音樂播放器，移植自 [MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion)，感謝原作者的支持。

### 0.21.0 更新

- 同步上游 **2.7.3**：新增 **Muonium Next 播放器、全局設定面板與 HUD 工作室**，保留 Classic 播放器及原有 HUD 編輯。
- 更新全螢幕歌詞點按跳轉、封面律動、3D 歌詞距離與顯示位置、音效工作台、播放佇列、音源與帳號操作。
- 改善運鏡調度、過渡及電影黑邊；保留方塊路線預檢和玩家輸入即時退出。
- 優化 **D3D12 畫面合成**：重用已上傳畫面及貼圖，減少重複傳輸與資源建立，改善播放器與歌詞的渲染負擔。
- 修正與相容 ModMenuBE 的 D3D12 合成順序。**Configure 開啟原作全局設定**；快捷鍵使用獨立頁面，只保留十項按鍵綁定。
- 串流等待緩衝後先累積約三秒音訊再恢復，減少反覆停播；修正 Windows 媒體控制輔助視窗重建及回呼生命週期。
- 保留一起聽、純客戶端距離語音、音樂廣播、麥克風增益、下載／快取管理和多語言介面。
- 選單、全局設定與播放器版本統一顯示 **0.21.0**；**2.7.3 是上游版本**。

### 下載與安裝

**平台：Windows x64。請另外安裝相容的 [ModMenuBE](https://github.com/AFAlimru/ModMenuBE) 與對應載入器。**

| 適用環境 | 首次安裝（含 Java 21） | 已有完整環境 |
| --- | --- | --- |
| 原版 1.26.45.01／1.26.51.01／1.26.52.03／1.26.60.05 | [原版完整包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.0/MuoniumPlayerBedrock-0.21.0-vanilla-mc26.45-26.51-26.52-26.60-full.zip) | [原版更新包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.0/MuoniumPlayerBedrock-0.21.0-vanilla-mc26.45-26.51-26.52-26.60-update.zip) |
| 1.26.60.05／LeviLamina Client 26.60.7 | [LeviLamina 完整包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.0/MuoniumPlayerBedrock-0.21.0-levilamina-mc26.60-full.zip) | [LeviLamina 更新包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.0/MuoniumPlayerBedrock-0.21.0-levilamina-mc26.60-update.zip) |

1. 完全退出遊戲，依環境選擇一種套件。
2. 解壓到實例根目錄，合併 `mods` 並替換整套模組檔案。**保留原有設定、帳號、歌單和快取。**
3. 開啟 ModMenuBE → MuoniumPlayerBedrock。使用工作頁開啟播放器；Configure 開啟全局設定。工作頁需要 ModMenuBE 提供 Workspace V1 API。

### 怎麼使用

- **新舊播放器**：Classic 側欄可切換至 SPlayer／Muonium Next；新版設定中的「主界面布局」可切回 Classic。
- **HUD 與歌詞**：Configure → 全局設定 → 編輯 HUD，開啟 HUD 工作室。原有 HUD 編輯入口仍可使用；可調整 3D 歌詞、更新幀率、字型、外觀與動畫。
- **快捷鍵**：Configure → 全局設定 → 快捷鍵 → 開啟快捷鍵設定。點選綁定、按下組合鍵，再按 Apply。Esc 返回；取消不保存。十項快捷鍵預設均未綁定。
- **運鏡**：在 HUD 設定開啟電影運鏡，播放音樂並在世界內停止操作，等待設定時間。移動或按鍵會退出運鏡。
- **一起聽與語音**：一起聽 → 直連房間，建立／加入後開啟房間語音。可選麥克風與耳機、調整增益、啟用距離效果或廣播當前音樂；拒聽同時停止收聽和送音。房主需保持在線，跨網路需可達位址或穿透，無需 Minecraft 伺服器插件。
- **下載與快取**：播放器內開啟下載管理；HUD 編輯的臨時檔案／快取選項可設定資料夾、容量上限、預下載下一首及保留快取。後兩項預設關閉。

音源受帳號、訂閱、地區、版權與網路限制；Spotify 使用跨音源匹配播放。YouTube 仍有部分起播或中途停止問題；玩家／生物對歌詞的遮擋與弱網穿透穩定性仍待完善。既有語言保留，這次新增頁面未翻譯的部分使用英文回退。

---

Client-side music player for Minecraft Bedrock on Windows x64, ported from [MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion) with the original author's support.

### What's new in 0.21.0

- Updates the upstream base to **2.7.3**, adding **Muonium Next, global settings and HUD Studio**, while retaining Classic and the existing HUD editor.
- Updates full-screen lyric seeking, cover animation, 3D lyric placement and distance, the effects workbench, queues, music sources and account actions.
- Improves cinematic scheduling, transitions and letterboxing, retaining block-path checks and immediate response to player input.
- Reduces **D3D12 rendering overhead** by reusing uploaded images and textures. Fixes composition ordering with the verified ModMenuBE integration.
- Configure opens the original global settings; the dedicated Shortcuts page contains only ten key bindings.
- Buffers about three seconds before resuming an underrun stream. Fixes recreation and callback lifetime of the Windows media-control helper.
- Retains listen-together rooms, client-only proximity voice, music broadcasting, microphone gain, download/cache management and multiple UI languages.
- Shows **0.21.0** consistently throughout the port; **2.7.3 identifies the upstream base**.

### Install and use

1. Use the **vanilla** package for Minecraft **1.26.45.01 / 1.26.51.01 / 1.26.52.03 / 1.26.60.05**, or the separate **LeviLamina** package for **1.26.60.05 / Client 26.60.7**. Download links are in the table above. Full includes Java 21; update requires an existing complete installation.
2. Exit Minecraft and extract to the instance root. Replace the complete mod package while preserving settings, accounts, playlists and caches. Install compatible ModMenuBE and the loader separately.
3. Open **ModMenuBE → MuoniumPlayerBedrock**. Workspace opens the player and tools; Configure opens global settings. Workspace requires the Workspace V1 API.
4. Use **Global settings → Edit HUD** for HUD Studio, and **Global settings → Shortcuts → Open shortcut settings** to bind keys, then Apply. Esc goes back. All ten shortcuts are unbound by default.
5. Switch between Muonium Next and Classic through the player layout setting. Enable cinematic mode in HUD settings, play music and stop interacting for the configured idle time.
6. Use **Listen together → Direct room → Room voice** for voice, proximity audio and music broadcasting. The host must remain online; cross-network rooms need a reachable address or tunnel. No Minecraft server plugin is required.

Playback depends on service rights, accounts, subscriptions, region and networking. Spotify uses cross-source matching. Some YouTube startup/mid-track failures, entity lyric occlusion and weak-network tunneling remain unresolved. Newly added UI text falls back to English where a translation is unavailable.
