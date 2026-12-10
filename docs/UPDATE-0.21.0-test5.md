# 0.21.0-test5

## 修正與使用

- 加入已驗證 ModMenuBE 的 D3D12 共存處理，在其介面完成繪製後合成播放器。僅支援本次核對的 DLL；其他版本保留原有備用顯示方式，套件不包含或替換 ModMenuBE。
- 串流播放因資料不足而暫停後，先累積約 3 秒音訊再恢復，減少短時間反覆等待。首次播放仍維持約 1 秒預緩衝；YouTube 官方頁的定位播放維持原有門檻。不能消除音源服務或網路本身的斷流。
- 修正 Windows 媒體控制輔助視窗重建失敗，以及視窗回呼可能被回收的問題。
- 避免尚未連接房間時，因本機玩家識別碼而誤送 Java 伺服器探索封包；直連房間功能保留。
- 保留 test4 的十項快捷鍵專用設定頁與原作全局設定入口。

完全退出遊戲後，把對應 ZIP 解壓到實例根目錄。首次安裝使用 full；已有完整環境使用 update。原版 1.26.45.01／1.26.51.01／1.26.52.03／1.26.60.05 共用 vanilla；LeviLamina Client 26.60.7 使用獨立 levilamina 套件。保留既有設定、帳號、歌單及快取。ModMenuBE 需另外安裝。

本次是可測試候選版，未自動安裝或發布。請確認音樂等待緩衝的頻率、播放器與歌詞是否穩定顯示、Windows 媒體控制及直連房間可用。離線測試不代表已通過 Minecraft 實機驗收。D3D12 支援範圍與測試方法見 [共存說明](D3D12-MODMENUBE-INTEROP.md)。

## Changes and usage

- Adds D3D12 composition after the verified ModMenuBE overlay. Only the exact verified DLL is supported by this profile; other builds keep the existing fallback. ModMenuBE is not bundled or replaced.
- After a sequential stream underruns, gathers about three seconds of audio before resuming to reduce repeated short stalls. Initial prebuffering remains about one second. Official-page YouTube positioning keeps its existing threshold. This cannot remove upstream service or network failures.
- Fixes recreation of the Windows media-control helper window and retains its native callback for the window lifetime.
- Stops Java server-discovery packets when no room transport is connected. Direct rooms remain available.
- Retains test4's ten-binding shortcut page and original global-settings entry.

Exit Minecraft and extract the matching ZIP into the instance root. Use full for a first installation, or update with an existing complete runtime. Vanilla supports the four listed game versions; LeviLamina Client 26.60.7 uses its separate package. Keep settings and account data; install ModMenuBE separately.

This is an uninstalled, unpublished test candidate. Verify buffering, overlay stability, media controls and direct rooms in-game. Offline checks are not gameplay acceptance.
