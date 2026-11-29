"""Build the reviewed initial UI catalogs, with English fallback for later packs.

Only static project UI text is present. This generator performs no network calls
and never reads accounts, cookies, music libraries or user configuration.
"""
import json
import os
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'jvm/src/main/resources/muonium/lang'
ENGLISH='''返回	Back
选一个平台后即可直接搜索与播放该平台的曲目	Choose a source to search and play its tracks
音乐来源	Music sources
点按任一格即切换；官方源、聚合源与自定义脚本源各自独立	Select a source; official services, aggregators and custom scripts are independent
选择音源	Choose a source
选择音源 · 中国平台可能有地区或账号限制	Choose a source · Chinese services may have region or account restrictions
GD音乐台来源由 music-api.gdstudio.xyz 提供，请遵循上游服务的使用要求	GD sources are provided by music-api.gdstudio.xyz; follow the service's terms
点	B
GD音乐台	GD Music
自定义音源	Custom sources
YouTube · 网络代理	YouTube · Network proxy
仅影响 YouTube 搜索、取流、音频下载与封面下载	Applies to YouTube search, streams, audio and artwork downloads
HTTP 代理	HTTP proxy
代理地址	Proxy address
YouTube · 登录	YouTube · Sign in
浏览器登录后同步账号资料与私人歌单	Sign in with your browser to sync your account and private playlists
Google 登录态仅存于专用资料；退出登录会清除	Google sign-in is stored in the dedicated browser profile and removed when you sign out
粘贴 Cookie	Paste cookies
取消浏览器登录	Cancel browser sign-in
使用浏览器登录 YouTube Music	Sign in to YouTube Music with your browser
从已登录 music.youtube.com 的浏览器复制整串 Cookie	Copy the complete Cookie header from a browser signed in to music.youtube.com
填入剪贴板	Paste from clipboard
剪贴板是空的	The clipboard is empty
已填入剪贴板内容，再点「验证并登录」	Pasted. Select Verify and sign in to continue
浏览器登录中…	Signing in with browser…
正在验证…	Verifying…
验证并登录	Verify and sign in
退出登录	Sign out
现在本来就是未登录状态	You are already signed out
请先粘贴 Cookie	Paste cookies first
正在验证 Cookie…	Verifying cookies…
Cookie 登录失败：	Cookie sign-in failed: 
已登录：	Signed in: 
Spotify · 登录	Spotify · Sign in
自备 Client ID · 播放始终由跨平台换源匹配	Your own Client ID is required · Playback uses matching tracks from other sources
粘贴你的 Spotify Client ID（约 32 位字母数字）	Paste your Spotify Client ID (about 32 letters and digits)
developer.spotify.com/dashboard 建应用：勾选 Web API，Redirect URI 填 	Create an app at developer.spotify.com/dashboard, select Web API and set Redirect URI to 
粘贴 Client ID 并保存，再点「打开浏览器授权」（应用所有者需要 Premium）	Save your Client ID, then open browser authorization (the app owner needs Premium)
点播由换源在网易云 / QQ / 酷狗等平台找同名同歌手版本；侧栏「设备控制」	Playback matches the title and artist on other services. Device controls in the sidebar
可接管你的 Spotify 播放（Premium 账号）	can control Spotify playback for Premium accounts
保存 Client ID	Save Client ID
等待授权…	Waiting for authorization…
打开浏览器授权	Authorize in browser
请先粘贴 Client ID	Paste a Client ID first
已保存 Client ID，现在可以打开浏览器授权	Client ID saved. You can now authorize in your browser
Client ID 形状不对：应是一串约 32 位的字母数字（在开发者后台的应用页里）	Invalid Client ID: use the approximately 32-character ID from your Spotify app dashboard
先粘贴并保存 Client ID，再打开授权	Paste and save a Client ID before authorizing
浏览器已打开：登录 Spotify 并点同意授权，完成后自动回到游戏	Browser opened. Sign in to Spotify and approve access to return to the game
浏览器打不开：授权链接已复制到剪贴板，手动粘贴到浏览器打开即可	Could not open the browser. The authorization link was copied to your clipboard
起不了回调服务（端口 	Could not start the callback service (port 
 被占用？）：	 may be in use): 
等待浏览器授权…完成后自动回到游戏（五分钟内有效）	Waiting for browser authorization… Return to the game when done (expires in five minutes)
已收到授权回调，正在换取 token…	Authorization received. Exchanging the token…
授权失败：	Authorization failed: 
启用 YouTube 代理	Enable YouTube proxy
网易云、QQ、酷狗、Bilibili 与更新检查保持直连	NetEase, QQ, Kugou, Bilibili and update checks still connect directly
请先保存一个有效的 host:port 代理地址	Save a valid host:port proxy address first
保存并启用	Save and enable
代理地址无效，请使用 host:port（支持 http:// 前缀）	Invalid proxy address. Use host:port (an http:// prefix is supported)
关闭并清空	Disable and clear
格式：host:port，例如 127.0.0.1:7890；暂不支持 SOCKS 与代理认证	Use host:port, e.g. 127.0.0.1:7890. SOCKS and proxy authentication are not supported
灰色歌曲解灰	Find unavailable tracks
官方没流时按曲名匹配	Match by title when the original stream is unavailable
跨平台自动换源	Automatic source matching
解灰仍失败时换平台匹配	Try another platform if the original source is still unavailable
GD音乐台 · 在线聚合	GD Music · Aggregated sources
选一个平台作为独立内容源；再点当前平台即可关闭	Choose a platform as an independent source; select it again to disable
额度剩余 	Requests remaining: 
/50 · 由 music-api.gdstudio.xyz 提供	/50 · Provided by music-api.gdstudio.xyz
使用中	Active
选用	Select
已切换到「	Switched to “
」内容源	” source
已关闭 GD音乐台 内容源	GD Music source disabled
自定义音源 · LX Music 脚本	Custom sources · LX Music scripts
导入 .js 脚本由它来解析播放链接；与上游一致，同时只启用一个	Import a .js script to resolve streams. Only one script can be active at a time
已导入的脚本	Imported scripts
已导入的脚本（	Imported scripts (
还没有脚本。点下方「从网址导入」填一个下载链接、挑一个 .js 文件，或复制正文 / 链接后从剪贴板导入。	No scripts yet. Import a download URL, choose a .js file, or paste script text or a URL from the clipboard
运行状态	Runtime status
脚本权限	Script permissions
允许脚本提供搜索 / 歌词 / 封面	Allow scripts to provide search, lyrics and artwork
允许脚本弹出作者的更新提示	Allow script authors' update notices
脚本在本机执行、能发任意网络请求（已断掉它访问 Java 类的路）：只导入你信得过的来源	Scripts run locally and can make network requests. Java class access is blocked. Import only sources you trust
从文件导入	Import from file
从剪贴板导入	Import from clipboard
从网址导入	Import from URL
重新加载	Reload
输入或粘贴脚本的下载链接 https://…	Enter or paste the script download URL: https://…
取消	Cancel
导入	Import
粘贴脚本作者给出的 http(s) 下载链接，回车或点「导入」	Paste the author's http(s) download URL, then press Enter or select Import
先填一个脚本的下载链接	Enter a script download URL first
这不像一个链接：要以 http:// 或 https:// 开头	The URL must begin with http:// or https://
正在处理上一次导入，稍等一下再试	An import is already running. Try again when it finishes
未导入 · 支持 LX Music 的 .js 自定义源脚本	No scripts imported · Supports LX Music .js source scripts
已导入 	Imported 
 个脚本 · 当前未启用	 scripts · None active
已启用 · 	Enabled · 
正在加载	Loading
未命名脚本	Untitled script
头注释里没写版本与作者	No version or author in the script header
未启用脚本，播放走内置解析链路	No script enabled; using the built-in resolver
正在准备脚本转译器	Preparing the script transpiler
转译器	Transpiler
已选中脚本，等待加载	Script selected; waiting to load
已就绪 · 可解析 	Ready · Resolves 
 · 已转译为 ES5	 · Transpiled to ES5
正在转译并执行脚本…	Transpiling and running script…
加载失败：	Loading failed: 
已停止	Stopped
导入的脚本排在内置解析链路之前；它取不到链接时会自动回退	Imported scripts run before the built-in resolver; resolution failures fall back automatically
已登录 · 	Signed in · 
未登录 · 搜索、播放与推荐可用，登录后管理歌单	Signed out · Search, playback and recommendations available; sign in to manage playlists
无需登录 · 搜索并播放 YouTube 音频	Search and play YouTube audio; some content may require sign-in
未登录 · 可搜索播放，扫码后解锁歌词与收藏夹	Signed out · Search and playback available; scan to unlock lyrics and favorites
完整版仅支持 Windows · 本平台可搜索与试听	Full playback requires Windows · Search and previews available
仅试听 · 后端未就绪时会自动重试	Previews only · The backend will retry automatically
正在连接 · 后端就绪后可播放完整版	Connecting · Full playback is available when the backend is ready
已登录 · 凭据在本机签名后端	Signed in · Credentials are stored in the local signing backend
未登录 · 可试听；导入 Cookie 后播放完整版	Signed out · Previews available; import cookies for full playback
未登录 · 已配置，开浏览器授权后可浏览本人歌单	Signed out · Configured; authorize in your browser to view your playlists
未登录 · 元数据源，搜索无需登录，登录需自备 Client ID	Signed out · Metadata source; search is public, sign-in requires your own Client ID
已登录 · 本人歌单与逐词歌词已解锁	Signed in · Personal playlists and word-synced lyrics available
cookies 已导入 · 待验证或已过期，重新导入即可	Cookies imported · Unverified or expired; import again to refresh
未登录 · 搜索无需登录，cookies 换来本人歌单与逐词歌词	Signed out · Search is public; cookies enable playlists and word-synced lyrics
未登录 · 可搜索与播放，会员曲目需登录	Signed out · Search and playback available; subscription tracks require sign-in
未选用 · 选一个平台后作为独立内容源	Inactive · Choose a platform as an independent source
当前平台：	Current platform: 
 · 额度剩余 	 · Requests remaining: 
已选平台：	Selected platform: 
 · 点击切回	 · Select to switch back
此平台主要面向中国大陆；部分歌曲可能受地区、账号或订阅限制。	This service mainly targets mainland China. Some tracks may require an eligible region, account or subscription.
Spotify 提供搜索与歌单；播放通过其他音源匹配，可能找不到对应曲目。	Spotify provides search and playlists. Playback matches other sources; some tracks may have no match.
完整播放取决于账号、订阅及可用播放引擎；部分内容可能仅提供试听。	Full playback depends on your account, subscription and available playback engine. Some content may be preview-only.
可用性取决于当地网络与 YouTube 服务；部分歌曲可能需要登录。	Availability depends on your network and YouTube. Some tracks may require sign-in.
界面语言	UI language
跟随系统或手动选择。重新打开界面后生效，不停止音乐；缺少翻译时回退英语。	Follow the system or choose a language. Reopen menus to apply without stopping music. Missing translations use English.
界面与主题	Interface and themes
设置界面	Settings interface
音乐 HUD 设置	Music HUD settings
Muonium 设置中心	Muonium settings
打开界面	Open interfaces
播放器工具	Player tools
打开播放器	Open player
HUD 编辑	HUD editor
预设管理	Preset manager
迷你播放器	Mini player
岛内搜索	Island search
设置页主题	Settings theme
设置页外观	Settings appearance
设置页主色	Settings accent
设置页动画	Settings animations
设置界面样式	Settings layout
设置界面动画	Settings motion
旧版浮动面板	Classic floating panel
新版设置中心	Modern settings center
原版动画	Original motion
新版分层动画	Layered motion
减少动态	Reduced motion
主题皮肤、频谱、真玻璃和播放器来源	Themes, spectrum, glass and music sources
音乐频谱	Music spectrum
外部播放器	External player
窗口与缩放	Window and scale
动画	Animation
配色	Colors
真玻璃材质	Glass appearance
信息栏与封面	Track info and artwork
摆放	Position
封面与标签	Artwork and tags
模板预设	Presets
模板管理	Manage presets
导入与恢复	Import and restore
临时文件	Temporary files
临时播放文件	Temporary playback files
语音与音乐广播	Voice and music broadcast
房间语音	Room voice
运镜	Cinematic camera
卡点运镜	Beat-synced camera
基本设置	General
衔接手法	Transition style
人声分离模型	Vocal separation models
切出游戏时	When the game loses focus
启用	Enable
关闭	Off
开启	On
搜索	Search
搜索设置	Search settings
搜索设置项…	Search settings…
实时预览 · 自动保存 · 拖动标题栏可移动	Live preview · Saved automatically · Drag the title bar to move
恢复默认	Reset to defaults
恢复默认设置？	Reset settings?
执行	Run
自动	Automatic
无上限	Unlimited
网易云	NetEase Cloud Music
QQ音乐	QQ Music
酷狗音乐	Kugou Music
酷我音乐	Kuwo Music
咪咕音乐	Migu Music
哔哩哔哩	Bilibili
汽水音乐	Qishui Music
波点音乐	Bodian Music
系统播放器	System player
本地音乐	Local music
音乐缓存	Music cache
正在读取缓存…	Reading cache…
位置：	Location: 
选择存储文件夹	Choose storage folder
打开文件夹	Open folder
恢复默认位置	Use default location
已切换默认位置；旧文件留在原处	Default location selected; existing files stay in their previous folder
切换位置不搬移或删除旧文件；默认不保留音乐。完整曲目才会保存。	Changing folders does not move or delete files. Music retention is off by default; only complete tracks are kept.
容量上限（GiB，0 为不限）· 默认 1 GiB · 单曲最多 512 MiB	Capacity (GiB, 0 = unlimited) · Default 1 GiB · Up to 512 MiB per track
保存后超额时优先删除最久未使用的完整缓存；正在读取的曲目会跳过。	Over capacity, the least recently used complete tracks are removed first. Tracks in use are skipped.
例如 2.75；0 不限	E.g. 2.75; 0 = unlimited
保存容量	Save capacity
刷新列表	Refresh list
删除	Delete
已删除一首缓存	Cached track deleted
缓存已不存在	Cached track no longer exists
此位置还没有完整曲目缓存；可在临时文件页启用保留音乐缓存。	No complete tracks here. Enable Keep music cache under Temporary files to retain tracks.
旧版无标题的记录显示音频编号；正在播放的临时文件不会被删除。	Older entries without titles show their audio ID. Temporary files currently playing are not deleted.
正在处理…	Working…
操作失败：	Operation failed: 
 首 / 	 tracks / 
已读取缓存	Cache loaded
容量已保存	Capacity saved
已切换位置；旧文件留在原处	Storage folder changed; existing files stay in their previous folder
已打开缓存文件夹	Cache folder opened
麦克风	Microphone
耳机	Headphones
麦克风增益	Microphone gain
拒听	Deafen
静音	Mute
距离语音	Proximity voice
广播当前音乐	Broadcast current music
连接代理	Connection proxy
保存	Save
登录	Sign in
未登录	Signed out
已登录	Signed in
播放	Play
暂停	Pause
上一首	Previous track
下一首	Next track
播放列表	Queue
歌单	Playlists
推荐	Recommendations
我的音乐	My music
最近播放	Recently played
喜欢的音乐	Liked tracks
账号管理	Accounts
一起听	Listen together
音效	Audio effects
首页	Home
设置	Settings
搜索音乐	Search music
搜索歌曲、歌手、专辑	Search tracks, artists and albums
歌曲	Tracks
歌手	Artists
专辑	Albums
歌词	Lyrics
音质	Quality
无损	Lossless
标准	Standard
流畅	Low bandwidth
高清	High
极致	Maximum
打开播放器 / Player	Open player
HUD 编辑 / Edit HUD	HUD editor
预设管理 / Presets	Presets
迷你播放器 / Mini player	Mini player
岛内搜索 / Island search	Island search
岛内搜索（设置中已关闭）	Island search (disabled in settings)
普通设置 / Settings	Settings
关闭 / Close	Close
返回播放器 / Back	Back to player
播放器工具 / Player tools	Player tools
系统默认	System default
无法列出音频设备	Could not list audio devices
装置不可用（请重新选择）	Device unavailable (select another device)
房间语音已关闭	Room voice is off
已拒听 · 麦克风及音乐送出已暂停	Deafened · Microphone and music transmission paused
距离模式已暂停：进入同一世界后点击重新启用	Proximity mode paused: re-enable it after joining the same world
房主版本不支持距离语音，请升级房主	The host does not support proximity voice; update the host
等待支持语音的一起听房间	Waiting for a voice-enabled listening room
已连接	Connected
 · 麦克风开启	 · Microphone on
 · 麦克风关闭	 · Microphone off
 · 音乐广播开启	 · Music broadcast on
语音设备或编解码器不可用，请检查设备后重新开启	Voice device or codec unavailable. Check your devices and enable voice again
房间语音已停止，请重新开启	Room voice stopped. Enable it again to reconnect
整体缩放	Overall scale
歌曲信息	Track information
播放歌曲后实时展示	Updates while music is playing
输入 HEX	Enter HEX
预览设置页外观；不改变播放器主题	Preview settings appearance without changing the player theme
歌词、灵动岛与封面的外观会恢复为默认值。	Lyrics, island and artwork appearance will return to their defaults.
HUD 的位置与缩放不受影响。	HUD positions and scale are preserved.
 · 快捷调整	 · Quick adjustments
没有匹配的设置	No matching settings
设置中心的主题、主色与动画；不改变歌曲和游戏 HUD 配色	Settings themes, accent and animations; music and game HUD colors are preserved
纯客户端 · 加入一起听直连／公网房间 · 无需服务器插件	Client-side · Join a direct/public listening room · No server plugin required
仅点击后打开；不会自动播放、登录或下载	Opens only when selected; does not automatically play, sign in or download
仅本机画面的闲置自动镜头；任何输入恢复玩家视角	Local idle camera; player input restores your view
存下与分享整套外观和音效，按分面套用并随时撤销	Save and share appearance and audio presets; apply selected sections and undo changes
清理不再使用的临时播放文件	Clean up temporary playback files that are no longer used
左上角信息卡的摆放和封面	Position and artwork of the upper-left information card
地区／账号限制	Region/account limits
频谱总开关；隐藏时停止采样，不影响播放。	Enable the spectrum. Hiding it stops sampling without affecting playback.
游戏内显示	Show in game
游戏画面底部显示频谱。	Show the spectrum at the bottom of the game view.
频谱风格	Spectrum style
底部全宽：半透明渐变柱合并为一次路径绘制；两侧留空：保留快捷栏中央空间。仅影响游戏内显示。	Full width combines translucent gradient bars into one path. Side gaps leave the hotbar center clear. Applies only to the game HUD.
两侧留空	Leave center clear
底部全宽	Full width
全宽频谱柱数	Full-width spectrum bars
游戏内全宽样式支持 64–192 根常用档；选择「自定义」后可用滑块在 48–256 根间细调。高密度仍合并为单个路径批次，低分辨率下会自动限制密度以保留清晰间距。	Choose 64–192 bars or Custom for 48–256 bars. Bars share one path batch; low resolutions limit density to keep gaps visible.
自定义柱数；在上方选择「自定义」时显示，拖动后立即预览、松开后保存。	Custom bar count. Choose Custom above to show the slider. Drag to preview and release to save.
播放器内显示	Show in player
在控制栏和全屏歌词播放器底部显示频谱，随界面进出场，并跟随当前主题或封面配色。	Show a spectrum in the controls and fullscreen lyrics player, following the interface transitions, theme and artwork colors.
全屏播放器频谱	Fullscreen player spectrum
底部全宽：铺满播放器底边并使用更多频谱线；两侧铺开：沿用双侧线条，但在全屏页自适应铺满，不留快捷栏式空隙。	Full width fills the player bottom with more bars. Spread sides keeps the dual-sided pattern without a hotbar gap in fullscreen.
两侧铺开	Spread sides
控制频谱透明度；低值适合游戏内常驻。	Spectrum opacity. Lower values work well for a persistent game HUD.
仅调整频谱高度，不改变播放器或通知的尺寸。	Changes spectrum height without resizing the player or notifications.
保留旧版浮动面板，另有新版居中设置中心。选择即保存，下次打开编辑界面生效，不重启游戏、不停止歌曲。新版为 Bedrock 适配界面，并非运行 Java 版 MuoniumConfig。	Choose the classic floating panel or modern centered settings. Saved immediately and applied when the editor reopens; music continues. The modern layout is the Bedrock implementation.
原版 / 新版分层 / 减少动态。与界面样式独立，下次打开编辑界面生效；原有播放器动画速度设置继续保留。	Original, layered or reduced motion. Independent of layout; applies when the editor reopens. Existing player animation speed settings are preserved.
外部播放器时间轴的补偿；仅系统镜像生效。未调整前保留原作自动校准。	Timeline compensation for system mirroring only. Automatic calibration remains active until manually adjusted.
外部播放器暂停上报时允许外推的窗口；仅系统镜像生效。	How long to extrapolate when the external player stops reporting. System mirroring only.
恢复自动时间轴校准	Restore automatic timeline calibration
清除手动延迟和外推窗口，按外部播放器类型自动处理；不改变音量、队列或歌词设置。	Clear manual delay and extrapolation limits and calibrate for the external player. Volume, queue and lyrics settings are preserved.
播放态来源	Playback state source
内置播放器	Built-in player
系统播放器镜像	System player mirroring
只播本模组自己队列里的歌。	Play tracks from this module's queue.
跟随 Windows 正在播的外部播放器，需要 Windows 10/11 与一个支持系统媒体控制的播放器。	Follow an external player on Windows 10/11 that supports system media controls.
系统媒体状态	System media status
当前镜像取数链路的状态；异常时这里会写明原因（缺编译器 / 播放器没注册会话 / 助手反复退出）。	Current mirroring status. Errors identify missing compilers, unregistered media sessions or helpers that keep exiting.
窗口自适应缩放	Scale with window size
播放器按真实窗口大小显示，不受游戏 GUI 缩放档位影响。	Size the player using the physical window size, independently of game GUI scale.
播放器面板	Player panel
桌面歌词	Desktop lyrics
屏幕下方那张歌词卡片改用真背景。	Use the captured game background for the lower lyrics card.
HUD 设置界面	HUD settings panel
实时背景采集	Live background capture
背景采集分辨率	Background capture resolution
折射背景的柔化强度，默认 0.75；0 为清晰透镜，不是关闭折射。	Background softening. Default 0.75; zero produces a clear lens and does not disable refraction.
透镜边缘的方向性亮暗强度；推到 0 仍保留真实折射，不叠加白框。	Directional lens-edge lighting. Zero keeps refraction without adding a white border.
自定义	Custom
关闭界面	Close
搜索并播放 YouTube 音频；部分内容可能需要登录	Search and play YouTube audio; some content may require sign-in
''' 

