# MuoniumPlayerBedrock

Windows x64 的 Minecraft Bedrock 客戶端音樂播放器，移植自
[MuoniumPlayer](https://github.com/zihe114514/MuoniumPlayer-multiversion)，
沿用原作 Java 音樂引擎、Skija UI 與歌詞系統。感謝原作者的支持與技術交流。

**[下載 0.21.1](https://github.com/XuanDiNa/MuoniumPlayerBedrock/releases/tag/v0.21.1)** ·
[功能與使用方式](docs/RELEASE-0.21.1.md) · [安裝](docs/INSTALL.md) ·
[建置](BUILDING.md) · [第三方元件](docs/DEPENDENCIES.md)

0.21.1 同步上游 2.7.5，加入 Muonium Next、全局設定與 HUD 工作室；
保留 Classic、原有 HUD 編輯及既有設定。新增邊下載邊播與歌詞匹配校驗，保留 D3D12 畫面重用、
ModMenuBE 設定／快捷鍵入口、串流恢復與 Windows 媒體控制修正。

## 功能

- 多音源搜尋、帳號歌單、推薦、佇列、循環播放、智能混音與音效工作台。
- 全螢幕／逐字歌詞、世界定位 3D 歌詞、刷新率、字型、主題與動畫。
- Classic / Muonium Next、迷你播放器、靈動島、HUD 工作室及既有 HUD 編輯。
- 電影運鏡、黑邊、方塊路線預檢與環境／材質聲學。
- 一起聽房間、純客戶端距離語音、音樂廣播、麥克風增益和拒聽。
- 下載管理、自訂快取資料夾與容量上限、多語言介面和 Windows 媒體控制。

## 安裝

| 環境 | 套件 |
| --- | --- |
| 原版 1.26.51.01 / 1.26.52.03 / 1.26.60.05 | 同一份 vanilla 套件 |
| 1.26.60.05 / LeviLamina Client 26.60.14 | 獨立 levilamina 套件 |

另行安裝相容的 [ModMenuBE](https://github.com/AFAlimru/ModMenuBE) 及載入器。
首次安裝或缺少 Java 21 選 full；已有舊版選對應載入器的 update，可直接升級，無須先下載 0.21.0。完全退出遊戲後解壓至實例根目錄，
保留原有設定、帳號、歌單與快取；原版和 LeviLamina 套件擇一使用。

ModMenuBE → MuoniumPlayerBedrock → 工作頁可開啟播放器與工具；
Configure 開啟全局設定。快捷鍵入口位於全局設定中，十項按鍵預設均未綁定。
工作頁需要 Workspace V1 API。Esc 返回，關頁與失焦不停止已開始的背景工作。

## 使用範圍

音源受平台版權、登入、訂閱及網路限制；Spotify 使用跨音源匹配播放。
YouTube 仍有部分起播／中途停止問題，玩家或生物對歌詞的遮擋與弱網穿透仍待完善。
一起聽及語音不需要 Minecraft 伺服器插件，房主需在線；跨網路需要可達位址或穿透。
新版 Lamium 的運鏡相容仍待適配。新頁面未翻譯的文字使用英文回退。遊戲相容性與離線測試不代表所有設備都已實機驗收。

## English

Client-side music player for Minecraft Bedrock on Windows x64. Version **0.21.1**
uses the upstream **2.7.5** base, with Muonium Next, global settings, HUD Studio,
Classic, 3D lyrics, cinematic camera, scene acoustics, direct rooms, proximity
voice, music broadcast, downloads, configurable cache and multiple UI languages.

Install compatible ModMenuBE and a loader separately. The three supported vanilla
versions share one package; LeviLamina Client 26.60.14 uses a separate package.
Full includes Java 21. Each loader-specific update contains all program files and upgrades older installations directly; it reuses the installed Java 21 runtime. No intermediate 0.21.0 download is needed. Exit the
game before extraction and preserve user data. Configure opens global settings;
Workspace opens the player and tools. See the [release notes](docs/RELEASE-0.21.1.md).

## 授權 / License

主專案採 Apache-2.0。保留上游著作權與 [NOTICE](NOTICE)；第三方元件依各自授權，
見 [LICENSE](LICENSE)、[依賴來源](docs/DEPENDENCIES.md) 及 `licenses/`。
公開套件使用 SIL OFL 1.1 的 Noto 字型。本專案與 Mojang、Microsoft 及各音樂平台無官方隸屬關係。
