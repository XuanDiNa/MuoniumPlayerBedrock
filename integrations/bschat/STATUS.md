# Optional BSChat integration status

Implemented as a separately licensed addon and independent local PCM publisher.
The client and server native builds and packaged verification results are recorded
in the candidate's VERIFICATION.json. This is a local test candidate; two-player
Minecraft acceptance is still pending. Nothing is automatically installed or
published. Accepted 0.17.1 files are preserved.

Pinned upstream: copper-lamp/BSChat
31e1dfc7cdf753949e06444ee483a40e54d31055, release 0.1.4-mc26.60.
The copied/modified implementation lives only in upstream/ under AGPL-3.0-or-later.
The Apache host uses an independently authored, versioned local PCM mailbox.

The initial pristine source build encountered SDK/toolchain errors. The candidate
uses exact official LeviLamina 26.60.7 binary exports and headers, LLVM 20.1.8,
standard C++ exception unwinding, and documented small SDK API adaptations.
No game EXE, hook address, ModMenuBE binary, or installed game file is changed.

See README.md for deployment, privacy defaults, limits and the manual test matrix;
UPSTREAM.md for build provenance and modifications.
