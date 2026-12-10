# 0.21.0-test6

## 效能優化

- D3D12 會重用已上傳的播放器畫面。同一張畫面在多個遊戲幀中顯示時，不再因為輪替繪圖命令而重複上傳。
- 分別追蹤繪圖命令與貼圖的 GPU 完成狀態。舊畫面仍在使用時保持不變，新畫面使用已安全釋放的空間。
- 切換播放器介面與較小的歌詞畫面時，重用容量合適的貼圖，減少反覆建立資源。保留原有資源數量上限。
- 不修改畫質、歌詞幀率設定或遊戲掛鉤位址；保留 test5 的 D3D12 共存、音訊緩衝及媒體控制修正。

離線 GPU 測試中，12 張畫面各顯示 6 次，上傳量由 1,572,864 bytes 降至 393,216 bytes；大、小畫面切換測試的貼圖重建由 16 次降至 1 次。這是固定測試場景的結果，不代表遊戲 FPS 提升幅度。首次初始化的資源建立仍會發生。

## 安裝與測試

完全退出 Minecraft 後，將對應 ZIP 解壓至實例根目錄。首次安裝用 full，已有完整環境用 update。原版 1.26.45.01／1.26.51.01／1.26.52.03／1.26.60.05 共用 vanilla；LeviLamina Client 26.60.7 用 levilamina。保留既有設定、帳號、歌單與快取；ModMenuBE 不包含在套件中。

請以原本的畫質與幀率設定播放音樂，切換播放器／遊戲畫面並啟用運鏡，觀察流暢度、歌詞、黑邊與介面是否穩定。Minecraft 實機驗收仍待確認。本次未自動安裝或發布。

## Performance changes

- Reuses an uploaded D3D12 player image across game frames instead of uploading it again as command allocators rotate.
- Tracks command and texture retirement separately. Pending draws retain immutable textures; new pixels only replace retired storage.
- Reuses appropriately sized textures when switching between the full player and smaller lyrics, within the existing resource-count limit.
- Keeps visual quality, lyric frame-rate preferences, game hook addresses, and test5's coexistence/audio/media-control fixes.

In the fixed GPU fixture, 12 images presented six times each transfer 393,216 bytes instead of 1,572,864 bytes. Alternating large/small images allocate one replacement texture instead of 16. These are test-workload results, not measured Minecraft FPS gains. First-use initialization still allocates resources.

Exit Minecraft and extract the matching ZIP to the instance root. Use full for a first installation or update for an existing complete environment. Vanilla covers the four listed versions; LeviLamina Client 26.60.7 uses its separate package. Keep settings and account data; install ModMenuBE separately.

Compare with your existing quality and FPS settings while playing music, opening/closing the player and using cinematic mode. Gameplay acceptance is pending; nothing was installed or published automatically.
