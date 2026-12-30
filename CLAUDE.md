# Working on this project

Read this first. It is the context a new chat or developer needs to continue without earlier conversations.

## MAKE A VIDEO

When the owner gives a song and says "make a video", you are the director and this studio is your crew. Do all of this without asking back; only money, publishing and rights need the owner.

1. **Install** (once per computer or cloud session, a few minutes):

   ```bash
   bash tools/setup.sh
   ```

   Afterwards use `.venv/bin/python -m studio ...` wherever a manual says `python -m studio ...`. If the package server or the word recogniser is blocked by the network, say so; without the recogniser ask for the lyrics or go on without words.

2. **Listen and plan.** The song file is kept unchanged; the studio works on a copy.

   ```bash
   python -m studio produce song.mp3 --title "The Title" --until plan
   ```

   Read `shows/<name>/words.json`. Recognised words of a dense mix are wrong in about one of three places: correct them (`--words`, or better the real text with `--lyrics`). For singing in another language add `--language`.

3. **Direct.** Read `shows/<name>/STORYBOARD.md` and the last films in `shows/`. Then write your own `brief.json`: what is this song about, who is the hero, what do they want, what goes wrong, how does it end, which place and light, which two or three moments must be special? All keys are in [docs/PRODUCTION_GUIDE.md](docs/PRODUCTION_GUIDE.md#the-brief). No two films may look alike: other children, places, story and light than last time. Mimi and Leo only when they fit.

   ```bash
   python -m studio produce the_title --brief brief.json --until pictures
   ```

   This plans again, builds every shot without rendering, corrects faults by itself and makes one small picture per shot.

4. **Look.** Open the storyboard picture and `shows/<name>/PRODUCTION.md`. Look at every new character close up (`python -m studio preview omar --size close --out omar.png`): sweet, friendly, never frightening. Repair what you do not like in the brief or in `show.json` and run the same command again; only changed shots are checked again.

5. **Render.** Tell the owner the forecast honestly: without a graphics card a film of 2:30 takes about a day on 4 cores. A cloud session can end earlier and has no folder that outlives it: commit `shows/<name>/` before the render, store finished shots with `--keep`, and hand the reels to the owner as files from time to time. The same folder given again brings them back. Run it in the background and look at it from time to time.

   ```bash
   python -m studio produce the_title --keep /path/to/safe/folder
   ```

   Several computers or sessions: the same command with `--part 1/4`, `--part 2/4` and so on; collect the reels in one folder and run it once more without `--part`. Do not change code in `studio/` while a film renders.

6. **Check and deliver.** The command looks at every frame, repeats damaged ones, exports and validates. Look at the contact sheet yourself, then give the owner the film, the cover picture and `youtube.txt`, and name everything that is still open in `PRODUCTION.md`. Never publish. Save `shows/<name>/` and new files in `library/characters/` in the repository, but no frames, films or reels, and the song only if the owner has the rights to it.

If anything stops, run the same command again: it goes on where it was. `python -m studio produce the_title --again plan` repeats a stage.

## What this is

A reusable studio for premium 3D children's music videos. The aim is to build and own a production engine, not to make one video. The quality target is to outclass the best-known nursery-rhyme channels; that is a target, never a claim. Characters, music and designs must be original.

## Rules that always apply

They are explained in [docs/PROJECT_RULES.md](docs/PROJECT_RULES.md).

1. No spending, no paid accounts, no graphics-card rental and no paid services without the owner's approval.
2. Approved assets are never overwritten or deleted. The original Mimi and Leo live in `legacy/`; the studio versions are candidates until the owner approves them.
3. Never call something working, faster or better without having tested it. Report failures plainly.
4. No copyrighted voices, music or designs. Never imitate another channel's characters or songs.
5. No secrets, personal data, rendered films or caches in the repository.
6. Every change goes into [CHANGELOG.md](CHANGELOG.md).

## How to work

- The one entry point is `python -m studio`. Start with `python -m studio doctor`. A whole film is `python -m studio produce song.mp3`.
- A film is one JSON file: `shows/<name>/show.json`. All times in it are in beats.
- Units are metres, Z is up, characters look towards −Y (the camera), and a character's left hand is on +X.
- All audio functions take and return 48 kHz samples unless they say otherwise.
- After changing code run the tests that belong to it (`python -m pytest tests/test_<module>.py`), then look at a rendered picture. Numbers alone have missed visible faults more than once.
- A change in `studio/core`, `characters`, `animation`, `environments`, `camera`, `lighting`, `render/scene.py` or `render/settings.py` makes every shot of every film render again. For a long render, copy the project folder and render from the copy.
- `Human.used` and `Human.covered` say which skin vertices are visible. The base mesh also holds invisible helper vertices (from index 13380); a check that includes them gives false alarms.

## Where to look

| Question | File |
|---|---|
| First film, for the owner | QUICK_START.md |
| Everything in simple words, tested state of each module, carrying a film to a new session | docs/COMPLETE_USER_MANUAL.md |
| How the modules fit together | docs/ARCHITECTURE.md |
| Making a film | docs/PRODUCTION_GUIDE.md |
| Adding a module, set, clip or check | docs/EXTENDING.md |
| Something is broken | docs/TROUBLESHOOTING.md |
| What exists and its licences | docs/ASSETS.md |
| What is missing | docs/LIMITS_AND_ROADMAP.md |
