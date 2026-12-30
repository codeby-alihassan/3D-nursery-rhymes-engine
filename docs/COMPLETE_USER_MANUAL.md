# Complete user manual

Animation Studio 1.2.0, repository `3D-nursery-rhymes-engine`. Written after an inspection of the whole project on 30 December 2026: all source files, settings, tests and manuals were read, and the commands were tried as far as possible without rendering anything.

You do not need to be a programmer to use this manual. In a hurry? Read [QUICK_START.md](../QUICK_START.md) first and come back when you need more.

**Contents**

1. [The truth in one minute](#1-the-truth-in-one-minute)
2. [Words used here](#2-words-used-here)
3. [Map of folders and files](#3-map-of-folders-and-files)
4. [The production line](#4-the-production-line)
5. [Using the studio in a new Claude chat](#5-using-the-studio-in-a-new-claude-chat)
6. [How the studio decides](#6-how-the-studio-decides)
7. [The brief: your wishes in one file](#7-the-brief-your-wishes-in-one-file)
8. [The engine, module by module](#8-the-engine-module-by-module)
9. [The library, and how to add to it safely](#9-the-library-and-how-to-add-to-it-safely)
10. [Speed, computers and limits](#10-speed-computers-and-limits)
11. [When something goes wrong](#11-when-something-goes-wrong)
12. [All commands](#12-all-commands)
13. [Weak points found by the inspection](#13-weak-points-found-by-the-inspection)

## 1. The truth in one minute

The studio takes a song and turns it into a planned, animated, rendered, checked and exported 3D film. All parts exist. **They have not yet made a whole film together in one go.**

| Question | Answer |
|---|---|
| How many films has this studio finished completely? | **One**: "Good Morning, Farm!", 21.8 seconds, 653 frames, 1920×1080. All 223 automatic checks passed. It was planned by hand and made with a version before 1.2.0. |
| And the other example films? | Planned completely, but not finished. "Puddle Parade" stopped at 308 of 429 frames, "Barnyard Boogie" at 183 of 389. "Big Red Bus" has test pictures only. They stopped because the owner ended all rendering. |
| And the 2:30 film "Beep Beep Farm Dance"? | That film is complete, but the **old** scripts in `legacy/` made it. For the new studio only its plan exists (52 shots). |
| Has `produce`, the one command for everything, made a film? | **No.** Its stages from song to scene check were run for real. Its stages from render to export were only tried with stand-ins for Blender and the video encoder. |
| Is a graphics card supported? | It is prepared, but was **never tried**. |
| Do several computers work together? | The division of work is checked. It was **never tried** with separate computers. |
| How long does a 2:30 film take? | An estimate from measured frames: **24 to 38 hours** on a 4-core computer without a graphics card. |

So the next real step is one complete film, watched by a person at every stop. Start with a short song or a short version of a song.

In this manual every part has one of three marks:

- **Proven**: it worked in the finished film.
- **Tested**: automatic tests, measurements or single pictures confirm it, but no finished film does.
- **Unproven**: the code exists, but it never ran under real conditions.

## 2. Words used here

| Word | Meaning |
|---|---|
| Frame | One single picture. A film shows 30 per second. |
| Shot | One piece of film between two cuts, usually 2 to 6 seconds. |
| Render | Calculating the frames. This takes nearly all the time. |
| Beat | One tap of your foot to the music. All times in a film plan are beats. |
| Show file | `show.json`, the complete plan of one film: who, where, what, when. |
| Brief | `brief.json`, a short list of your wishes. Optional. |
| Clip | One movement, for example "wave" or "jump". |
| Preset | A quality level: `draft`, `final` or `premium`. |
| Reel | One small file that keeps the finished frames of one shot safe. |
| Repository | The project folder on GitHub. |
| Commit, push | Saving changes in the project, and sending them to GitHub. |
| Session | One Claude Code chat with its own temporary computer. |

## 3. Map of folders and files

### The project

| Place | What is in it | May you change it? |
|---|---|---|
| `QUICK_START.md` | The shortest way to a first film | |
| `README.md` | Overview and index of all manuals | |
| `CLAUDE.md` | Instructions that every new Claude chat reads by itself, with the MAKE A VIDEO steps | Only on purpose |
| `CHANGELOG.md` | Record of every change | Add to it |
| `pyproject.toml` | Name, version and exact list of the software packages | No |
| `studio.toml.example` | Template for your settings. Copy it to `studio.toml` to change size, frame rate, folders or loudness | Copy it |
| `studio/` | The engine: 79 program files, explained in [chapter 8](#8-the-engine-module-by-module) | Not during a render |
| `library/characters/` | One small text file per additional character | Yes, add files |
| `library/clips/` | Movements written as text files | Yes, add files |
| `library/base_human/` | The body from which all people are built (public domain) | No |
| `library/fonts/` | Free fonts for titles | |
| `shows/` | One folder per film | Yes |
| `legacy/beep-beep-farm-dance/` | The old film: scripts, approved original Mimi and Leo, storyboards | **Never** |
| `tests/` | 208 automatic test functions in 14 files | No |
| `tools/setup.sh` | Installs everything | |
| `tools/build_base_human.py` | Made the base body once. You do not need it. | |
| `docs/` | The manuals. The index is in [README](../README.md) | |

### The folder of one film

If you call a film "My Song", the studio creates `shows/my_song/`:

| File | What it is |
|---|---|
| `production.json` | The memory: which stages are done, your options, the last error |
| `audio/original.mp3` (or `.wav` ...) | An untouched copy of your song |
| `audio/song.flac`, `audio/guide.flac` | The edited song, and the voice filtered out of it for the mouths. Not sent to GitHub |
| `analysis.json` | Tempo, beats, sections, energy |
| `words.json` | Every sung word with its time, and the mouth movements |
| `show.json` | **The plan of the film.** Everything can be changed here |
| `STORYBOARD.md` | The same plan, readable |
| `checks.json` | Results of the scene check |
| `PRODUCTION.md` | **The report**: what was done, what is still open |
| `earlier/` | Older plans. Nothing is thrown away |

### The results

Pictures and films go to `output/`, in a folder named after the film with hyphens. This folder is never sent to GitHub.

| Place | What it is |
|---|---|
| `output/my-song/storyboard/storyboard.png` | One small picture per shot, to look at before the render |
| `output/my-song/final/` | The rendered frames, one folder per shot |
| `output/my-song/final/contact_sheet.png` | Overview of the rendered film |
| `output/my-song/final/frames.md`, `qc.md` | Quality reports |
| `output/my-song/final/logs/` | Messages of the render programs |
| **`output/my-song/delivery/`** | **The finished film**, the cover picture, the upload text and the check results |

`output/` is created in the folder in which you start the command. Always start in the project folder.

## 4. The production line

```
 YOUR SONG  (+ optional: lyrics, brief)
     |
     v
 1 song ........ trims silence, sets loudness        automatic
 2 analysis .... tempo, beats, sections              automatic
 3 words ....... what is sung, and when              automatic
     |            >>> YOU: correct wrong words
 4 characters .. new child, or your chosen cast      automatic
 5 plan ........ story, places, shots, cameras       automatic
     |            >>> YOU: read the storyboard, give a brief
 6 check ....... builds every shot, repairs faults   automatic
 7 sound ....... loudness, clipping, length          automatic
 8 pictures .... one small picture per shot          automatic
     |            >>> YOU: look at every picture, say "go"
 9 render ...... all frames (many hours)             automatic
10 inspect ..... looks at every frame, repeats bad   automatic
11 export ...... film, cover picture, upload text    automatic
12 report ...... what was done, what is open         automatic
     |
     v
 YOU: watch the film, confirm the rights, upload to YouTube
```

All twelve stages belong to one command, `produce`. Each one is remembered. If you stop, or something fails, the same command continues at the right place.

| Stage | Reads | Writes | Time, 4 cores |
|---|---|---|---|
| song | your file | `audio/` | under a minute |
| analysis | edited song | `analysis.json` | under a minute |
| words | edited song, your lyrics | `words.json` | a minute or more |
| characters | theme, brief | `library/characters/` | seconds |
| plan | all of the above, earlier films | `show.json`, `STORYBOARD.md` | seconds |
| check | `show.json` | `checks.json`, repaired `show.json` | about 20 s per shot (measured: 18 min for 51 shots) |
| sound | edited song | findings in the report | seconds |
| pictures | `show.json` | `storyboard.png` | about 19 min for 52 shots (measured) |
| render | `show.json` | frames | hours, see [chapter 10](#10-speed-computers-and-limits) |
| inspect | frames | `frames.md`, contact sheet | minutes |
| export | frames, song | `delivery/` | minutes |
| report | everything | `PRODUCTION.md` | seconds |

The first six stages of a 14-second test song took 66 seconds together. Times without "measured" are estimates.

**The studio never asks for approval in the middle.** `produce` without `--until` runs from the song to the finished film. That is why this manual always uses `--until`: it stops so that you can look.

**Only you can do this:** give the song and own the rights to it, judge whether faces and pictures are beautiful, decide on money, approve new versions of Mimi and Leo, watch the finished film, and upload it. The studio never uploads anything.

## 5. Using the studio in a new Claude chat

### Step 1: connect GitHub (once)

1. Open [claude.ai/code](https://claude.ai/code) and sign in.
2. When it asks you to connect GitHub, continue to GitHub and approve.
3. Install the Claude GitHub App on the account that owns the repository, if it asks. For a **private** repository this is required: [install the app](https://github.com/apps/claude/installations/new).

If something is missing later, [claude.ai/connect-github](https://claude.ai/connect-github) repairs the connection.

### Step 2: open the project

Start a new session and choose the repository `3D-nursery-rhymes-engine` in the repository selector near the message box. Claude gets a fresh copy and reads `CLAUDE.md` by itself. A repository can only be chosen at the start, so if you forgot it, start a new session.

The session's network settings must allow package managers (this is the usual setting) and `huggingface.co`, from which the word recogniser is downloaded. The download may also use `us.aws.cdn.hf.co`. Without these two addresses the studio still works, but you must supply the lyrics.

### Step 3: write this message

Attach the song file and write:

> MAKE A VIDEO from the attached song. The title is "My Song". Install the studio, plan the film and stop after the pictures. Do not start the long render until I say "go". Do not put the song on GitHub.

If you have the real lyrics, paste them into the same message. This is the best single thing you can do for the quality: the planner understands the song through its words.

Claude can do everything below for you. The commands are listed so that you can check what it does, or work on your own computer.

### Step 4: install

In the project folder:

```bash
bash tools/setup.sh
```

This needs Python 3.13 and installs Blender as a Python package (about 350 MB), all other packages and, on Linux with administrator rights, ffmpeg. It ends with `Ready.` This was run completely on Linux. macOS and Windows were never tried; the steps for Windows are in [INSTALLATION](INSTALLATION.md).

In every new terminal window, activate the studio first:

```bash
. .venv/bin/activate
```

A Claude chat can write `.venv/bin/python -m studio` instead of `python -m studio`; it means the same.

On your own computer, get the project once before you install:

```bash
git clone https://github.com/codeby-alihassan/3D-nursery-rhymes-engine.git
```

### Step 5: where the song and the lyrics go

- **Song:** any place **outside** the project folder. MP3, WAV and other formats work. The studio copies it to `shows/my_song/audio/original.mp3` and never changes your file.
- **Lyrics:** a plain text file such as `lyrics.txt`, one sung line per line, also outside the project folder.

> **Warning.** The repository is public at the moment, and nothing stops the copied song from being published: `.gitignore` protects only the edited song, not `original.mp3`. Several other files of the film, such as `words.json` and `show.json`, contain the lyrics. Either make the repository private (GitHub: Settings, General, Danger Zone, Change visibility), or use only the commands of step 9.

### Step 6: listen and plan

```bash
python -m studio produce my_song.mp3 --title "My Song" --until plan
```

With your lyrics, which is better:

```bash
python -m studio produce my_song.mp3 --title "My Song" --lyrics lyrics.txt --until plan
```

For another language add for example `--language es`. To try a short version first, add `--seconds 30`: the studio looks for a musical place to cut, and says so if it finds none.

Now read two files: `shows/my_song/words.json` (are the words right?) and `shows/my_song/STORYBOARD.md` (is this the story you want?). In a dense mix the recogniser understands only about two of three words.

Wrong words? Give the real text and continue with the film's name:

```bash
python -m studio produce my_song --lyrics lyrics.txt --until plan
```

### Step 7: give your wishes, then look

Write a brief ([chapter 7](#7-the-brief-your-wishes-in-one-file)), or let Claude write it, and go on:

```bash
python -m studio produce my_song --brief brief.json --until pictures
```

This plans again with your wishes, builds every shot, repairs faults and makes one small picture per shot.

Look at:

1. `output/my-song/storyboard/storyboard.png`: every shot in order. Does the story make sense without sound?
2. `shows/my_song/PRODUCTION.md`: the section "Still open".
3. Every new character, close up (here for a child called Omar; the names are in `PRODUCTION.md`):

```bash
python -m studio preview omar --size close --out omar.png
```

To change something, tell Claude in your own words, for example "in shot 030 use the beach" or "the new child should have curly hair". Claude edits `show.json` or the brief. Then run the same command again: only what changed is done again.

### Step 8: render

Say "go", or start it:

```bash
python -m studio produce my_song --keep /path/to/safe/folder
```

`--keep` stores finished shots as reels in a second folder every 45 minutes, and brings them back when needed. Always use it. On your own computer choose a folder on another disk.

How far is it?

```bash
python -m studio status my_song
```

### Step 9: save, stop, continue

**Stop** at any time with Ctrl+C, or simply switch the computer off. Only the frames in progress are lost.

**Continue** with the same command:

```bash
python -m studio produce my_song --keep /path/to/safe/folder
```

**In a cloud session** the computer pauses after a few minutes without activity and can later disappear, with everything that was not handed to you. So before a long render, save the film as two small files outside the project:

```bash
python -m studio backup shows/my_song --to ../safe/my_song.zip
```

```bash
python -m studio backup library/characters --to ../safe/characters.zip
```

Ask Claude to send you both files and **download them**. They hold the song, the words, the plan, the corrections and new characters. Nothing goes to GitHub. Do it again after every change of the plan. Finished shots are not inside: ask Claude to send you the reels (the folder of `--keep`) from time to time.

**Continue in a new session.** Attach the two files and tell Claude to put them back:

```bash
unzip -n ../safe/my_song.zip -d shows
```

```bash
unzip -n ../safe/characters.zip -d library
```

```bash
python -m studio produce my_song --until check
```

> **Read the lines on the screen.** `[plan]` must say `done earlier`. If it does not, the studio has just made a **different** film, and frames you already have will not fit. Do not render. The cure takes one minute: [chapter 11](#the-film-was-planned-again-by-mistake).

This way was tested in a fresh copy of the project, even without the word recogniser: every stage up to the check said `done earlier`, and the plan was identical.

If you also have reels, put them into the folder that you give with `--keep` and start step 8 again. The studio takes over all shots that fit and renders only what is missing. (This part is tested with small pictures only.)

**Saving a film on GitHub.** The studio avoids repeating the last films, but it only knows films that are in the project. There are two cases:

- **The repository is private** (recommended): save the whole film folder.

```bash
git add shows/my_song library/characters
```

- **The repository is public:** the command below leaves out the sound (tested). The **words** of the song still go online, because `show.json`, `words.json` and other files contain them. Use it only if you may publish the lyrics. Otherwise keep the film in your two files and do not put it on GitHub.

```bash
git add shows/my_song library/characters ':!shows/my_song/audio'
```

Then, in both cases:

```bash
git commit -m "Plan of My Song"
```

```bash
git push
```

A cloud session usually works on its own branch. Ask Claude to bring the change into `main`, because the next chat starts from there.

### Step 10: collect the film

| What | Where |
|---|---|
| Film for YouTube | `output/my-song/delivery/my-song_youtube_1080p.mp4` |
| Cover picture | `output/my-song/delivery/my-song_thumbnail.jpg` |
| Title, description, chapters, lyrics, settings | `output/my-song/delivery/youtube.txt` |
| Proof that the files are in order | `output/my-song/delivery/delivery.json` |
| Report and open points | `shows/my_song/PRODUCTION.md` |

Watch the whole film once with sound and once without. In a cloud session, ask Claude to send you the files before you close the chat: `output/` exists only there.

## 6. How the studio decides

**Theme.** It counts words that belong to 14 themes (bedtime, morning, animals, rain, ocean, food, bath, school, travel, magic, winter, family, party, play). Words in the title count three times. Without understandable words it goes by the tempo. It does not understand irony or a story told between the lines.

**Characters.** Sung roles call fixed people: "mum" calls Rosa, "dad" Sam, "nana" Nana, "grandpa" Otto, "teacher" Amara, "farmer" Joe, "baby" Bo. The children are chosen for the theme; faces of recent films get fewer points. If you name nobody, one new child is invented for every film. Mimi and Leo appear only when they fit or when you ask.

**Animals.** Sung animals appear when they are sung, at most two in one shot. If three or more animals are sung, animals can carry the whole film.

**Places, light, weather.** Each theme has home places, places for a trip, fitting light and weather. Places of recent films get fewer points.

**Objects.** They come from the theme and the words. In some stories an object is the point, for example a lost teddy.

**Story.** Ten story arcs, each with a beginning, a middle, a turn and an ending: friends join one by one, a shy child becomes the star, something is lost and found, and so on. The arc is chosen from the words, the cast and what recent films told.

**Different films.** Theme, cast, place, story, clothes, season and dances change with the song. The same song with the same settings gives the same film; `--seed 2` gives another version. The studio remembers only the **last four** films in `shows/`, so they must be saved there. Honest limit: many songs about the same theme will still resemble each other unless you write a brief.

**No boring repetition inside a film.** A plan is measured against rules, up to four drafts are made and the best is kept:

- a face within 1.5 seconds, a change within 3 seconds;
- no shot shorter than 1.2 seconds, shots of 2 to 6.5 seconds on average;
- at most five cuts and three bursts of effects in any ten seconds;
- every cut changes shot size, angle or place;
- no way of placing the people in more than a third of the shots, or three times in a row.

**Picture and music together.** The plan counts in beats, not in seconds. Cuts fall on bars and phrases, movements start on the sung word that calls them ("jump" makes them jump), feet land on the beat.

**Mouths and words.** Each word is turned into sounds, each sound into one of 17 mouth shapes, at the measured time. Where no words are known, the mouth opens with every syllable that can be heard.

**Finding and repairing faults.** Three nets:

1. **Before the render**, every shot is built and measured without a picture: heads outside the frame, hidden faces, sliding feet, collisions, jerks. A fault is corrected gently, then firmly, and in the end the shot gets a plain arrangement. The best version stays.
2. **After the render**, every frame is examined: black, frozen, flickering, noisy, blurred. A damaged frame is rendered once more.
3. **At the end**, the finished video file is played through completely by the program and checked.

What stays open is written in `PRODUCTION.md`. The checks find technical faults. **They cannot tell whether a film is charming.** Only a person can.

## 7. The brief: your wishes in one file

A brief is optional, but it makes the film clearly more personal. In a chat, just say what you want; Claude writes the file. This is a complete example:

```json
{
 "title": "Little Red Kite",
 "theme": "play",
 "place": "park",
 "away": ["beach"],
 "light": ["morning", "golden"],
 "season": "spring",
 "cast": ["Omar", "zuri"],
 "characters": [{"name": "Omar", "who": "boy", "about": "a shy boy with a red kite"}],
 "story": {"name": "shy_star", "hero": "Omar"},
 "scenes": [
  {"from": 0, "to": 8, "cast": ["Omar"], "feel": "shy"},
  {"when": "fly so high", "move": "arms_up", "feel": "joy"}
 ]
}
```

- `characters` describes new children. Everybody else in `cast` must exist already.
- A scene is found by seconds (`from`, `to`) or by words that are sung (`when`).
- A wrong name stops the work at once, and the message lists the names that exist.

A kite does not exist in the library, so in this film it is only an idea in the text. The objects that exist are in [chapter 9](#9-the-library-and-how-to-add-to-it-safely). All keys are explained in the [PRODUCTION_GUIDE](PRODUCTION_GUIDE.md#the-brief).

## 8. The engine, module by module

"Needs" names the other parts a module cannot work without. The marks are explained in [chapter 1](#1-the-truth-in-one-minute).

### 8.1 Song and audio analysis

- **Files:** `studio/audio/analysis.py`, `studio/audio/io.py`
- **Does:** finds tempo, every beat, bars, sections (verse, chorus), energy and the places where somebody sings.
- **Receives:** a song file.
- **Produces:** `analysis.json`.
- **Needs:** ffmpeg for reading files.
- **State: Tested.** Measured 123.9 for a true tempo of 124, and 138.0 for 138. It is made for tempos from 60 to 200 with a steady beat. It has not yet carried a finished film.

### 8.2 Song editing and music timing

- **Files:** `studio/audio/edit.py`
- **Does:** cuts silence at the ends, sets the loudness, and on request shortens or lengthens the song at bar lines where the music matches.
- **Receives:** a copy of your song, the wished length.
- **Produces:** `audio/song.flac`. The original is never touched.
- **Needs:** analysis, voice tools.
- **State: Tested** with artificial songs. Listen to every cut in a real song.

### 8.3 Lyrics and word recognition

- **Files:** `studio/audio/lyrics.py`
- **Does:** listens with a free speech recogniser (Whisper) that runs on the computer itself, finds the time of every word, and throws away sentences that a recogniser invents. With your lyrics it places the real words on the voice.
- **Receives:** the edited song, optional lyrics, language.
- **Produces:** the words in `words.json`.
- **Needs:** a model from huggingface.co (about 140 MB for English, 480 MB for others), downloaded at the first use.
- **State: Tested** on two songs. About two of three words of a dense mix are right; 52 % and 73 % of the words were placed within a tenth of a second. Other languages were not tested in a film.

### 8.4 Story planning and creative direction

- **Files:** `studio/planning/treatment.py` (theme, cast, places, clothes), `brief.py` (your wishes), `director.py` (turns everything into shots)
- **Does:** decides what kind of film the song wants, then writes the complete shot list.
- **Receives:** analysis, words, brief, the last four films.
- **Produces:** `show.json`. The reasons for the decisions stand in it under `direction`.
- **Needs:** story arcs, stagings, hooks, the libraries of characters, clips and places.
- **State: Tested.** Many plans without mistakes, and single pictures of seven planned songs were looked at. No automatically planned film was ever finished.

### 8.5 Story arcs and storyboard

- **Files:** `studio/planning/story.py` (10 arcs), `staging.py` (16 ways to place people and camera), `hooks.py` (7 openings and the pace rules), `show.py` (the show file and its mistake finder)
- **Does:** gives the film a beginning, a turn and an ending, arranges every shot, and writes the readable storyboard.
- **Receives:** the draft of the shot list.
- **Produces:** the finished shots, `STORYBOARD.md`, and with the pictures stage `storyboard.png`.
- **Needs:** clips, characters, places.
- **State: Tested.** One picture of each staging was looked at. The ten arcs were read as text, never seen on a screen.

### 8.6 Character creation and management

- **Files:** in `studio/characters/`: `base.py` and `toon.py` (body and cartoon face), `face.py`, `hair.py`, `styles.py` (hairstyles, accessories), `wardrobe.py`, `outfits.py`, `folds.py` (clothes), `rig.py` (skeleton with 60 bones), `human.py` (puts a person together), `library/` (the cast)
- **Does:** builds a complete, dressed, movable person from a short description.
- **Receives:** a character sheet: a small text file in `library/characters/`, or Python for Mimi, Leo and Joe.
- **Produces:** a 3D person in Blender, built new for every shot.
- **Needs:** `library/base_human`, Blender.
- **State: Proven** for Mimi, Leo, Zuri and Kai. **Tested** for the other eleven: rendered and looked at, not in a finished film.

### 8.7 Mimi and Leo

- **Files:** `studio/characters/library/mimi.py`, `leo.py`. The approved originals: `legacy/beep-beep-farm-dance/`.
- **Does:** describes the two main children. All other people are built on their skull, skeleton and expressions.
- **Receives and produces:** as 8.6.
- **Needs:** all character files.
- **State: Proven** technically. **They are candidates: you have not approved the new versions yet.** Compare them in [CHARACTERS](CHARACTERS.md).

### 8.8 New character generation

- **Files:** `studio/characters/invent.py`
- **Does:** combines tested hair, clothes, bodies and colours into a new child or adult with a name. If somebody looks too much like an existing person, it draws again. It never replaces an existing character.
- **Receives:** the theme, or your wishes (girl or boy, age, name, description).
- **Produces:** a file in `library/characters/`.
- **Needs:** outfits, styles, the existing cast.
- **State: Unproven as pictures.** The descriptions are valid and one new person was measured in every shot of a film plan. Nobody has looked at the new faces yet. Always look at them first.

### 8.9 Facial expressions and emotions

- **Files:** `studio/characters/face.py` (what a face can do), `studio/animation/pose.py` (the controls), `studio/animation/clips.py` (12 emotions)
- **Does:** moves brows, lids, eyes, cheeks and mouth, and adds blinking.
- **Receives:** an emotion name and its beat, from the show file.
- **Produces:** animated face shapes.
- **Needs:** the character's face.
- **State: Proven.**

### 8.10 Mouth movement and lip-sync

- **Files:** `studio/audio/lipsync.py`, for pronunciation `studio/audio/speech.py`
- **Does:** turns words into sounds and sounds into 17 mouth shapes. Without words it follows the voice.
- **Receives:** words with times, or the filtered voice.
- **Produces:** the sound list in `words.json`, and from it the mouth curves.
- **Needs:** word recognition or lyrics, the voice filter in `voice.py`.
- **State: Proven** with the studio's own singer in the finished film. **Unproven** in a film with somebody else's song.

### 8.11 Body animation and movement

- **Files:** in `studio/animation/`: `clips.py` (70 movements), `performance.py` (joins movements, paths, looks), `ease.py`, `group.py` (dancing together), `bake.py` (writes it into the skeleton, swings hair and skirts)
- **Does:** plays movements on the beat, with soft changes between them and feet that stay on the ground.
- **Receives:** clip names with beats from the show file.
- **Produces:** the movement of every bone in every frame.
- **Needs:** skeleton, clock of the song.
- **State: Proven** for the movements of the finished film. **Tested** for the rest. The last corrections of elbows, twirls and steps were measured with numbers and not yet seen in pictures.

### 8.12 Animals, props and environments

- **Files:** `studio/characters/animals.py` (8 animals, 27 movements), in `studio/environments/`: `sets.py`, `places.py`, `rides.py` (15 places), `kit.py` (45 objects), `fx.py` (weather, confetti), `text.py`
- **Does:** builds everything around the children. All of it is calculated; nothing is downloaded.
- **Receives:** names, season, a number for variation.
- **Produces:** the 3D scene.
- **Needs:** materials in `studio/core/`.
- **State: Proven** for the farm with cow, sheep, pig, duck and chick. **Tested** for all other places and animals.

### 8.13 Camera positioning and movement

- **Files:** `studio/camera/__init__.py`
- **Does:** 8 shot sizes from very close to very wide and 14 moves. It frames the people by itself, whatever their height, and focuses on the face.
- **Receives:** size, move and angle of the shot, the positions of the people.
- **Produces:** the camera path.
- **Needs:** the finished movement of the people.
- **State: Proven** for the moves of the finished film, **tested** for the rest.

### 8.14 Lighting and rendering

- **Files:** `studio/lighting/__init__.py` (11 lights), `studio/render/scene.py` (puts a shot together), `studio/render/settings.py` (quality levels, graphics card)
- **Does:** lights the place and gives every person an own soft light. Blender's Cycles calculates the picture.
- **Receives:** the complete shot.
- **Produces:** one PNG picture per frame.
- **Needs:** Blender 5.3.1, and all modules above.
- **State: Proven** on a processor at the `final` level. `premium` and graphics cards are **unproven**.

### 8.15 Quality control and automatic correction

- **Files:** in `studio/qc/`: `stage.py` (10 checks before the render), `images.py` (8 checks of the frames), `sound.py` (8 checks of sound and timing), `report.py`; and `studio/planning/repair.py` (the corrections)
- **Does:** 26 automatic checks, see [QUALITY](QUALITY.md).
- **Receives:** the show file, the frames, the sound.
- **Produces:** reports, a contact sheet, a corrected `show.json`.
- **Needs:** the scene for its measurements.
- **State:** the checks are **proven** (223 results in the finished film), and every check has a test with a good and a bad example. The automatic correction is **tested**: in a plan of 51 shots, 45 were clean, 6 were corrected, none stayed open. Whether a corrected shot also looks better was not judged by eye.

### 8.16 Render management and continuing

- **Files:** `studio/render/engine.py`, `worker.py`, `reels.py`
- **Does:** gives the frames to several programs, checks each picture, tries a failed frame three times, restarts crashed programs, continues after a stop, and stores finished shots.
- **Receives:** the show file and the quality level.
- **Produces:** frames, logs, a progress file, reels.
- **Needs:** the output folder, ffmpeg for reels.
- **State:** stopping and continuing is **proven**; the finished film was interrupted. Storing and restoring reels is **tested** with small pictures only.

### 8.17 Rendering on several computers

- **Files:** `share()` in `studio/render/engine.py`, options `--part` and `--keep`
- **Does:** divides the shots into equal parts, one per computer. The reels are then collected in one folder.
- **Receives:** the number of the part, for example `2/4`.
- **Produces:** the reels of this part.
- **Needs:** the same project version and the same `show.json` on every computer.
- **State: Unproven.** The division itself is right: the 52 shots of Beep Beep give parts of 1108, 1098, 1147 and 1147 frames, each shot exactly once. No two real computers have done it.

### 8.18 Assembling picture and sound

- **Files:** `studio/render/composite.py` (glow, sharpness, titles, fades, transitions), `studio/audio/mix.py` (mixing for the studio's own songs), `studio/export/deliver.py`
- **Does:** adds the finishing touches to the frames and joins them with the song.
- **Receives:** frames, song, titles from the show file.
- **Produces:** the picture stream of the video.
- **Needs:** ffmpeg.
- **State: Proven.**

### 8.19 Final YouTube export

- **Files:** `studio/export/deliver.py`; the upload text comes from `studio/produce.py`
- **Does:** writes the video files, a cover picture and the text for the upload, then plays every file through and checks size, length, sound and loudness (−14 LUFS).
- **Receives:** the complete frames. If one is missing, it refuses and says how many.
- **Produces:** the folder `delivery/`. The upload text `youtube.txt` is written by `produce`, not by the single command `export`. Six formats: YouTube 1080p, YouTube 4K (enlarged, not real 4K), vertical for Shorts (the middle cut out), small 720p, HEVC and master.
- **Needs:** ffmpeg.
- **State:** YouTube 1080p is **proven**. The cover picture, the upload text and the five other formats are **tested** with short samples; the finished film was exported without a cover picture.

### 8.20 The parts that hold everything together

- `studio/produce.py`: the one command with its twelve stages. **Unproven** from render to export.
- `studio/cli.py`: all commands. Every command starts and explains itself (checked).
- `studio/core/`: settings, materials, geometry, the list of all assets.
- `studio/audio/singing.py`, `band.py`, `speech.py`, `voice.py`: the studio's own singer and band, which made the four example songs. **Proven**, but the voice is recognisably synthetic. For a release use a real song.

## 9. The library, and how to add to it safely

This is the short inventory. The complete one with a description of every entry is [ASSETS](ASSETS.md), and this command prints it at any time:

```bash
python -m studio list
```

| Kind | Number | Names |
|---|---|---|
| Children | 8 | mimi, leo, zuri, kai, ravi, poppy, sana, lila |
| Toddler | 1 | bo |
| Adults | 6 | rosa (mum), sam (dad), amara (teacher), nana, otto (grandfather), joe (farmer) |
| Animals | 8 | cow, sheep, pig, horse, dog, cat, duck, chick |
| Places | 15 | farm, barn, garden, park, playground, street, bedroom, nursery, kitchen, bathroom, classroom, beach, bus, stage, fantasy |
| Seasons | 6 | summer, spring, autumn, blossom, winter, candy |
| Objects | 45 | among them teddy, ball, balloon, book, umbrella, bucket, lantern, wand, drum, car, slide, swing, rainbow |
| Movements | 70 | among them wave, clap, jump, spin, march, skip, sleep, swim, stir, hug, freeze |
| Emotions | 12 | happy, joy, sad, angry, surprised, scared, shy, proud, curious, sleepy, silly, love |
| Shot sizes | 8 | extreme_close, close, medium_close, medium, cowboy, full, wide, establishing |
| Camera moves | 14 | static, push, pull, truck, pan, orbit (each left and right), crane_up, crane_down, reveal, whip_in, bounce |
| Lights | 11 | morning, noon, golden, sunset, overcast, night, dream, indoor_day, indoor_night, lantern, studio |
| Weather | 5 | rain, snow, leaves, petals, fireflies |
| Bursts | 6 | confetti, stars, hearts, notes, bubbles, splash |
| Clothes | 7 | tee, hoodie, pyjamas, sleepsuit, raincoat, dress, cardigan |
| Hairstyles | 9 | bob, curls, puffs, bun, braids, side_part, bowl, thinning, fringe |
| Story arcs | 10 | together, shy_star, gather, lost_and_found, whole_day, rain_or_shine, big_show, journey, gift, first_time |

### Rules that protect approved work

1. Never edit anything in `legacy/`.
2. Never change `mimi.py`, `leo.py`, `farmer.py` or an existing file in `library/characters/` for an experiment. **Copy it under a new name.** Every film that uses a changed character renders again.
3. Do not touch `studio/` or `library/` while a film renders.
4. Commit before you start, so that every step can be undone.
5. Write the change into `CHANGELOG.md`.

### A new character

By command:

```bash
python -m studio invent --who girl --name Mina --theme ocean --save
```

Or as a text file: create `tariq.json` in the folder `library/characters/`. Everything you leave out stays as in the template:

```json
{
 "name": "Tariq",
 "based_on": "leo",
 "skin": "#8d5a3a",
 "freckles": [],
 "eye": {"iris": "#3b2414", "iris2": "#7a4a22"},
 "body": {"height": 1.33},
 "outfit": {"style": "hoodie"}
}
```

Then look at the face from close up:

```bash
python -m studio preview tariq --size close --emotion joy --out tariq.png
```

### Other additions

A new movement can also be a text file: [ANIMATION](ANIMATION.md#a-new-movement-without-programming). New places, objects, animals, clothes and hairstyles need Python. Ask Claude for them; the places to change are listed in [EXTENDING](EXTENDING.md). After any addition, run the tests:

```bash
python -m pytest -m "not slow"
```

## 10. Speed, computers and limits

### Measured

All on the same computer: 4 cores (Xeon 2.3 GHz), 15 GB of memory, no graphics card, 1920×1080, level `final`.

| What | Result |
|---|---|
| Speed test of one frame | 20.2 s |
| "Barnyard Boogie", 183 frames | 19.4 s per frame |
| "Good Morning, Farm!", 392 frames while other work was running | 27.3 s per frame |
| "Puddle Parade", 308 frames | 30.0 s per frame |
| One 4K frame, two of four cores, other work running | 224 s |
| Level `draft` (half size), while another film was rendering | 15.8 s per frame. Not comparable with the 20.2 s above; the gain in speed is unknown |
| Small preview picture, while another film was rendering | 6.2 s |
| Old scripts, "Beep Beep Farm Dance", 4,500 frames | 7 h 25 min, with much simpler figures |
| Size of one finished frame | 2.4 to 2.6 MB |

### Estimated, not measured

| What | Estimate | Calculated from |
|---|---|---|
| Render of a 2:30 film (4,500 frames) | **24 to 38 hours** | 19.4 to 30 s per frame |
| Render of a 30-second film (900 frames) | 5 to 7.5 hours | the same |
| Disk space for a 2:30 film | 11 to 12 GB, plus reels and videos | size of a frame |
| Four equal computers | about a quarter of the time | division of the work only |
| Graphics card | **no number.** Nobody has measured it | |

The forecast that `produce` prints uses your own computer's speed as soon as some frames are finished. Trust that number more than this table.

### What the computer needs

- Linux (tested), macOS or Windows (not tested), 64 bit, Python 3.13.
- 8 GB of memory, better 16 GB. One shot needs 1.5 to 3 GB.
- 5 GB of disk for the installation, about 15 to 20 GB for a long film.
- A graphics card is optional. NVIDIA, AMD, Intel and Apple cards are prepared through Blender (`--device auto`), but **none was ever tried.**

### Where to render

| Where | Good | Bad |
|---|---|---|
| Your own computer | does not disappear, no session limits | must run for a day or more |
| A Claude cloud session | nothing to install yourself | pauses after a few minutes without activity, can disappear, files are temporary. Good for planning, pictures and short films. A run of three hours worked here; a day-long render was never tried in one |

In a cloud session let Claude render in pieces, for example one hour at a time, and send you the reels after each piece:

```bash
python -m studio produce my_song --keep reels --time-limit 3600
```

### Several computers (unproven, try with a short film)

Every computer needs the same project version, including `shows/my_song/show.json` and `library/characters/`. On computer 1 of 2:

```bash
python -m studio render my_song --part 1/2
```

```bash
python -m studio reels my_song --keep reels
```

On computer 2 the same with `--part 2/2`. Then copy both `reels` folders into one and finish on the computer that made the plan:

```bash
python -m studio produce my_song --keep reels
```

`render` is safer than `produce --part` here, because it takes the plan as it is and can never plan again.

### Which parts can you rely on?

| Reliable | Look closely | Needs a real production first |
|---|---|---|
| Building characters, farm scene, movement, light, camera | Recognised words | `produce` from render to export |
| Rendering on a processor, stopping and continuing | Automatic plans and corrected shots | Films longer than half a minute |
| The 26 checks | Newly invented faces | Reels in full size, several computers |
| YouTube 1080p export | Cuts inside a song | Graphics cards, `premium` |
| | Mouths without lyrics, other languages | macOS, Windows |

## 11. When something goes wrong

### First three steps, always

1. Run the same command again. Finished work is kept.
2. Read the end of `shows/my_song/PRODUCTION.md`.
3. Run the self-test:

```bash
python -m studio doctor
```

### Where errors are written

| Problem in | Look at |
|---|---|
| Any stage of `produce` | `shows/my_song/production.json`: the failed stage has `error` and `trace` |
| The render programs | `output/my-song/final/logs/worker0.log`, `worker1.log` ... |
| One shot | `error.txt` in the folder of this shot in `output/my-song/final/` |
| Quality of the frames | `output/my-song/final/frames.md` |
| Video files | `output/my-song/delivery/delivery.json` |

In a chat, write: "Read PRODUCTION.md and production.json of my film and tell me in simple words what failed."

### Common errors

| Message or problem | Cause | What to do |
|---|---|---|
| `No matching distribution found for bpy` | wrong Python | install Python 3.13, run `bash tools/setup.sh` again |
| `CUEW` or `HIPEW initialization failed` | Blender found no graphics card | nothing, it is harmless |
| `no song and no film called ...` | wrong file name, or wrong folder | start in the project folder, check the name |
| `the brief has mistakes` | a name in the brief does not exist | the message lists the right names |
| `words could not be recognised` | the recogniser cannot be downloaded | allow `huggingface.co`, or give `--lyrics` |
| `cannot read .../audio/original...` | a new session without the song | unpack your saved `my_song.zip`, or give the song file again with the same `--title` |
| `shot(s) cannot be built` | a mistake in one shot | the message names the shot; correct `show.json` |
| `some frames cannot be rendered` | often too little memory | read the logs, then try `--workers 1` |
| `430 frames are not rendered yet` (or another number) | export before the render was complete | run `produce` or `render` again |
| `reel(s) belong to other versions` | the shot or the engine changed after the reel was made | use the same project version; otherwise these shots render again |
| `no space left` | disk full | `python -m studio clean my_song`, then add `--delete` |
| Computer becomes very slow | too much work at once | add `--workers 1` |

More of them are in [TROUBLESHOOTING](TROUBLESHOOTING.md).

### The film was planned again by mistake

This can happen in a new session when the word recogniser is missing: the studio finds no words, thinks the song has changed and plans a new film. Your old plan is **not** lost.

1. Do not render.
2. Look into `shows/my_song/earlier/`. The newest file there is your good plan.
3. Copy it back. The name contains date and time, so use the real one:

```bash
cp shows/my_song/earlier/show-20261230-101500.json shows/my_song/show.json
```

4. Run the last command again. The line `[plan]` now says `done earlier`.

This cure was tested. **To prevent it**, always carry a film to a new session with the two files of [chapter 5, step 9](#step-9-save-stop-continue).

### Saving finished shots

```bash
python -m studio reels my_song --keep /path/to/safe/folder
```

Bringing them back:

```bash
python -m studio reels my_song --keep /path/to/safe/folder --restore
```

### Avoiding unnecessary renders

| This renders again | This does not |
|---|---|
| **All shots:** an update of the picture-making code in `studio/`; a new plan; another tempo | Titles, fades, glow, transitions |
| **All shots with this person:** a changed character file | Another cover picture, another video format |
| **One shot:** a change of this shot in `show.json` | Changes in documents, tests or other films |

So finish looking and correcting **before** the render, and do not update the project in the middle of a film. For a long render, work in a copy of the project folder.

One bad place in a finished shot? Render only these frames again:

```bash
python -m studio redo my_song 030 --frames 12:20
```

```bash
python -m studio produce my_song
```

## 12. All commands

Add `--help` to any command and it explains itself, for example `produce --help`. For daily work you need only the first four.

| Command | What it does |
|---|---|
| `produce` | The whole film, from the song to the video. Continues after a stop |
| `status` | Progress of the render |
| `preview` | Picture of one character |
| `doctor` | Is everything installed? |
| `list` | Everything in the library |
| `invent` | A new character |
| `reels` | Store finished shots, or bring them back |
| `analyse` | Only listen to a song |
| `plan` | Only plan a film |
| `check` | Find mistakes in a show file |
| `storyboard` | One small picture per shot |
| `render` | Only render |
| `redo` | Render some frames again |
| `qc` | Quality checks |
| `export` | Write the video files |
| `validate` | Check any video file |
| `bench` | Measure the speed of this computer |
| `new` | Create an empty film folder |
| `make` | Rebuild one of the four example songs |
| `voices` | Download the studio's own singing voices |
| `backup` | Safe copy of the project as a zip file |
| `clean` | Remove old frames; without `--delete` it only lists them |

The most useful options of `produce`:

| Option | Meaning |
|---|---|
| `--title "My Song"` | Name of the film |
| `--lyrics lyrics.txt` | The real words |
| `--brief brief.json` | Your wishes |
| `--until plan`, `--until pictures` | Stop there, so that you can look |
| `--again plan` | Do this stage again |
| `--seconds 30` | Shorter or longer song |
| `--keep-song` | Do not touch the song at all |
| `--cast zuri,kai` | Choose the people |
| `--seed 2` | Another version of the film |
| `--formats youtube_1080p,vertical_1080p` | Which video files you want |
| `--keep folder` | Store finished shots safely |
| `--time-limit 3600` | Pause after this many seconds |

## 13. Weak points found by the inspection

Nothing was repaired, because the production code was not to be changed. Sorted by importance:

1. **No complete film with `produce` yet.** This is the biggest open question.
2. **A film can be planned again without a warning** when the word recogniser is missing in a new session ([cure](#the-film-was-planned-again-by-mistake)). Repair: keep the known words and the plan, and say so.
3. **The song could be published by accident.** `.gitignore` does not cover `shows/*/audio/original.*`, and `CLAUDE.md` asks every chat to save the film folder before the render. Repair: one line in `.gitignore`. Until then use only the commands of [chapter 5, step 9](#step-9-save-stop-continue).
4. **The memory of the last films uses file dates.** After a fresh copy from GitHub all files have nearly the same date, so with more than four films it is chance which ones are remembered. Repair: store the date in the film.
5. **The report can be out of date.** After a new plan, `PRODUCTION.md` still shows the scene check of the old plan as done, until the check has run again.
6. **An unused child can stay in the library.** If you first plan without a brief, one child is invented; if the brief then names other people, the file remains. It does no harm and can be deleted by hand.
7. **Four options cannot be switched off by a command:** `--keep-song`, `--fade`, `--repair`, `--no-pictures`. They are remembered; to undo one, change it in `production.json` under `options`.
8. **A finished film opened in a new session renders again**, unless its reels are brought back first, because the frames are not on GitHub. Keep the delivered video files yourself.
9. **Small errors in other manuals:** [ARCHITECTURE](ARCHITECTURE.md) says that voice models are the only download, but the word recogniser is downloaded too, at its first use. [LIMITS_AND_ROADMAP](LIMITS_AND_ROADMAP.md) lists a bus as missing, but it exists. The licence table in [ASSETS](ASSETS.md) names two of the four example songs; all four were made by the studio.
10. **The project has no licence file.** In a public repository it is unclear what others may do with it. This is the owner's decision.
