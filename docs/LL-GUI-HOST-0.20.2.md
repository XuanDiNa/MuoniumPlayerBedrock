# 0.20.2 LeviLamina 載入相容修正測試包

適用：已安裝 MuoniumPlayerBedrock 0.20.2、Minecraft 1.26.60.05、LeviLamina 26.60.7。

## 問題與修正

舊版把啟動器可能改動的 PE 標記一起算進唯一身分。同一個遊戲版本經不同
安裝或啟動處理，可能只有 GUI／控制台模式及校驗值不同，卻因此被誤拒。
設備本身不會改變檔案雜湊；不同設備常暴露的是安裝／啟動處理留下的檔案差異。

本次玩家兩次日誌均在啟動 Java 前因 `digest-unrecognized` 拒絕載入。
附件可從已支援 B554 映像精確重現：只有 PE Subsystem 從 3 變成 2。
十個區段、61 組入口檢查、48 個函式與三個表格位置全部一致。

此次改為：

1. 原有完整檔案 SHA-256 比對優先，既有身分保持。
2. 原始雜湊不同時，可用已驗證的整檔內容指紋辨識同一份程式。
   計算時只將 PE CheckSum 四個位元組及 Subsystem 兩個位元組歸零。
   Subsystem 仍只允許 GUI 2／控制台 3；其餘整份檔案逐位元組受 SHA-256 約束。
3. 程式碼、資料、匯入目錄、載入器、入口、區段表或其他標頭有任何變化，
   仍不能透過此規則取得授權。原生掛鉤及啟動時的指紋檢查保持。
4. 日誌保留玩家檔案真正的完整 SHA-256，另列辨識到的內容指紋與已驗證參考身分。

因此這類標頭差異不需要逐位玩家補雜湊；不以版本文字或 JSON 報告直接放行。
原生共用驗證涵蓋四個遊戲版本的九種已驗證檔案內容家族，本更新包只提供
本次出問題的 LeviLamina 26.60 DLL。其他載入器重建形式仍保留既有精確支援；
本規則不保證接受尚未驗證的程式碼、載入器或區段佈局差異。

沒有改動遊戲 EXE、RVA、原生結構或掛鉤。版本仍為 0.20.2，以沿用既有 Java 播放器。
GitHub 既有發行包保持原樣。

## 安裝與驗收

1. 完全退出 Minecraft，保留原 DLL 以便回復。
2. 將測試更新包解壓到遊戲實例根目錄，僅替換
   `mods/MuoniumPlayerBedrock/MuoniumPlayerBedrock.dll`。
3. 不需改動 ModMenuBE、manifest、設定、帳號、JAR 或 runtime。
4. 啟動後確認播放器、HUD 編輯可以開啟，並播放一首歌。
5. 此次玩家的日誌應有 `reason=matched` 及
   `LOAD ADMITTED profile=1.26.60.05-LeviLamina-player-gui`。
   其他只差上述標頭欄位的檔案可顯示 `reason=matched-header-variant`，
   並選用已驗證的參考 profile；不同模式仍不能跨用原版／LeviLamina 入口。

離線檢查列於 `VERIFICATION.json`。尚待玩家遊戲內驗收，沒有自動安裝或上傳。
若仍失敗，提供最新的 `MuoniumPlayerBedrock-*.log` 與
`Muonium-host-evidence-*.json`；本次不需要玩家傳送 EXE。

## English

This DLL-only candidate targets MuoniumPlayerBedrock 0.20.2 on Minecraft
1.26.60.05 / LeviLamina 26.60.7. Exact full-file identities remain supported.
Verified content families additionally accept unseen checksum and GUI/console
metadata variants without per-player allowlisting. Only those six PE bytes
are masked in a private hash buffer; every other file byte, including loader
code and import metadata, must match a reviewed full-content fingerprint.
The game file and loaded image are never rewritten. Native hook guards remain.

Exit Minecraft, retain the old DLL for rollback, then extract the update into
the instance root. Verify the player and HUD editor open and a song plays.
Offline verification is recorded separately; in-game acceptance is pending.
The source overlay applies to the published 0.20.2 source archive.
