# Upstream 2.7.5 synchronization candidate

Source: [MuoniumPlayer 2.7.5](https://github.com/zihe114514/MuoniumPlayer-multiversion/commit/9068ce7c052a09e5563a2272ff79704e9d5d5c6c).
This includes the 2.7.4 and 2.7.5 changes following the retained 2.7.3 snapshot.
The upstream number identifies source provenance; the Bedrock native and
Workspace version remains 0.21.0 in this uninstalled test candidate.

## Features and fixes

- Start supported online tracks while the rest downloads. Unsupported containers,
  resumed playback and synchronized rooms retain their seekable playback route.
- Improve automatic lyric matching across providers, recording-version checks,
  timeline alignment and selection of word-timed lyrics.
- Preserve exact results when a slower, weaker lyric match finishes later.
- Improve lyric glow preparation and prewarm upcoming 3D lyric glyphs.
- Use system text fonts and the consolidated icon font. The port retains its
  public Noto fallbacks, Korean support and Classic HUD editor icons.
- Fix premature track endings with seamless switching disabled, room controls
  passing clicks to the playback bar, and prefetch with older room servers.
- Update the embedded Windows FFmpeg runtime to avoid clashes with other
  FFmpeg distributions in the same process.

The Bedrock room voice, languages, global settings, shortcuts and menu visibility
fix remain. This update does not include the experimental Lamium cooperation
build and does not change Lamium, ModMenuBE or game executables.

## Use

Exit Minecraft and extract the matching loader package into the instance root.
An update contains the matching native bridge, all JARs, helpers and Workspace
declarations. It upgrades an older installation directly; no intermediate
0.21.0 download is required. Only the bundled Java 21 runtime is omitted.
Use a full package for a new installation or when Java 21 is missing. User
settings, accounts, playlists and cache are preserved.

Ordinary: Minecraft 1.26.51.01 / 1.26.52.03 / 1.26.60.05, Windows x64.
LeviLamina: Minecraft 1.26.60.05 / LeviLamina Client 26.60.14, Windows x64.
Use a compatible ModMenuBE installation for Configure and Workspace.

Check several tracks, seeking to the latter half, automatic next-track playback,
lyrics, both player layouts, HUD editing and returning after focus loss.
Offline test results and package hashes accompany the candidate. Actual
Minecraft acceptance is pending; installation and GitHub publication are not
performed by the build.

## Platform boundary and reproducibility

Build with `gradle -p jvm -Pupstream275 --no-daemon installDist`.
Run `upstream275Test` for the new source-level behavioral campaign. Existing
player, rendering, settings, voice and streaming test tasks use the same flag.
The accepted `-Pupstream273` and older build paths remain separate.

`vendor/MuoniumPlayer-2.7.5/SOURCE-MANIFEST.json` pins every imported file and
records the approved font substitutions. `tools/prepare_upstream275.py` performs
a three-way merge from the immutable 2.7.3 tree and its Bedrock adapter outputs.
Explicit resolutions in `jvm/src/upstream275/java` are bound to all three input
hashes. The generated adaptation report refuses unresolved overlaps.

The portable Java 21 mapped PCM backend is used. The Java 25 FFM-only backend,
Android companion packaging, Java game hooks and loader-specific chat notice
do not apply to this Windows Bedrock port. System certificate trust is never
changed by verification. Any skipped native TLS backend fixtures are listed in
the verification report rather than counted as passing.

歌词快取保留此移植版的有界會話記憶體策略，支援新匹配結果的來源、可信度與有效期，
不在切歌時寫入歌詞檔案。世界定位歌詞仍由既有 Bedrock 繪製適配器處理；
本次未變更遊戲相機或圖形掛鉤。
