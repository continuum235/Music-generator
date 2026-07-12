---
name: personal-music-generator
description: >
  Use this skill whenever the user wants to build an AI-powered music generation system
  that takes a personal MP3/WAV library (30-40 songs) plus a sample pack/construction kit
  (bass, guitar, drum, one-shot WAVs - e.g. Cymatics, Splice, Loopmasters style packs) and
  generates a new 30-45 second instrumental track (intro + melody + outro) that sounds
  stylistically personal AND is built from real sampled instruments rather than pure
  synthesis. Trigger this skill for: music generation, audio analysis, MusicGen
  conditioning, sample-pack indexing/arranging, BPM/key/MFCC extraction, "generate a track
  from my songs", "make music like my playlist", "use my samples/stems/construction kit",
  fingerprinting a music library, or making sure every Generate press produces a different
  result while a changed library/sample-pack produces a detectably different result. Also
  trigger for building the React + FastAPI pipeline behind any of this, even if only one
  stage (indexing, fingerprinting, variation, mixing) is in scope.
---

# Personal Music Generator Skill (v2)

> **Goal**: Upload a personal song library (analyzed for taste only) and a sample pack
> (used as real audio material), and generate a 30-45 second **instrumental** track with
> a clear intro -> melody -> outro structure, built from a hybrid of MusicGen-generated
> lead content and real sampled instruments matched to the detected BPM/key.
>
> **Two non-negotiable variation guarantees**:
> 1. **Every Generate press produces a different tune** - even with identical inputs -
>    via a fresh cryptographically random seed every call.
> 2. **Changing the uploaded library produces a detectably different tune** - because a
>    deterministic fingerprint hash of the aggregated acoustic features anchors the key
>    musical choices (tempo, key, timbre descriptor, sample pool filtering), and that
>    anchor only changes when the library's actual content changes.
>
> This is v2. v1 *stated* both guarantees in its architecture diagram but never actually
> implemented them in code - see [What This Iteration Fixes](#what-this-iteration-fixes).
> It also had no path for real instrument samples at all. Both are fixed below.

---

## Table of Contents

1. [What This Iteration Fixes](#what-this-iteration-fixes)
2. [Two Inputs, Two Jobs](#two-inputs-two-jobs)
3. [Quick Reference](#quick-reference)
4. [Architecture Overview](#architecture-overview)
5. [Project Directory Layout](#project-directory-layout)
6. [Environment & Dependencies](#environment--dependencies)
7. [Library Preprocessing & Feature Extraction](#library-preprocessing--feature-extraction)
8. [Fingerprinting - The Stable Identity Hash](#fingerprinting---the-stable-identity-hash)
9. [Variation Engine - True Randomness Every Press](#variation-engine---true-randomness-every-press)
10. [Sample Pack Engine](#sample-pack-engine)
11. [Prompt Builder v2](#prompt-builder-v2)
12. [MusicGen Generation Layer](#musicgen-generation-layer)
13. [Structure Stitcher v2 - Hybrid Mix](#structure-stitcher-v2---hybrid-mix)
14. [FastAPI Backend v2](#fastapi-backend-v2)
15. [React Frontend v2](#react-frontend-v2)
16. [Verifying the Guarantees](#verifying-the-guarantees)
17. [Generation Quality Tuning](#generation-quality-tuning)
18. [Common Pitfalls](#common-pitfalls)
19. [Dataset & Sample Pack Resources](#dataset--sample-pack-resources)
20. [Deployment Notes](#deployment-notes)

---

## What This Iteration Fixes

| # | v1 Problem | v2 Fix |
|---|---|---|
| 1 | `generate_section(..., seed=42)` was hardcoded everywhere in `main.py` -> every press with the same library produced **the same audio**, contradicting guarantee #1 | `variation_engine.new_session_seed()` draws a fresh `secrets.randbits()` value every call; never hardcoded |
| 2 | The architecture diagram showed a "Fingerprint Hash" box, but **no file ever computed it** | `fingerprint.py` is real now - SHA-256 over a rounded, quantized feature vector |
| 3 | `BPM_DESCRIPTOR` / `ENERGY_DESCRIPTOR` only had 4 coarse buckets each, so two meaningfully different libraries could land in the *same* bucket and produce near-identical prompts - guarantee #2 was weak even if the hash had existed | Prompts now use the literal numeric BPM/energy plus a fingerprint-derived deterministic "timbre anchor" word, giving much finer per-library resolution |
| 4 | No way to use a user's own bass/guitar/drum samples - everything was pure MusicGen synthesis | New [Sample Pack Engine](#sample-pack-engine): indexes a sample-pack ZIP by role and BPM/key, then time-stretches/pitch-matches real samples into the mix |
| 5 | The personal song library and "raw material for the track" were the same concept | Split explicitly - see [Two Inputs, Two Jobs](#two-inputs-two-jobs) |

---

## Two Inputs, Two Jobs

This system takes **two separate ZIPs** that must not be confused with each other:

| Input | Contains | Used for | Never used for |
|---|---|---|---|
| **Library ZIP** | 30-40 personal songs (MP3/WAV) - almost certainly commercially copyrighted tracks the user listens to, not owns the rights to remix | Statistical fingerprinting only: BPM, key, energy, MFCC, valence. The *numbers* describe the user's taste. | Never chopped up, looped, or played back in the output. Raw audio from this ZIP never reaches the final mix. |
| **Sample Pack ZIP** | A construction kit of bass/guitar/drum/one-shot WAVs (Cymatics, Splice, Loopmasters, etc.) explicitly licensed for use *in* productions - that's the entire purpose of a sample pack | Real audio material. These files are time-stretched, pitch-shifted, and mixed directly into the final track. | N/A - this is the one ZIP that's allowed to be sampled. |

Keeping this split explicit in the code (separate upload routes, separate modules) avoids a real failure mode: accidentally treating the personal library as a source of loopable audio, which would mean shipping unlicensed copyrighted material in the output. Every code sample below respects this split.

---

## Quick Reference

| Stage | What Happens | Key Tool |
|---|---|---|
| 1. Upload | User drops Library ZIP + Sample Pack ZIP in React UI | React + Vite |
| 2. Unzip & Validate | FastAPI extracts + validates both ZIPs separately | `zipfile`, `pydub` |
| 3. Library Preprocessing | Resample -> 32 kHz mono, chunk to 30s (library only) | `librosa`, `pydub` |
| 4. Feature Extraction | BPM, key, MFCC, spectral, chroma (library only) | `librosa` |
| 5. Pop Baseline Blend | Merge personal features with pop-genre prior | `numpy` |
| 6. **Fingerprint Hash** | SHA-256 of the *quantized* blended feature vector - stable per library | `hashlib` |
| 7. **Sample Indexing** | Walk Sample Pack ZIP, classify by folder->role, parse BPM/key from filenames | `re`, `zipfile` |
| 8. **Variation Engine** | Fresh crypto-random seed + stochastic prompt/tempo/texture decorations | `secrets`, `random` |
| 9. Prompt Building | (fingerprint anchor + numeric features) + (session randomness) + (chosen sample roles) -> text prompt | `prompt_builder.py` |
| 10. MusicGen Generation | Text-conditioned generation per section, seeded by the session seed | `audiocraft` |
| 11. **Sample Arranging** | Pick/stretch/pitch-shift real samples per section, per role | `librosa.effects` |
| 12. Hybrid Mix & Stitch | Overlay sample beds under MusicGen stems, crossfade sections, LUFS normalize | `pydub`, `pyloudnorm` |
| 13. Delivery | Return WAV via FastAPI streaming | `FastAPI` |

Bold rows are new or substantively fixed in v2.

---

## Architecture Overview

```
┌────────────────────────────────────────────────────────────────────────┐
│  React + Vite Frontend                                                 │
│  ┌────────────────────┐  ┌────────────────────┐  ┌──────────────────┐  │
│  │ Library Dropzone   │  │ Sample Pack         │  │ Audio Player /   │  │
│  │ (30-40 songs)       │  │ Dropzone            │  │ WAV Download      │  │
│  └─────────┬──────────┘  └─────────┬──────────┘  └──────────────────┘  │
└────────────┼───────────────────────┼────────────────────────────────────┘
             │ multipart/form-data   │
             ▼                       ▼
┌────────────────────────────────────────────────────────────────────────┐
│  FastAPI Backend - POST /generate(library_zip, sample_pack_zip)        │
│                                                                          │
│  ┌─────────────────────────┐      ┌─────────────────────────────────┐  │
│  │ Library Path (analysis) │      │ Sample Pack Path (raw material) │  │
│  │ unzip → 32kHz chunks    │      │ unzip → classify by role        │  │
│  │ → Librosa features      │      │ → parse BPM/key from filenames  │  │
│  │ → blend w/ pop prior    │      │ → SampleAsset index             │  │
│  └────────────┬────────────┘      └────────────┬────────────────────┘  │
│               ▼                                 │                      │
│  ┌─────────────────────────┐                    │                      │
│  │ Fingerprint Hash        │                    │                      │
│  │ SHA-256(quantized       │                    │                      │
│  │ bpm+key+energy+mfcc)    │                    │                      │
│  │ → stable per library    │                    │                      │
│  └────────────┬────────────┘                    │                      │
│               │         ┌────────────────────┐  │                      │
│               │         │ Variation Engine   │  │                      │
│               │         │ secrets.randbits() │  │                      │
│               │         │ → NEW every press  │  │                      │
│               │         └─────────┬──────────┘  │                      │
│               ▼                   ▼              ▼                      │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Prompt Builder v2                                                │  │
│  │  numeric bpm/key + fingerprint-anchor word (stable) +            │  │
│  │  session mood/texture words (fresh) + sample roles in use        │  │
│  └────────────────────────────┬─────────────────────────────────────┘  │
│                                ▼                                       │
│  ┌──────────────────────┐           ┌─────────────────────────────┐    │
│  │ MusicGen Generation  │           │ Sample Arranger             │    │
│  │ intro/melody/outro   │           │ select by role+bpm+key →    │    │
│  │ seed = session seed  │           │ time-stretch + pitch-shift  │    │
│  └──────────┬───────────┘           └──────────────┬──────────────┘    │
│             └───────────────┬─────────────────────┘                    │
│                              ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Structure Stitcher v2 - overlay sample bed under MusicGen stem,  │  │
│  │ crossfade intro↔melody↔outro, LUFS normalize → export WAV        │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
             │ StreamingResponse (WAV)
             ▼
        Browser Audio Player / Download
```

---

## Project Directory Layout

```
personal-music-gen/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── LibraryDropzone.jsx     # drag-and-drop personal song ZIP
│   │   │   ├── SamplePackDropzone.jsx  # drag-and-drop sample pack ZIP
│   │   │   ├── ProgressTracker.jsx
│   │   │   └── AudioPlayer.jsx
│   │   └── App.jsx
│   └── package.json
│
├── backend/
│   ├── main.py                 # FastAPI app + /generate route
│   ├── preprocessing.py        # library-only: unzip, resample, chunk
│   ├── feature_extraction.py   # library-only: Librosa feature pipeline
│   ├── pop_baseline.py         # FMA pop prior loader + blend
│   ├── fingerprint.py          # NEW: stable SHA-256 identity hash
│   ├── variation_engine.py     # NEW: fresh crypto-random seed + decorations
│   ├── sample_library.py       # NEW: sample-pack indexer (role/bpm/key)
│   ├── sample_arranger.py      # NEW: select + stretch + pitch-shift + mix
│   ├── prompt_builder.py       # v2: numeric + anchor + variation → prompt
│   ├── generator.py            # v2: MusicGen wrapper, real seed flow
│   ├── stitcher.py             # v2: hybrid mix + crossfade + LUFS
│   ├── requirements.txt
│   └── models/                 # cached MusicGen weights
│
├── data/
│   ├── fma_pop_stats.json
│   └── sample_index_cache/     # NEW: cached SampleAsset indexes, keyed by ZIP hash
│
└── README.md
```

---

## Environment & Dependencies

```txt
# requirements.txt
fastapi>=0.110.0
uvicorn[standard]
python-multipart
pydub
librosa>=0.10.0
numpy
pandas
torch>=2.1.0
torchaudio
audiocraft
pyloudnorm
websockets
```

> **System dependency**: `pydub` needs the `ffmpeg` binary on `PATH` (`apt-get install ffmpeg`
> or `brew install ffmpeg`). This is a common silent-failure point - see [Common Pitfalls](#common-pitfalls).
>
> **GPU Note**: MusicGen `medium`/`large` wants a CUDA GPU with >=16 GB VRAM. CPU-only
> environments should use `musicgen-small` and cap generation at 30s.

---

## Library Preprocessing & Feature Extraction

Unchanged from v1 in spirit - this stage only ever touches the **Library ZIP**, never the
sample pack. Resample to 32 kHz mono (MusicGen's native rate), chunk to 30s, extract
BPM/key/MFCC/energy/valence per chunk via Librosa, median-aggregate across the library,
then blend 70% personal / 30% pop-genre prior (pulls outlier libraries - e.g. 40 slow
ballads - into a listenable BPM/energy range without touching key or MFCC, which stay
100% personal).

```python
# feature_extraction.py (unchanged from v1 - included for completeness)
import librosa, numpy as np
from dataclasses import dataclass, field

@dataclass
class SongFeatures:
    bpm: float = 120.0
    key: str = "C"
    scale: str = "major"
    energy: float = 0.5
    valence: float = 0.5
    mfcc_mean: list[float] = field(default_factory=list)
    spectral_centroid: float = 2000.0
    chroma_mean: list[float] = field(default_factory=list)

KEY_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]

def extract_features(audio_path: str) -> SongFeatures:
    y, sr = librosa.load(audio_path, sr=32_000, mono=True)
    feat = SongFeatures()
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    feat.bpm = float(tempo)

    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = chroma.mean(axis=1)
    feat.chroma_mean = chroma_mean.tolist()
    feat.key = KEY_NAMES[int(chroma_mean.argmax())]

    minor_template = np.array([1,0,1,1,0,1,0,1,1,0,1,0], dtype=float)
    shifted = np.roll(minor_template, int(chroma_mean.argmax()))
    feat.scale = "minor" if np.dot(chroma_mean, shifted) > 0.5 else "major"

    feat.energy = float(librosa.feature.rms(y=y).mean())
    feat.mfcc_mean = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13).mean(axis=1).tolist()
    feat.spectral_centroid = float(librosa.feature.spectral_centroid(y=y, sr=sr).mean())
    feat.valence = min(1.0, feat.spectral_centroid / 4000.0)
    return feat

def aggregate_library(feature_list: list[SongFeatures]) -> SongFeatures:
    from collections import Counter
    agg = SongFeatures()
    agg.bpm = float(np.median([f.bpm for f in feature_list]))
    agg.energy = float(np.median([f.energy for f in feature_list]))
    agg.valence = float(np.median([f.valence for f in feature_list]))
    agg.spectral_centroid = float(np.median([f.spectral_centroid for f in feature_list]))
    agg.mfcc_mean = np.median([f.mfcc_mean for f in feature_list], axis=0).tolist()
    agg.chroma_mean = np.median([f.chroma_mean for f in feature_list], axis=0).tolist()
    agg.key = Counter([f.key for f in feature_list]).most_common(1)[0][0]
    agg.scale = Counter([f.scale for f in feature_list]).most_common(1)[0][0]
    return agg
```

`pop_baseline.py` (blend) is unchanged from v1 - 70% personal / 30% pop-prior on
bpm/energy/valence only; key and MFCC remain 100% personal.

---

## Fingerprinting - The Stable Identity Hash

This is the piece v1's diagram promised and never built. Its only job: produce a hash
that is **stable when the library is unchanged** and **(overwhelmingly likely to be)
different when the library changes** - the deterministic half of guarantee #2.

The tricky part is float noise: re-running Librosa on the *same* ZIP can produce tiny
floating-point differences (codec rounding, library version drift). Hash the raw floats
and the same library could hash differently on two runs, which would be worse than
useless. The fix is to round/quantize before hashing.

```python
# fingerprint.py
import hashlib, json

# Rounding precision chosen so codec/library float noise washes out, but a
# meaningfully different library (different BPM, different key, different timbre)
# still produces a different hash.
BPM_PRECISION = 1          # 0.1 BPM
RATIO_PRECISION = 3        # energy/valence are 0-1 floats
MFCC_PRECISION = 1

def compute_fingerprint(blended) -> str:
    payload = {
        "bpm": round(blended.bpm, BPM_PRECISION),
        "key": blended.key,
        "scale": blended.scale,
        "energy": round(blended.energy, RATIO_PRECISION),
        "valence": round(blended.valence, RATIO_PRECISION),
        "mfcc": [round(v, MFCC_PRECISION) for v in blended.mfcc_mean],
    }
    canonical = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()

def anchor_index(fingerprint: str, bank_size: int) -> int:
    """Deterministic (NOT random) index derived from the fingerprint. Same library
    -> same index, every time. This is what makes guarantee #2 hold even though
    guarantee #1 is layering true randomness on top of the same prompt structure."""
    return int(fingerprint, 16) % bank_size
```

**Honest caveat to document, not hide**: `anchor_index` is a hash-mod-N, so it is
*technically* possible for two different libraries to land on the same anchor word by
coincidence - a hash collision in mod-N space. This is why guarantee #2 also relies on
the literal numeric BPM/key (which essentially never coincide *and* differ subtly between
libraries) and on sample-pool filtering by key/BPM (different pool selection on top of
everything else). No single signal is asked to carry the whole guarantee.

---

## Variation Engine - True Randomness Every Press

The v1 bug, stated plainly: `generate_section(prompt, section, seed=42)` was called with
a **literal hardcoded `42`** for every section, every request, in `main.py`. Since the
prompt text was also built purely from coarse feature buckets (no randomness anywhere in
the pipeline), pressing Generate twice on the same library produced the same prompt and
the same seed - `torch.manual_seed(42)` then made MusicGen's sampling deterministic.
**Identical output, every press.** That's the opposite of guarantee #1.

The fix has two parts: a real source of randomness, drawn fresh every call, and a small
bank of decorations it can pull from so the randomness is audible (varied tempo, mood
language, texture, sample choice) rather than just an unused number.

```python
# variation_engine.py
import secrets, random

MOOD_WORDS   = ["nostalgic", "wistful", "sun-faded", "rain-streaked", "late-night",
                "early-morning", "homesick", "daydreaming", "half-asleep", "unhurried"]
TEXTURE_BANK = ["soft vinyl crackle", "tape hiss", "distant room tone",
                "subtle wow-and-flutter", "muffled rain texture", "gentle static bed"]
STRUCTURE_VARIANTS = ["standard", "extended_intro", "early_drop"]

def new_session_seed() -> int:
    """Cryptographically random. Call this ONCE per Generate press - never reuse a
    previous value, never hardcode. This is what guarantees #1 holds even when the
    library and sample pack are byte-for-byte identical to the last press."""
    return secrets.randbits(63)

def build_variation(session_seed: int) -> dict:
    """Everything here is keyed off session_seed, which is fresh every press, so the
    whole dict is fresh every press too. Use the SAME dict for all three sections
    (intro/melody/outro) within one press so they feel cohesive - only the seed
    changes between presses, not between sections of the same track."""
    rng = random.Random(session_seed)
    return {
        "session_seed": session_seed,
        "tempo_jitter_pct": rng.uniform(0.0, 0.04),
        "energy_jitter_pct": rng.uniform(0.0, 0.08),
        "mood_word": rng.choice(MOOD_WORDS),
        "texture_word": rng.choice(TEXTURE_BANK),
        "wet_dry_bias": rng.choice(["wet", "dry"]),
        "structure_variant": rng.choice(STRUCTURE_VARIANTS),
    }
```

`secrets.randbits` (not `random.random()`) is deliberate - it's drawn from the OS CSPRNG,
so it isn't reproducible even if someone knows the wall-clock time of the request, which
matters if this is ever exposed as a public API.

---

## Sample Pack Engine

This is the new capability: turning a sample-pack ZIP (the kind of thing the user
uploads alongside their library) into real audio building blocks, picked according to
what each section of the track actually needs.

### Real-world folder/filename conventions

Inspecting an actual Cymatics-style lofi starter pack shows the conventions this needs to
parse reliably:

```
Bass/Cymatics - Dreams Bass Guitar Shot 1 - E.wav          (key only, no BPM - one-shot)
Drum Loops/Cymatics - Dreams Hihat Loop 1 - 78 BPM.wav      (BPM only - drums have no pitch)
Guitars/Cymatics - Eternity Acoustic Guitar Loop 1 - 85 BPM B Min Dry.wav
Guitars/Cymatics - Eternity Acoustic Guitar Loop 1 - 85 BPM B Min Wet.wav   (Wet/Dry = same take, 2 mixes)
Kicks/Cymatics - Bourbon Kick - D#.wav                      (bare key, no Maj/Min - tuned one-shot)
Melodies/Cymatics - Bordeaux - 80 BPM C Min.wav
Melodies/Loop Stems/Cymatics - Bordeaux - 80 BPM C Min/
    Cymatics - Bordeaux - 80 BPM C Min Bass.wav
    Cymatics - Bordeaux - 80 BPM C Min Lofi Guitar.wav
    Cymatics - Bordeaux - 80 BPM C Min Old Rhodes.wav
    Cymatics - Bordeaux - 80 BPM C Min Wisdom Pluck.wav
    Cymatics - Bordeaux - 80 BPM C Min.mid                  (shared MIDI for the whole stem group)
One Shots/Cymatics - Frozen Keys One Shot - C.wav
Noise/Cymatics - LIFE - Rain - Medium.wav                   (ambience/texture, no BPM/key)
```

Folder names map to playable **roles**; filenames optionally embed **BPM** and/or
**key+scale**; a `Loop Stems` subfolder is a true multitrack group that all shares one
BPM/key, with individual instrument stems plus a MIDI reference.

```python
# sample_library.py
import re, zipfile
from pathlib import Path
from dataclasses import dataclass

# Ordered most-specific-first: "loop stems" must be checked before "melodies"
# since Loop Stems lives *inside* the Melodies folder.
ROLE_TAXONOMY = [
    ("loop stems",  "melody_stem"),
    ("melod",       "melody"),       # "Melodies"
    ("bass",        "bass"),
    ("guitar",      "guitar"),
    ("drum loop",   "drum_loop"),
    ("kick",        "kick"),
    ("snare",       "snare"),
    ("rimshot",     "snare"),
    ("hihat",       "hihat"),
    ("hat",         "hihat"),
    ("clap",        "clap"),
    ("snap",        "snap"),
    ("shaker",      "shaker"),
    ("percussion",  "percussion"),
    ("perc",        "percussion"),
    ("one shot",    "one_shot"),
    ("noise",       "texture"),
]

BPM_RE      = re.compile(r"(\d{2,3})\s*BPM", re.IGNORECASE)
KEYSCALE_RE = re.compile(r"\b([A-G](?:#|b)?)\s*(Maj(?:or)?|Min(?:or)?)\b", re.IGNORECASE)
BARE_KEY_RE = re.compile(r"-\s*([A-G](?:#|b)?)\s*\.wav$", re.IGNORECASE)
VARIANT_RE  = re.compile(r"\b(Wet|Dry)\b", re.IGNORECASE)

@dataclass
class SampleAsset:
    path: str
    role: str
    bpm: float | None = None
    key: str | None = None
    scale: str | None = None      # None means "bare key, mode unspecified"
    variant: str | None = None    # "wet" | "dry" | None
    stem_group: str | None = None # parent Loop Stems folder name, if any
    stem_label: str | None = None # e.g. "Bass", "Lofi Guitar", "Wisdom Pluck"

def classify_role(parts: tuple[str, ...]) -> tuple[str, str | None]:
    """Walk path parts innermost-first so a Loop Stems subfolder wins over its
    Melodies parent."""
    for part in reversed(parts[:-1]):
        low = part.lower()
        for needle, role in ROLE_TAXONOMY:
            if needle in low:
                stem_group = part if role == "melody_stem" else None
                return role, stem_group
    return "unknown", None

def parse_filename_metadata(filename: str, stem_group: str | None):
    bpm = float(m.group(1)) if (m := BPM_RE.search(filename)) else None
    key = scale = None
    if m := KEYSCALE_RE.search(filename):
        key = m.group(1).upper()
        scale = "major" if m.group(2).lower().startswith("maj") else "minor"
    elif m := BARE_KEY_RE.search(filename):
        key = m.group(1).upper()   # scale stays None - mode genuinely unspecified
    variant = m.group(1).lower() if (m := VARIANT_RE.search(filename)) else None

    stem_label = None
    if stem_group:
        # Strip the shared "<song name> <bpm> BPM <key> <scale>" prefix; whatever's
        # left (e.g. "Bass", "Lofi Guitar", "Wisdom Pluck") is the stem's instrument.
        prefix = Path(stem_group).stem
        stem_label = filename.replace(prefix, "").replace(".wav", "").strip()

    return bpm, key, scale, variant, stem_label

JUNK = (".ds_store", "__macosx", "thumbs.db")
AUDIO_EXT = (".wav", ".mp3", ".flac", ".aif", ".aiff")

def index_sample_pack(zip_path: str) -> list[SampleAsset]:
    assets = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            low = name.lower()
            if any(j in low for j in JUNK) or not low.endswith(AUDIO_EXT):
                continue
            parts = Path(name).parts
            role, stem_group_folder = classify_role(parts)
            if role == "unknown":
                continue
            bpm, key, scale, variant, stem_label = parse_filename_metadata(
                Path(name).name, stem_group_folder
            )
            # If this file is inside a Loop Stems group but its own filename has no
            # BPM/key (common - the parent folder carries it), inherit from the folder.
            if stem_group_folder and bpm is None:
                bpm = float(m.group(1)) if (m := BPM_RE.search(stem_group_folder)) else None
            if stem_group_folder and key is None:
                if m := KEYSCALE_RE.search(stem_group_folder):
                    key, scale = m.group(1).upper(), ("major" if m.group(2).lower().startswith("maj") else "minor")
            assets.append(SampleAsset(name, role, bpm, key, scale, variant,
                                       stem_group_folder, stem_label))
    return assets
```

> **Cache it.** Indexing 150-300 files per pack is cheap, but re-running on every request
> is wasteful since the same pack gets reused across many generations. Key the cache by
> a SHA-256 of the ZIP's byte content (same technique as `fingerprint.py`, different
> input) and store the parsed asset list as JSON in `data/sample_index_cache/`.

### Selecting and rendering samples for a section

```python
# sample_arranger.py
import random
import numpy as np
import librosa
from pydub import AudioSegment
from sample_library import SampleAsset

MAX_STRETCH_RATIO = 0.15   # beyond +/-15% time-stretch, audible artifacts creep in
LOOPABLE_ROLES = {"drum_loop", "guitar", "melody", "melody_stem"}
TONAL_ROLES     = {"bass", "guitar", "melody", "melody_stem", "one_shot", "kick", "snare"}

KEY_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]

def semitone_offset(from_key: str, to_key: str) -> int:
    if from_key not in KEY_NAMES or to_key not in KEY_NAMES:
        return 0
    diff = (KEY_NAMES.index(to_key) - KEY_NAMES.index(from_key)) % 12
    return diff if diff <= 6 else diff - 12   # shortest rotation, can be negative

def _score(asset: SampleAsset, target_bpm: float) -> float:
    if asset.bpm is None:
        return 0.0   # one-shots/texture have no BPM to mismatch
    ratio = abs(asset.bpm - target_bpm) / target_bpm
    return float("inf") if ratio > MAX_STRETCH_RATIO else ratio

def pick_for_role(pool: list[SampleAsset], role: str, target_bpm: float,
                   rng: random.Random, top_n: int = 5) -> SampleAsset | None:
    # Treat Wet/Dry as two faces of one logical sample, not two competing entries,
    # so they don't double-weight a single underlying performance.
    seen_base = set()
    deduped = []
    for a in [x for x in pool if x.role == role]:
        base = a.path.lower().replace("wet", "").replace("dry", "")
        if base in seen_base:
            continue
        seen_base.add(base)
        deduped.append(a)

    ranked = sorted((a for a in deduped if _score(a, target_bpm) != float("inf")),
                     key=lambda a: _score(a, target_bpm))
    if not ranked:
        return None
    return rng.choice(ranked[:top_n])   # randomness among the *close* matches

def render_asset(asset: SampleAsset, target_bpm: float, semitones: int,
                  prefer_variant: str, sr: int = 32_000) -> np.ndarray:
    path = asset.path
    y, _ = librosa.load(path, sr=sr, mono=True)

    if asset.role in LOOPABLE_ROLES and asset.bpm:
        rate = float(np.clip(target_bpm / asset.bpm, 1 - MAX_STRETCH_RATIO, 1 + MAX_STRETCH_RATIO))
        y = librosa.effects.time_stretch(y, rate=rate)

    # One-shots (kicks, snares, claps, percussion) are transients - time-stretching
    # them smears the attack and sounds broken. They get placed on the grid as-is.
    if asset.role in TONAL_ROLES and semitones:
        y = librosa.effects.pitch_shift(y, sr=sr, n_steps=semitones)

    return y

SECTION_ROLES = {
    "intro":  ["texture", "guitar", "melody"],
    "melody": ["drum_loop", "kick", "bass", "guitar", "melody", "texture"],
    "outro":  ["texture", "guitar", "melody"],
}

def build_sample_bed(pool: list[SampleAsset], section: str, target_bpm: float,
                      target_key: str, rng: random.Random, sr: int = 32_000) -> AudioSegment:
    """Picks one sample per role this section actually needs, renders it at the
    target tempo/key, and layers them. 'Needs' is intentionally narrow per section -
    intro/outro stay sparse (no drums) on purpose, mirroring the prompt builder's
    section_mods so the sample bed and the MusicGen stem agree on arrangement."""
    bed = AudioSegment.silent(duration=0)
    chosen_roles = []
    for role in SECTION_ROLES[section]:
        asset = pick_for_role(pool, role, target_bpm, rng)
        if asset is None:
            continue
        semitones = semitone_offset(asset.key, target_key) if asset.key else 0
        rendered = render_asset(asset, target_bpm, semitones, rng.choice(["wet", "dry"]), sr)
        seg = AudioSegment(
            (rendered * 32767).astype(np.int16).tobytes(),
            frame_rate=sr, sample_width=2, channels=1,
        )
        bed = seg if len(bed) == 0 else bed.overlay(seg)
        chosen_roles.append(role)
    return bed, chosen_roles
```

---

## Prompt Builder v2

Replaces the v1 coarse-bucket prompt with: literal numeric BPM/energy (jittered per
session - guarantee #1), a fingerprint-derived anchor word (stable per library -
guarantee #2), session mood/texture words (fresh per press), and the actual sample roles
chosen for this section, so MusicGen's generated lead complements rather than clashes
with the real instruments underneath it.

```python
# prompt_builder.py
TIMBRE_ANCHORS = ["warm and dusty", "tape-saturated", "vinyl-warm", "mellow and rounded",
                   "soft-focus", "muted and woody", "airy and faded", "rich and analog"]

SECTION_MODS = {
    "intro":  "sparse arrangement, gentle opening, no drums, ambient pads, key establishing",
    "melody": "full arrangement, main hook, melodic lead, light percussion, expressive",
    "outro":  "fading out, resolving, sparse, soft, ending feel",
}

def build_prompt(feat, section: str, fingerprint: str, variation: dict,
                  sample_roles_used: list[str]) -> str:
    from fingerprint import anchor_index
    timbre = TIMBRE_ANCHORS[anchor_index(fingerprint, len(TIMBRE_ANCHORS))]   # stable
    mood = variation["mood_word"]                                            # fresh
    texture = variation["texture_word"]                                     # fresh
    bpm_actual = round(feat.bpm * (1 + variation["tempo_jitter_pct"]))       # fresh
    scale_mood = "wistful and bright" if feat.scale == "major" else "melancholic, emotional"
    instruments = ", ".join(sample_roles_used) if sample_roles_used else "soft keys and bass"

    return (
        f"Instrumental lofi at {bpm_actual} BPM in {feat.key} {feat.scale}, "
        f"{timbre} tone, {mood} feel, {scale_mood} mood, {texture} in the background, "
        f"complementing real {instruments}, {SECTION_MODS[section]}, "
        f"no vocals, no lyrics, studio quality, clean mix"
    )
```

---

## MusicGen Generation Layer

```python
# generator.py
import torch
from audiocraft.models import MusicGen
from audiocraft.data.audio import audio_write

MODEL_SIZE = "medium"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
SECTION_DURATIONS = {"intro": 9, "melody": 20, "outro": 7}

_model = None
def get_model() -> MusicGen:
    global _model
    if _model is None:
        _model = MusicGen.get_pretrained(MODEL_SIZE)
        _model.to(DEVICE)
    return _model

def generate_section(prompt: str, section: str, seed: int) -> str:
    """`seed` MUST come from variation_engine.new_session_seed() - fresh every
    Generate press. v1's bug was hardcoding this to 42; never do that again.
    Use the SAME seed for all three sections within one press (cohesion across
    intro/melody/outro) but a NEW seed every press (guarantee #1)."""
    model = get_model()
    model.set_generation_params(
        duration=SECTION_DURATIONS[section],
        temperature=0.9 if section == "melody" else 0.7,
        top_k=250, top_p=0.0,
    )
    torch.manual_seed(seed % (2**32))   # torch seeds must fit in 32 bits
    wav = model.generate([prompt])
    out_path = f"/tmp/section_{section}_{seed}"
    audio_write(out_path, wav[0].cpu(), model.sample_rate, strategy="loudness", loudness_compressor=True)
    return out_path + ".wav"
```

---

## Structure Stitcher v2 - Hybrid Mix

```python
# stitcher.py
from pydub import AudioSegment
import pyloudnorm as pyln
import soundfile as sf

CROSSFADE_MS = 1500
TARGET_LUFS = -14.0

def mix_with_sample_bed(musicgen_wav_path: str, sample_bed: AudioSegment,
                         sample_gain_db: float = -5.0) -> AudioSegment:
    mg = AudioSegment.from_wav(musicgen_wav_path)
    bed = sample_bed.apply_gain(sample_gain_db)
    if len(bed) < len(mg):
        bed += AudioSegment.silent(duration=len(mg) - len(bed))
    else:
        bed = bed[: len(mg)]
    return mg.overlay(bed)

def stitch_sections(mixed_segments: list[AudioSegment], output: str = "/tmp/final_track.wav") -> str:
    combined = mixed_segments[0]
    for seg in mixed_segments[1:]:
        combined = combined.append(seg, crossfade=CROSSFADE_MS)

    tmp = "/tmp/pre_norm.wav"
    combined.export(tmp, format="wav")
    data, rate = sf.read(tmp)
    meter = pyln.Meter(rate)
    loudness = meter.integrated_loudness(data)
    normalized = pyln.normalize.loudness(data, loudness, TARGET_LUFS)
    sf.write(output, normalized, rate)
    return output
```

---

## FastAPI Backend v2

```python
# main.py
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
import shutil, uuid, random
from pathlib import Path

from preprocessing import extract_zip, preprocess_audio
from feature_extraction import extract_features, aggregate_library
from pop_baseline import load_pop_prior, blend_features
from fingerprint import compute_fingerprint
from variation_engine import new_session_seed, build_variation
from sample_library import index_sample_pack
from sample_arranger import build_sample_bed, semitone_offset
from prompt_builder import build_prompt
from generator import generate_section
from stitcher import mix_with_sample_bed, stitch_sections

app = FastAPI()
UPLOAD_DIR = Path("/tmp/uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.post("/generate")
async def generate(library_zip: UploadFile = File(...), sample_pack_zip: UploadFile = File(...)):
    session_dir = UPLOAD_DIR / str(uuid.uuid4())
    session_dir.mkdir()

    # ---- Library: ANALYSIS ONLY ----
    lib_path = session_dir / "library.zip"
    with open(lib_path, "wb") as f:
        shutil.copyfileobj(library_zip.file, f)
    audio_files = extract_zip(str(lib_path), str(session_dir / "raw"))
    chunk_dir = session_dir / "chunks"; chunk_dir.mkdir()
    chunks = [c for af in audio_files for c in preprocess_audio(af, str(chunk_dir))]
    personal = aggregate_library([extract_features(c) for c in chunks[:50]])
    blended = blend_features(personal, load_pop_prior())
    fingerprint = compute_fingerprint(blended)

    # ---- Sample pack: RAW MATERIAL ----
    pack_path = session_dir / "samples.zip"
    with open(pack_path, "wb") as f:
        shutil.copyfileobj(sample_pack_zip.file, f)
    sample_pool = index_sample_pack(str(pack_path))   # cache by ZIP hash in production

    # ---- Variation: fresh every press ----
    session_seed = new_session_seed()
    variation = build_variation(session_seed)
    rng = random.Random(session_seed)

    mixed_sections = []
    for section in ("intro", "melody", "outro"):
        bed, roles_used = build_sample_bed(sample_pool, section, blended.bpm, blended.key, rng)
        prompt = build_prompt(blended, section, fingerprint, variation, roles_used)
        mg_wav = generate_section(prompt, section, seed=session_seed)
        mixed_sections.append(mix_with_sample_bed(mg_wav, bed))

    final_path = str(session_dir / "track.wav")
    stitch_sections(mixed_sections, output=final_path)
    return FileResponse(final_path, media_type="audio/wav", filename="generated_track.wav")
```

---

## React Frontend v2

Two dropzones instead of one - the library and the sample pack are visually distinct so
the user understands they're different kinds of input (taste vs. raw material).

```jsx
// App.jsx (relevant excerpt)
import { useState } from "react";
import { useDropzone } from "react-dropzone";
import axios from "axios";

function Dropzone({ label, onFile }) {
  const { getRootProps, getInputProps } = useDropzone({
    accept: { "application/zip": [".zip"] },
    maxFiles: 1,
    onDrop: ([file]) => onFile(file),
  });
  return (
    <div {...getRootProps()} className="dropzone">
      <input {...getInputProps()} />
      <p>{label}</p>
    </div>
  );
}

export default function App() {
  const [library, setLibrary] = useState(null);
  const [samplePack, setSamplePack] = useState(null);
  const [audioUrl, setAudioUrl] = useState(null);

  const generate = async () => {
    const form = new FormData();
    form.append("library_zip", library);
    form.append("sample_pack_zip", samplePack);
    const res = await axios.post("/generate", form, {
      responseType: "blob",
      headers: { "Content-Type": "multipart/form-data" },
    });
    setAudioUrl(URL.createObjectURL(res.data));
  };

  return (
    <div>
      <Dropzone label="Drop your 30-40 song library ZIP" onFile={setLibrary} />
      <Dropzone label="Drop your sample pack ZIP (bass/guitar/drums/etc.)" onFile={setSamplePack} />
      <button disabled={!library || !samplePack} onClick={generate}>Generate</button>
      {audioUrl && <audio controls src={audioUrl} />}
    </div>
  );
}
```

---

## Verifying the Guarantees

Quick manual/automated checks worth running before calling this done:

```python
# Guarantee #1: same inputs, different output every press
fp = compute_fingerprint(blended)
seed_a, seed_b = new_session_seed(), new_session_seed()
assert seed_a != seed_b                                   # practically guaranteed by secrets.randbits
var_a, var_b = build_variation(seed_a), build_variation(seed_b)
assert var_a != var_b                                      # decorations differ -> prompt differs -> audio differs

# Guarantee #2: changed library -> changed fingerprint -> changed anchor/prompt
fp_a, fp_b = compute_fingerprint(blended_library_a), compute_fingerprint(blended_library_b)
assert fp_a != fp_b
# anchor_index could theoretically collide for two different fingerprints (mod-N),
# which is why the prompt also carries the libraries' literal (and very likely
# different) numeric bpm/key/energy on top of the anchor word.
```

For a manual sanity check: generate twice from the same pair of ZIPs and confirm the
two WAVs differ audibly (guarantee #1); swap in a library with a noticeably different
BPM/key and confirm the new track sounds different in tempo/tonality, not just by luck
(guarantee #2).

---

## Generation Quality Tuning

| Parameter | Conservative | Creative |
|---|---|---|
| `temperature` | 0.6 | 1.0 |
| `top_k` | 100 | 500 |
| `top_p` | 0.0 (disabled) | 0.95 |
| `sample_gain_db` (sample bed under MusicGen) | -3 dB (samples dominate) | -10 dB (MusicGen dominates) |

- Start at `temperature=0.85, top_k=250` for balanced output.
- `sample_gain_db` controls how "personal-sample-driven" vs. "MusicGen-driven" the track
  feels - push it toward 0 dB if the user's sample pack should be clearly recognizable,
  more negative if MusicGen's lead should carry the track and the samples are just texture.
- Keep crossfade at 1.0-2.0s; shorter sounds abrupt, longer sounds muddy.

---

## Common Pitfalls

| Problem | Root Cause | Fix |
|---|---|---|
| Same press, same output (v1 bug) | Hardcoded `seed=42` everywhere | Always draw from `variation_engine.new_session_seed()`, never hardcode |
| Two different libraries sound identical | 4-bucket coarse descriptors absorbed real differences | Use literal numeric bpm/jitter + fingerprint anchor word, not buckets |
| Fingerprint changes on re-uploading the *same* ZIP | Float noise in MFCC across re-extraction runs | Round/quantize features before hashing (see `fingerprint.py` precision constants) |
| Bare-key filenames (`"... - A.wav"`) misread as having a scale | Assuming Maj/Min is always present | `BARE_KEY_RE` fallback leaves `scale=None` - mode genuinely unspecified |
| Wet/Dry pair both get picked, doubling that one sound | Treating filename variants as two independent samples | Dedupe by base name before ranking; treat variant as a pickable attribute, not a separate asset |
| Time-stretching a kick/snare/clap sounds broken | Stretching a transient like it's a loop | Only stretch `LOOPABLE_ROLES`; one-shots are placed on the grid untouched |
| Output ships audio chopped from the personal library | Conflating the analysis-only ZIP with the raw-material ZIP | Library ZIP only ever reaches `feature_extraction.py`; only the sample pack ZIP reaches the arranger |
| `pydub`/`AudioSegment` throws cryptic errors | `ffmpeg` binary not installed/not on PATH | Install ffmpeg system-wide |
| Loudness jumps at crossfades | Mismatched RMS between sections | LUFS-normalize *after* the full mix, not per-section |
| Generation hangs / OOM | No GPU, model too large for available VRAM | Force `musicgen-small` on CPU, warn the user it takes a few minutes |

---

## Dataset & Sample Pack Resources

| Resource | Use | Notes |
|---|---|---|
| **FMA-small** | Pop feature prior for `pop_baseline.py` | [github.com/mdeff/fma](https://github.com/mdeff/fma) |
| **User's Library ZIP** | Fingerprinting only | Never sampled directly - see [Two Inputs, Two Jobs](#two-inputs-two-jobs) |
| **User's Sample Pack ZIP** | Real audio material | Cymatics/Splice/Loopmasters-style construction kits are explicitly licensed for this; verify the specific pack's license terms still cover the user's intended use (personal vs. commercial release) before shipping |

---

## Deployment Notes

- **Local dev**: `uvicorn backend.main:app --reload` + `npm run dev`
- **GPU server**: Docker with an `nvidia/cuda` base image; mount MusicGen weights.
- **Estimated end-to-end time** (single A100): library preprocessing ~40s, feature
  extraction ~15s, sample indexing ~5s (cached after first run), MusicGen (3 sections)
  ~25s, sample rendering/mixing ~10s. Total ~95s.
- Cache the MusicGen model in memory across requests (`_model` singleton).
- Cache the sample pack index by ZIP content hash - re-indexing on every request is
  wasted work since the same pack gets reused across many generations.