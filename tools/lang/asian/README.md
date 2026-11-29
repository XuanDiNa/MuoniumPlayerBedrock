# Asian UI translation seeds

Japanese, Korean, Indonesian and Vietnamese were seeded from the registered
English UI catalog with a separately downloaded NLLB CTranslate2 model running
locally. No UI strings were uploaded to an online translation service. These
are initial machine translations, not native-speaker-reviewed translations.

`PROVENANCE.json` pins the model revision, SHA-256, developer tool versions and
input/seed hashes. The model and its developer Python packages are not shipped.
The optional draft builder is `tools/draft_asian_catalogs.py`; the normal player
build uses only saved catalog data and requires neither the model nor network.

Generation order is seed JSON → existing regional navigation →
`../asian-reviewed.tsv`. The last table contains manually authored/corrected
controls, technical terms and format strings. In particular it repairs the
seed's Korean Hue omission and Korean/Indonesian floating-point format tokens.
It also corrects common machine ambiguities in sign-in, import, playback, song
counts, borders, letterboxing and playlists. The final table has 664 rows;
identical UI-label aliases and numeric units use consistent terminology.
The generator checks nonempty final values and exact format-token sequences.
The final runtime packs under `jvm/src/main/resources/muonium/lang/` are the
authoritative assembled output, not these unassembled seed files.

Translations apply only to registered module UI. Music metadata, lyrics,
account data, user input, font names/IDs, filenames and paths are not translated.
Unregistered hard-coded UI and service error payloads may still show Chinese.
Thai and other new language options are outside this batch.
