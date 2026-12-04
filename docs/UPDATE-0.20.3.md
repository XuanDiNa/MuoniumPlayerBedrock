# 0.20.3

- 修復自動切歌時的遊戲卡頓：智能混音關閉時不再觸發額外節拍分析。
- 節拍、BPM 與運鏡共用背景分析快取，避免逐幀讀檔、重複分析與臨時解碼器累積。
- 原版四版本與 LeviLamina 分別提供完整包及更新包，保留既有設定。

完全退出 Minecraft，依環境解壓對應套件至實例根目錄並合併 mods。
首次安裝使用 full（含 Java 21）；已有完整環境使用 update。ModMenuBE 與載入器需另外安裝。
開啟：ModMenuBE → MuoniumPlayerBedrock → 工作頁 → 播放器／HUD 編輯。
不需開啟智能混音、下一首預下載，也不需重設設定。

Fixed automatic-song-change gameplay stutter, shared background beat-profile caching and temporary decoder cleanup.
Exit Minecraft and extract the matching vanilla or LeviLamina package into the instance root.
Use full for a first install (Java 21 included), or update for an existing complete installation.
Install compatible ModMenuBE and the loader separately. Open Player / HUD editor from the module Workspace.
Existing settings are kept; smart mixing and next-track predownload do not need to be enabled.

Native components remain the accepted 0.20.2 binaries; this is a JVM fix. Playback still depends on service rights,
account access and network availability. Known YouTube, entity-occlusion and tunnel limitations remain.
