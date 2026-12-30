# Installation

## What you need

- Windows, macOS or Linux, 64 bit, 8 GB of memory (16 GB recommended), 5 GB of free disk space
- Python **3.13** (Blender's Python module exists only for this version)
- ffmpeg with ffprobe
- A graphics card is optional. NVIDIA, AMD, Intel and Apple cards are used automatically if Blender supports them.

It was developed and tested on Linux. Windows and macOS use the same Python packages but have not been tested yet.

## One command (Linux and macOS)

```bash
bash tools/setup.sh
```

It installs ffmpeg and missing system libraries if it may (Linux as root), creates `.venv`, installs all packages and checks the computer. The steps below do the same by hand and are the way for Windows.

In a Claude Code cloud session the network settings must allow the Python package index and, for word recognition, `huggingface.co`. Without recognition the studio still works: give it the lyrics or let the mouths follow the voice.

## Steps

Get ffmpeg. On Ubuntu or Debian:

```bash
sudo apt-get install -y ffmpeg
```

(macOS: `brew install ffmpeg`. Windows: `winget install ffmpeg`.)

In the project folder, create a private Python environment and install the studio into it:

```bash
python3.13 -m venv .venv
```

```bash
. .venv/bin/activate
```

(Windows: `.venv\Scripts\activate`)

```bash
pip install -e ".[voice,test]"
```

Without singing voices and word recognition, `pip install -e .` is enough.

Optional: download the free singing voices (about 330 MB). Word recognition downloads its own model (about 140 MB for English, 480 MB for difficult songs and other languages) the first time it is used.

```bash
python -m studio voices
```

Check the computer:

```bash
python -m studio doctor
```

It ends with `Ready.` when nothing required is missing.

## Test the installation

Fast tests, a few minutes:

```bash
python -m pytest -m "not slow"
```

Everything, including real renders:

```bash
python -m pytest
```

## Settings

Copy `studio.toml.example` to `studio.toml` and change what you need. Environment variables win over the file.

| Setting | In studio.toml | Environment variable | Default |
|---|---|---|---|
| Finished frames and films | `[paths] output` | `STUDIO_OUTPUT` | `output` in the current folder |
| Downloads | `[paths] cache` | `STUDIO_CACHE` | `~/.cache/animation-studio` |
| Voice model folder | | `STUDIO_VOICES` | inside the cache |
| More characters and movements | | `STUDIO_LIBRARY` | none |
| Another settings file | | `STUDIO_CONFIG` | `studio.toml` in the current folder |
| Film size and frame rate for new shows | `[render] width, height, fps` | | 1920, 1080, 30 |
| Quality, processes, threads | `[render] preset, workers, threads` | | final, automatic |
| Loudness and peak | `[export] lufs, true_peak` | | −14, −1 |

## Packages

| Package | For | Licence |
|---|---|---|
| bpy 5.3.1 | Blender as a Python module | GPL-3.0 |
| numpy, scipy, scikit-image, pillow | mathematics, surfaces, pictures | BSD, HPND |
| soundfile, pyloudnorm | sound files, loudness | BSD, MIT |
| pyworld | pitch and timing of voices | MIT |
| onnxruntime, phonemizer, espeakng-loader | singing voice | MIT, GPL-3.0 |
| faster-whisper | recognising words | MIT |

Blender's licence covers the program, not the films made with it: they belong to you.
