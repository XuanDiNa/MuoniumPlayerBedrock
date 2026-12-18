Windows x64 的 Minecraft Bedrock 客戶端音樂播放器，移植自 [MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion)。

### 0.21.1 更新

- 同步原版 **2.7.5**，包含 2.7.4 的更新。
- 支援的線上歌曲可邊下載邊播；保留既有音源與 YouTube 的串流恢復處理。
- 改善跨音源歌詞匹配、錄音版本辨識、逐字歌詞選擇與時間軸校驗，避免較差的遲到結果覆蓋已選歌詞。
- 改善 3D 歌詞字形預熱與發光效果，更新系統正文字型和合併圖示，保留開源 Noto、韓文及舊 HUD 編輯器。
- 修正關閉無縫切換時過早截斷曲尾、房間介面點擊穿透播放條，以及與舊房間服務端的預熱相容。
- 更新 Windows 音訊解碼元件，減少與其他 FFmpeg 元件共存時的衝突。
- 保留 Classic／Muonium Next、全局設定、HUD 工作室、純客戶端語音、音樂廣播、快取管理及多語言介面。

### 下載與安裝

**平台：Windows x64。** 請另外安裝相容的 [ModMenuBE](https://github.com/AFAlimru/ModMenuBE) 與載入器。工作頁需要 Workspace V1 API。

| 套件 | 用途 |
| --- | --- |
| [共用更新包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.1/MuoniumPlayerBedrock-0.21.1-update.zip) | 已有完整 0.21.0 普通版或 LeviLamina 環境，只更新播放器；保留原生 DLL、設定和資料 |
| [普通版完整包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.1/MuoniumPlayerBedrock-0.21.1-vanilla-mc26.51-26.52-26.60-full.zip) | Minecraft 1.26.51.01／1.26.52.03／1.26.60.05，含 Java 21 |
| [LeviLamina 完整包](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/download/v0.21.1/MuoniumPlayerBedrock-0.21.1-levilamina-mc26.60-full.zip) | Minecraft 1.26.60.05／LeviLamina Client 26.60.14，含 Java 21 |

完全退出 Minecraft 後解壓至實例根目錄，保留設定、帳號、歌單與快取。完整包依載入器擇一使用；不需更新 Lamium。

### 使用

- **開啟播放器**：ModMenuBE → MuoniumPlayerBedrock → 工作頁。
- **設定與 HUD**：Configure 開啟全局設定；「編輯 HUD」調整歌詞、字型、位置與刷新率。
- **快捷鍵**：全局設定 → 快捷鍵 → 開啟快捷鍵設定，綁定後 Apply；Esc 返回。
- **一起聽與語音**：一起聽 → 直連房間 → 房間語音，選擇麥克風、耳機、增益及距離效果。房主需在線，跨網路需要可達地址或穿透，不需 Minecraft 伺服器插件。
- **快取**：下載管理查看任務；HUD 編輯的臨時檔案／快取選項可調整儲存位置、容量及預下載。

音源受登入、訂閱、版權、地區與網路限制。部分 YouTube 取流問題、實體歌詞遮擋及弱網穿透仍待完善；本次未適配新版 Lamium，相機掛鉤衝突時運鏡仍可能無法啟用。26.45 停止同步更新。

---

Client-side music player for Minecraft Bedrock on Windows x64, ported from [MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion).

### Features and updates

- Upstream **2.7.5**, including the 2.7.4 changes.
- Progressive playback for supported online tracks, with the port's existing streaming and YouTube recovery paths retained.
- Better cross-source lyric matching, recording-version detection, word-timed lyric selection and timeline checks. Slower, weaker results no longer replace a better match.
- Improved 3D lyric glyph/glow preparation, system text fonts and consolidated icons, with public Noto fallbacks, Korean and the Classic HUD editor retained.
- Fixes for clipped track endings with seamless switching disabled, room UI clicks reaching the playback bar, and prefetch with older room servers.
- Updated Windows FFmpeg runtime for better coexistence with other audio components.
- Classic / Muonium Next, global settings, HUD Studio, client-only proximity voice, music broadcast, cache management and multiple UI languages remain available.

### Install and use

1. Install compatible **ModMenuBE** and the loader separately. Workspace requires the Workspace V1 API.
2. Existing complete **0.21.0** installations can use the **common update** above for either loader. New installations use the vanilla full package for **1.26.51.01 / 1.26.52.03 / 1.26.60.05**, or the LeviLamina full package for **1.26.60.05 / Client 26.60.14**. Full includes Java 21.
3. Exit Minecraft, extract to the instance root and preserve settings, accounts, playlists and caches. Lamium does not need to be updated.
4. **ModMenuBE → MuoniumPlayerBedrock → Workspace** opens the player. **Configure** opens global settings; **Edit HUD** adjusts lyrics and HUD, and **Shortcuts** opens key bindings. Apply bindings and use Esc to go back.
5. For voice, open **Listen together → Direct room → Room voice**. Choose input/output devices, gain and distance effects. The host must stay online; cross-network rooms need a reachable address or tunnel. No Minecraft server plugin is required.

Service rights, accounts, region and networking affect playback. Some YouTube stream failures, entity lyric occlusion and weak-network tunneling remain unresolved. New Lamium camera compatibility is not included; cinematic mode may remain unavailable with conflicting camera hooks. Updates no longer target 26.45.