# The shared navigation and source notices have native translations in every
# initial pack. Less common controls intentionally use the English fallback.
# Order: zh-TW, ja-JP, ko-KR, de-DE, fr-FR, es-ES, pt-BR, ru-RU, id-ID, vi-VN.
REGIONAL={
 '关闭界面':['關閉','閉じる','닫기','Schließen','Fermer','Cerrar','Fechar','Закрыть','Tutup','Đóng'],
 '音乐 HUD 设置':['音樂 HUD 設定','音楽 HUD 設定','음악 HUD 설정','Musik-HUD-Einstellungen','Paramètres du HUD musical','Ajustes del HUD musical','Configurações do HUD musical','Настройки музыкального HUD','Pengaturan HUD musik','Cài đặt HUD nhạc'],
 'Muonium 设置中心':['Muonium 設定中心','Muonium 設定','Muonium 설정','Muonium-Einstellungen','Paramètres Muonium','Ajustes de Muonium','Configurações do Muonium','Настройки Muonium','Pengaturan Muonium','Cài đặt Muonium'],
 '播放器工具':['播放器工具','プレーヤーツール','플레이어 도구','Player-Werkzeuge','Outils du lecteur','Herramientas del reproductor','Ferramentas do player','Инструменты плеера','Alat pemutar','Công cụ trình phát'],
 '打开界面':['開啟介面','画面を開く','화면 열기','Oberflächen öffnen','Ouvrir les interfaces','Abrir interfaces','Abrir interfaces','Открыть интерфейсы','Buka antarmuka','Mở giao diện'],
 '迷你播放器':['迷你播放器','ミニプレーヤー','미니 플레이어','Miniplayer','Mini-lecteur','Minirreproductor','Miniplayer','Мини-плеер','Pemutar mini','Trình phát thu nhỏ'],
 '岛内搜索':['島內搜尋','アイランド内検索','아일랜드 검색','Inselsuche','Recherche dans l’îlot','Buscar en la isla','Busca na ilha','Поиск в островке','Pencarian pulau','Tìm kiếm trong đảo'],
 '设置页主题':['設定頁主題','設定画面のテーマ','설정 테마','Einstellungsdesign','Thème des paramètres','Tema de ajustes','Tema das configurações','Тема настроек','Tema pengaturan','Chủ đề cài đặt'],
 '设置界面样式':['設定介面樣式','設定画面のレイアウト','설정 레이아웃','Einstellungslayout','Disposition des paramètres','Diseño de ajustes','Layout das configurações','Макет настроек','Tata letak pengaturan','Bố cục cài đặt'],
 '设置界面动画':['設定介面動畫','設定画面の動き','설정 화면 동작','Einstellungsanimation','Animations des paramètres','Animaciones de ajustes','Animações das configurações','Анимация настроек','Animasi pengaturan','Hiệu ứng cài đặt'],
 '音乐频谱':['音樂頻譜','音楽スペクトラム','음악 스펙트럼','Musikspektrum','Spectre musical','Espectro musical','Espectro musical','Музыкальный спектр','Spektrum musik','Phổ nhạc'],
 '外部播放器':['外部播放器','外部プレーヤー','외부 플레이어','Externer Player','Lecteur externe','Reproductor externo','Player externo','Внешний плеер','Pemutar eksternal','Trình phát bên ngoài'],
 '窗口与缩放':['視窗與縮放','ウィンドウと拡大率','창 및 배율','Fenster und Skalierung','Fenêtre et échelle','Ventana y escala','Janela e escala','Окно и масштаб','Jendela dan skala','Cửa sổ và tỷ lệ'],
 '动画':['動畫','アニメーション','애니메이션','Animation','Animation','Animación','Animação','Анимация','Animasi','Hiệu ứng chuyển động'],
 '配色':['配色','配色','색상','Farben','Couleurs','Colores','Cores','Цвета','Warna','Màu sắc'],
 '信息栏与封面':['資訊欄與封面','曲情報とアートワーク','곡 정보 및 앨범 이미지','Titelinfo und Cover','Infos et pochette','Información y portada','Informações e capa','Информация и обложка','Info lagu dan sampul','Thông tin bài hát và ảnh bìa'],
 '临时文件':['暫存檔案','一時ファイル','임시 파일','Temporäre Dateien','Fichiers temporaires','Archivos temporales','Arquivos temporários','Временные файлы','Berkas sementara','Tệp tạm'],
 '语音与音乐广播':['語音與音樂廣播','音声と音楽の配信','음성 및 음악 방송','Sprache und Musikübertragung','Voix et diffusion musicale','Voz y emisión musical','Voz e transmissão musical','Голос и трансляция музыки','Suara dan siaran musik','Thoại và phát nhạc'],
 '运镜':['運鏡','シネマカメラ','시네마틱 카메라','Kameraführung','Caméra cinématique','Cámara cinematográfica','Câmera cinematográfica','Кинематографическая камера','Kamera sinematik','Máy quay điện ảnh'],
 '恢复默认':['恢復預設','初期設定に戻す','기본값 복원','Standard wiederherstellen','Rétablir les valeurs par défaut','Restablecer valores','Restaurar padrões','Сбросить настройки','Pulihkan bawaan','Khôi phục mặc định'],
 '删除':['刪除','削除','삭제','Löschen','Supprimer','Eliminar','Excluir','Удалить','Hapus','Xóa'],
 '打开文件夹':['開啟資料夾','フォルダーを開く','폴더 열기','Ordner öffnen','Ouvrir le dossier','Abrir carpeta','Abrir pasta','Открыть папку','Buka folder','Mở thư mục'],
 '选择存储文件夹':['選擇儲存資料夾','保存先フォルダーを選択','저장 폴더 선택','Speicherordner wählen','Choisir le dossier','Elegir carpeta de almacenamiento','Escolher pasta de armazenamento','Выбрать папку хранения','Pilih folder penyimpanan','Chọn thư mục lưu trữ'],
 '刷新列表':['重新整理清單','一覧を更新','목록 새로 고침','Liste aktualisieren','Actualiser la liste','Actualizar lista','Atualizar lista','Обновить список','Segarkan daftar','Làm mới danh sách'],
 '保存容量':['儲存容量','容量を保存','용량 저장','Kapazität speichern','Enregistrer la capacité','Guardar capacidad','Salvar capacidade','Сохранить объём','Simpan kapasitas','Lưu dung lượng'],
 '麦克风增益':['麥克風增益','マイクゲイン','마이크 게인','Mikrofonverstärkung','Gain du microphone','Ganancia del micrófono','Ganho do microfone','Усиление микрофона','Penguatan mikrofon','Độ khuếch đại micrô'],
 '广播当前音乐':['廣播目前音樂','再生中の音楽を配信','현재 음악 방송','Aktuelle Musik übertragen','Diffuser la musique actuelle','Emitir música actual','Transmitir música atual','Транслировать текущую музыку','Siarkan musik saat ini','Phát sóng nhạc hiện tại'],
 '地区／账号限制':['地區／帳號限制','地域・アカウント制限','지역/계정 제한','Region/Konto eingeschränkt','Limites région/compte','Límites de región/cuenta','Limites de região/conta','Ограничения региона/аккаунта','Batas wilayah/akun','Giới hạn khu vực/tài khoản'],
 '返回':['返回','戻る','뒤로','Zurück','Retour','Volver','Voltar','Назад','Kembali','Quay lại'],
 '界面语言':['介面語言','表示言語','인터페이스 언어','Sprache','Langue','Idioma','Idioma','Язык интерфейса','Bahasa antarmuka','Ngôn ngữ giao diện'],
 '界面与主题':['介面與主題','表示とテーマ','인터페이스 및 테마','Oberfläche und Designs','Interface et thèmes','Interfaz y temas','Interface e temas','Интерфейс и темы','Antarmuka dan tema','Giao diện và chủ đề'],
 '设置界面':['設定介面','設定画面','설정 화면','Einstellungsoberfläche','Interface des paramètres','Interfaz de ajustes','Interface de configurações','Интерфейс настроек','Tampilan pengaturan','Giao diện cài đặt'],
 '音乐来源':['音樂來源','音楽ソース','음악 소스','Musikquellen','Sources musicales','Fuentes de música','Fontes de música','Источники музыки','Sumber musik','Nguồn nhạc'],
 '选择音源':['選擇音源','音楽ソースを選択','음악 소스 선택','Musikquelle wählen','Choisir une source','Elegir fuente','Escolher fonte','Выбрать источник','Pilih sumber','Chọn nguồn nhạc'],
 '选择音源 · 中国平台可能有地区或账号限制':['選擇音源 · 中國平台可能有地區或帳號限制','音楽ソース · 中国のサービスには地域やアカウントの制限があります','음악 소스 · 중국 서비스에는 지역 또는 계정 제한이 있을 수 있습니다','Musikquelle · Chinesische Dienste können regional oder kontobedingt eingeschränkt sein','Source · Les services chinois peuvent limiter les régions ou les comptes','Fuente · Los servicios chinos pueden tener restricciones de región o cuenta','Fonte · Serviços chineses podem ter restrições de região ou conta','Источник · Китайские сервисы могут иметь ограничения региона или аккаунта','Sumber · Layanan Tiongkok mungkin membatasi wilayah atau akun','Nguồn nhạc · Dịch vụ Trung Quốc có thể giới hạn khu vực hoặc tài khoản'],
 '此平台主要面向中国大陆；部分歌曲可能受地区、账号或订阅限制。':['此平台主要面向中國大陸；部分歌曲可能受地區、帳號或訂閱限制。','主に中国本土向けのサービスです。一部の曲には地域、アカウント、契約の制限があります。','주로 중국 본토를 대상으로 하는 서비스입니다. 일부 곡은 지역, 계정 또는 구독에 따라 제한될 수 있습니다.','Dieser Dienst richtet sich vor allem an Festlandchina. Einige Titel sind durch Region, Konto oder Abonnement eingeschränkt.','Ce service vise principalement la Chine continentale. Certains titres dépendent de la région, du compte ou de l’abonnement.','Este servicio se dirige principalmente a China continental. Algunas canciones dependen de la región, la cuenta o la suscripción.','Este serviço atende principalmente à China continental. Algumas faixas dependem da região, conta ou assinatura.','Сервис предназначен в основном для материкового Китая. Доступ к некоторым трекам зависит от региона, аккаунта или подписки.','Layanan ini terutama untuk Tiongkok daratan. Beberapa lagu mungkin dibatasi wilayah, akun, atau langganan.','Dịch vụ này chủ yếu dành cho Trung Quốc đại lục. Một số bài hát có thể bị giới hạn theo khu vực, tài khoản hoặc gói đăng ký.'],
 'Spotify 提供搜索与歌单；播放通过其他音源匹配，可能找不到对应曲目。':['Spotify 提供搜尋與歌單；播放透過其他音源匹配，可能找不到對應曲目。','Spotify は検索とプレイリストを提供します。再生には他のソースの一致する曲を使用するため、見つからない場合があります。','Spotify는 검색과 재생목록을 제공합니다. 재생은 다른 소스의 일치하는 곡을 사용하며 찾지 못할 수 있습니다.','Spotify bietet Suche und Playlists. Zur Wiedergabe werden passende Titel anderer Quellen gesucht; nicht jeder Titel ist verfügbar.','Spotify fournit la recherche et les playlists. La lecture utilise des titres correspondants d’autres sources, parfois introuvables.','Spotify ofrece búsquedas y listas. La reproducción busca coincidencias en otras fuentes y puede no encontrarlas.','Spotify fornece busca e playlists. A reprodução usa faixas correspondentes de outras fontes e pode não encontrar uma versão.','Spotify предоставляет поиск и плейлисты. Воспроизведение использует совпадения в других источниках; трек может не найтись.','Spotify menyediakan pencarian dan playlist. Pemutaran mencocokkan lagu dari sumber lain dan mungkin tidak menemukan hasil.','Spotify cung cấp tìm kiếm và danh sách phát. Việc phát nhạc dùng bản khớp từ nguồn khác và có thể không tìm thấy.'],
 '可用性取决于当地网络与 YouTube 服务；部分歌曲可能需要登录。':['可用性取決於當地網路與 YouTube 服務；部分歌曲可能需要登入。','利用可否はネットワークと YouTube に依存します。一部の曲にはログインが必要です。','이용 가능 여부는 네트워크와 YouTube에 따라 다릅니다. 일부 곡은 로그인이 필요할 수 있습니다.','Die Verfügbarkeit hängt vom Netzwerk und YouTube ab. Einige Titel erfordern eine Anmeldung.','La disponibilité dépend du réseau et de YouTube. Certains titres nécessitent une connexion.','La disponibilidad depende de la red y de YouTube. Algunas canciones requieren iniciar sesión.','A disponibilidade depende da rede e do YouTube. Algumas faixas exigem login.','Доступность зависит от сети и YouTube. Для некоторых треков нужен вход.','Ketersediaan bergantung pada jaringan dan YouTube. Beberapa lagu mungkin memerlukan login.','Khả năng sử dụng phụ thuộc vào mạng và YouTube. Một số bài hát có thể cần đăng nhập.'],
 '取消':['取消','キャンセル','취소','Abbrechen','Annuler','Cancelar','Cancelar','Отмена','Batal','Hủy'],
 '保存':['儲存','保存','저장','Speichern','Enregistrer','Guardar','Salvar','Сохранить','Simpan','Lưu'],
 '登录':['登入','ログイン','로그인','Anmelden','Se connecter','Iniciar sesión','Entrar','Войти','Masuk','Đăng nhập'],
 '退出登录':['登出','ログアウト','로그아웃','Abmelden','Se déconnecter','Cerrar sesión','Sair','Выйти','Keluar','Đăng xuất'],
 '未登录':['未登入','未ログイン','로그아웃됨','Abgemeldet','Déconnecté','Sin sesión','Desconectado','Вход не выполнен','Belum masuk','Chưa đăng nhập'],
 '已登录':['已登入','ログイン済み','로그인됨','Angemeldet','Connecté','Sesión iniciada','Conectado','Вход выполнен','Sudah masuk','Đã đăng nhập'],
 '搜索':['搜尋','検索','검색','Suchen','Rechercher','Buscar','Buscar','Поиск','Cari','Tìm kiếm'],
 '播放':['播放','再生','재생','Wiedergeben','Lire','Reproducir','Reproduzir','Воспроизвести','Putar','Phát'],
 '暂停':['暫停','一時停止','일시 정지','Pause','Pause','Pausa','Pausar','Пауза','Jeda','Tạm dừng'],
 '上一首':['上一首','前の曲','이전 곡','Vorheriger Titel','Titre précédent','Anterior','Faixa anterior','Предыдущий трек','Lagu sebelumnya','Bài trước'],
 '下一首':['下一首','次の曲','다음 곡','Nächster Titel','Titre suivant','Siguiente','Próxima faixa','Следующий трек','Lagu berikutnya','Bài tiếp'],
 '播放列表':['播放佇列','再生キュー','재생 대기열','Warteschlange','File de lecture','Cola','Fila','Очередь','Antrean','Hàng đợi'],
 '歌单':['歌單','プレイリスト','재생목록','Playlists','Playlists','Listas','Playlists','Плейлисты','Playlist','Danh sách phát'],
 '推荐':['推薦','おすすめ','추천','Empfehlungen','Recommandations','Recomendaciones','Recomendações','Рекомендации','Rekomendasi','Đề xuất'],
 '我的音乐':['我的音樂','マイミュージック','내 음악','Meine Musik','Ma musique','Mi música','Minhas músicas','Моя музыка','Musik saya','Nhạc của tôi'],
 '最近播放':['最近播放','最近再生した曲','최근 재생','Zuletzt gehört','Écoutes récentes','Reproducido recientemente','Tocadas recentemente','Недавно прослушанное','Baru diputar','Đã phát gần đây'],
 '账号管理':['帳號管理','アカウント管理','계정 관리','Konten','Comptes','Cuentas','Contas','Аккаунты','Akun','Tài khoản'],
 '一起听':['一起聽','一緒に聴く','함께 듣기','Gemeinsam hören','Écouter ensemble','Escuchar juntos','Ouvir juntos','Слушать вместе','Dengarkan bersama','Nghe cùng nhau'],
 '首页':['首頁','ホーム','홈','Startseite','Accueil','Inicio','Início','Главная','Beranda','Trang chủ'],
 '设置':['設定','設定','설정','Einstellungen','Paramètres','Ajustes','Configurações','Настройки','Pengaturan','Cài đặt'],
 '歌词':['歌詞','歌詞','가사','Liedtext','Paroles','Letra','Letra','Текст песни','Lirik','Lời bài hát'],
 '音乐缓存':['音樂快取','音楽キャッシュ','음악 캐시','Musikcache','Cache musical','Caché de música','Cache de música','Кэш музыки','Cache musik','Bộ nhớ đệm nhạc'],
 '打开播放器':['開啟播放器','プレーヤーを開く','플레이어 열기','Player öffnen','Ouvrir le lecteur','Abrir reproductor','Abrir player','Открыть плеер','Buka pemutar','Mở trình phát'],
 'HUD 编辑':['HUD 編輯','HUD エディター','HUD 편집','HUD bearbeiten','Éditer le HUD','Editar HUD','Editar HUD','Редактор HUD','Edit HUD','Chỉnh sửa HUD'],
 '麦克风':['麥克風','マイク','마이크','Mikrofon','Microphone','Micrófono','Microfone','Микрофон','Mikrofon','Micrô'],
 '耳机':['耳機','ヘッドホン','헤드폰','Kopfhörer','Casque','Auriculares','Fones de ouvido','Наушники','Headphone','Tai nghe'],
 '拒听':['拒聽','スピーカーミュート','듣기 및 송출 중지','Ton deaktivieren','Sourdine totale','Silenciar entrada y salida','Ensurdecer','Отключить звук и передачу','Bisukan suara dan kiriman','Tắt nghe và truyền âm'],
 '房间语音':['房間語音','ルーム音声','방 음성','Raum-Sprachchat','Vocal du salon','Voz de la sala','Voz da sala','Голосовой чат комнаты','Suara ruang','Thoại trong phòng'],
 '距离语音':['距離語音','近距離ボイス','근접 음성','Nähe-Sprachchat','Voix de proximité','Voz por proximidad','Voz por proximidade','Голос по расстоянию','Suara jarak dekat','Thoại theo khoảng cách'],
 '自动':['自動','自動','자동','Automatisch','Automatique','Automático','Automático','Автоматически','Otomatis','Tự động'],
 '开启':['開啟','オン','켜짐','Ein','Activé','Activado','Ligado','Вкл.','Aktif','Bật'],
 '关闭':['關閉','オフ','꺼짐','Aus','Désactivé','Desactivado','Desligado','Выкл.','Nonaktif','Tắt'],
}


