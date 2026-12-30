# Rendering

```bash
python -m studio render my_song --preset final
```

Stop it at any time with Ctrl+C. The same command continues where it stopped.

| Preset | Size | Samples | For |
|---|---|---|---|
| preview | a third | 6 | storyboard, checks |
| draft | half | 6 | watching the timing |
| final | full | 4 + denoising | delivery |
| premium | full | 24 + motion blur | delivery, with a graphics card |

Useful options: `--shots 010,030`, `--frames mid`, `--frames every:10`, `--frames 40:80`, `--workers 2 --threads 2`, `--time-limit 3600` (seconds), `--device cpu`, `--set '{"spp": 16}'`.

`status my_song` shows progress and seconds per frame. `redo my_song 030 --frames 12:20` renders some frames again. `clean my_song` lists frames of outdated shot versions.

## How it works

All workers share the output folder. A worker takes a frame by creating a lock file, writes the picture elsewhere, checks it, and moves it in. So:

- a crash or power cut costs only the frames in progress,
- a damaged file is found and rendered again,
- a frame that fails three times is reported and the rest goes on,
- several computers that see the same folder can work together. On each: `python -m studio render my_song`. This is tested with several processes on one computer, not yet with separate computers.

Each shot folder carries a fingerprint of everything that affects its picture. Change one shot and only that shot renders again. Titles, glow, fades and transitions are applied afterwards and never need rendering.

## Keeping finished shots safe

A cloud computer can disappear in the middle of a long render. Store finished shots somewhere else:

```bash
python -m studio reels my_song --keep /path/to/safe/folder
```

Each shot becomes one small file with all its finished frames, compressed so gently that no difference is visible (`--lossless` for none at all). `--restore` brings the frames back; reels of older versions of a shot are never used. `produce --keep` does both by itself: it restores at the start and stores every 45 minutes.

## Several computers without a common folder

Give each its share. Shares have about the same number of frames and are the same on every computer:

```bash
python -m studio produce my_song --part 1/4 --keep reels
```

Then put the reels of all parts into one folder and run `produce` there without `--part`; it restores all frames, renders what is missing and finishes the film. All computers need the same version of the project.

## Speed, measured

Processor Xeon 2.3 GHz with 4 cores, no graphics card, 1920×1080:

| Setting | Seconds per frame | Difference from a 32-sample reference (0–255) |
|---|---|---|
| 1 sample | 7.4 | 4.41 |
| **final, 4 samples** | **20.2** | **2.69** |
| 32 samples | 152.3 | 0 |

Things tried and rejected because the picture got visibly worse or darker for little time: fewer bounces, approximated indirect light, no light tree.

What this means for a 2:30 film (4,500 frames) on this processor: about 25 hours or more. The earlier Beep Beep film took 7 h 25 min with much simpler characters and sets. **The target of one to two hours is not reached on a processor and has not been tested on a graphics card.** The engine is prepared for one: with a supported card `--device auto` uses it. Measure your computer with:

```bash
python -m studio bench my_song --presets final
```

## Render engines compared

Cycles is used: it is the only engine available here that gives soft indirect light, skin and hair of this quality. Eevee needs a graphics card or display and could not be run on this computer.
