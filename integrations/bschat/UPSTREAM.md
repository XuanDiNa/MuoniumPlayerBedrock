# Source provenance and integration changes

- Project: https://github.com/copper-lamp/BSChat
- Pin: 31e1dfc7cdf753949e06444ee483a40e54d31055
- Upstream release: 0.1.4-mc26.60
- Integration version: 0.1.4-muonium.1 (2026-11-25)
- License: AGPL-3.0-or-later. Original license/notices retained in upstream/.
- Pristine GitHub archive SHA-256:
  e1cc3ed39bb7a7c893ff8c2ef25c2fdca90aac49cdd5a6eec764ac22ff880c61.

Modified files are listed and hashed in VERIFICATION.json. Changes comprise:
default-off microphone/unbound keys; silent WASAPI cadence without a microphone;
bounded music/microphone mixing and lifecycle gates; game-thread outgoing packet
submission; Windows IPC adapter; exact SDK signature compatibility; optional HUD
textures decoded with stb_image; fixtures and build flags. The original packet
protocol, Opus stream, server permissions and server mixing policy are retained.

Build requirements: Windows x64, Visual Studio 2022, LLVM 20.1.8, xmake,
LeviLamina 26.60.7 headers and the matching official client/server runtime exports.
The official SDK pin is v26.60.7, commit
dacca851fe5f8b97e292496f702db3a73b118f39.
prepare_sdk.py validates this exact source pin and generates the import library
from the official runtime DLL. Client/server SDK provenance is included in the
candidate report. No Minecraft executable is modified or redistributed.

Example (PowerShell, from repository root):

```powershell
./integrations/bschat/build.ps1 -Target client -SdkRoot C:/sdk/client -LlvmBin C:/llvm/bin
./integrations/bschat/build.ps1 -Target client -SdkRoot C:/sdk/client -LlvmBin C:/llvm/bin -Tests
./integrations/bschat/build.ps1 -Target server -SdkRoot C:/sdk/server -LlvmBin C:/llvm/bin
```

Build client and server sequentially; bin/bschat and build/ are shared output
locations. Save each build before switching target. Keep the SDK/toolchain outside
the source package. The host is built separately with JDK 21 and Gradle 8.10.2;
see the repository BUILDING.md. Test-only runtime directories contain no user data.