def generate():
    english={line.split('\t',1)[0]:line.split('\t',1)[1] for line in ENGLISH.splitlines() if '\t' in line}
    # Authored UI-only additions. Keep long descriptions and option labels out
    # of the shared regional navigation table; never harvest lyrics or user data.
    for path in sorted((ROOT/'tools/lang').glob('english-*.tsv')):
        seen=set()
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line or line.startswith('#'):continue
            key,value=line.split('\t',1)
            assert key not in seen and value.strip(),(path,key)
            assert key not in english or english[key]==value,('conflicting translation',path,key)
            english[key]=value;seen.add(key)
    traditional={}
    # Reuse already reviewed ModMenu translations where their Chinese key exists.
    def collect(value):
        if isinstance(value,dict):
            cn=value.get('zh_CN');en=value.get('en_US');tw=value.get('zh_TW')
            if isinstance(cn,str) and isinstance(en,str):
                english.setdefault(cn,en)
                if isinstance(tw,str):traditional[cn]=tw
            for item in value.values():collect(item)
        elif isinstance(value,list):
            for item in value:collect(item)
    for name in ['modmenu.json','modmenu.settings.json']:
        collect(json.loads((ROOT/name).read_text(encoding='utf-8-sig')))
    # Windows' Unicode script conversion supplies traditional forms for the
    # remaining registered strings; reviewed regional terminology wins below.
    if os.name=='nt':
        import ctypes
        convert=ctypes.WinDLL('kernel32',use_last_error=True).LCMapStringEx
        convert.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_wchar_p,ctypes.c_int,
                          ctypes.c_wchar_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_longlong]
        for key in english:
            buffer=ctypes.create_unicode_buffer(len(key)*3+8)
            if not convert('zh-TW',0x04000000,key,-1,buffer,len(buffer),None,None,0):
                raise ctypes.WinError(ctypes.get_last_error())
            traditional.setdefault(key,buffer.value)
    tags=['zh-TW','ja-JP','ko-KR','de-DE','fr-FR','es-ES','pt-BR','ru-RU','id-ID','vi-VN']
    packs={tag:{} for tag in tags};packs['zh-TW'].update(traditional)
    # Offline-generated Asian drafts are bundled data, never a runtime service.
    # Existing reviewed navigation and explicit terminology overrides win.
    for tag in ['ja-JP','ko-KR','id-ID','vi-VN']:
        path=ROOT/'tools/lang/asian'/(tag+'.json')
        if path.exists():
            values=json.loads(path.read_text(encoding='utf-8'))
            assert set(values)<=set(english),('unknown Asian translation keys',tag)
            assert all(isinstance(value,str) for value in values.values()),tag
            packs[tag].update(values)
    for key,values in REGIONAL.items():
        assert len(values)==len(tags),key
        for tag,value in zip(tags,values):packs[tag][key]=value
    reviewed=ROOT/'tools/lang/asian-reviewed.tsv'
    if reviewed.exists():
        seen=set()
        for row in reviewed.read_text(encoding='utf-8').splitlines():
            if not row or row.startswith('#'):continue
            key,*values=row.split('\t')
            assert key in english and key not in seen and len(values)==4 and all(value.strip() for value in values),key
            seen.add(key)
            for tag,value in zip(['ja-JP','ko-KR','id-ID','vi-VN'],values):packs[tag][key]=value
    # The Traditional Chinese UI uses regional terms, not only script conversion.
    for key,value in packs['zh-TW'].items():
        for before,after in [('文件夾','資料夾'),('文件','檔案'),('緩存','快取'),('設置','設定'),
                             ('默認','預設'),('窗口','視窗'),('目錄','資料夾'),('組件','元件'),
                             ('內存','記憶體'),('分辨率','解析度'),('磁盤','磁碟'),('硬盤','硬碟'),('鼠標','滑鼠')]:
            value=value.replace(before,after)
        packs['zh-TW'][key]=value
    packs['en-US']=english;packs['zh-CN']={key:key for key in english}
    OUT.mkdir(parents=True,exist_ok=True)
    for tag,values in packs.items():
        for key,value in values.items():
            assert value.strip(),('empty final translation',tag,key)
            assert re.findall(r'%(?:\.\d+)?[dsf]',english[key])==re.findall(r'%(?:\.\d+)?[dsf]',value),('format mismatch',tag,key)
        (OUT/(tag+'.json')).write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Wrote language packs:',{tag:len(values) for tag,values in packs.items()})


if __name__=='__main__':generate()
