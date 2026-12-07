# 0.20.3

## 2026-12-07 發布包修正 / Package correction

修復 0.20.3 工作頁提供者未就緒、播放器與 HUD 編輯入口不能使用的問題。
這是套件版本資料錯位，與 Minecraft 遊戲版本無關；原版及 LeviLamina 包均已更正。
已安裝舊 0.20.3 請重新下載對應更新包，完全退出 Minecraft，解壓到實例根目錄，
完整覆蓋 mods/MuoniumPlayerBedrock/，包括 manifest.json；保留既有設定。
無須更新 ModMenuBE。選單顯示原生元件 0.20.2 為正常，整體套件／JVM 仍是 0.20.3。

Corrected the 0.20.3 package metadata that prevented Workspace registration.
All vanilla and LeviLamina packages are corrected; this is independent of the game version.
Download the matching update again, exit Minecraft, and extract into the instance root.
Replace the complete mods/MuoniumPlayerBedrock/ package, including manifest.json; keep settings.
No ModMenuBE update is needed. Native version 0.20.2 is expected; the package/JVM remain 0.20.3.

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
