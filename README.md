# Animation Studio

A reusable 3D production studio for children's music videos. It turns a song into a planned, animated, rendered, checked and exported film, and it can be used for one production after another.

Everything is driven by one editable file per film, the *show file*, and one command: `python -m studio`.

**New here?** [QUICK_START.md](QUICK_START.md) leads you to a first film without programming. The [complete user manual](docs/COMPLETE_USER_MANUAL.md) explains every part, every command, the limits and what to do when something fails. The table below leads to the special manuals.

| Part | What it does | Manual |
|---|---|---|
| Production | One command from the song to the checked film; continues after every stop | [PRODUCTION_GUIDE](docs/PRODUCTION_GUIDE.md#one-command) |
| Planning | Listens to a song, finds beats, sections and words, gives it its own creative direction and one of ten story arcs, writes a full shot list with a hook, corrects staging faults by itself | [PRODUCTION_GUIDE](docs/PRODUCTION_GUIDE.md) |
| Characters | Fifteen people from toddler to grandparents, new children invented for a song, and eight animals that walk on four legs or dance on two; new ones, new clothes and new hair from a small text file | [CHARACTERS](docs/CHARACTERS.md) |
| Animation | 80 movements for people and 27 for animals, written on the beat, emotions, lip-sync, walking without sliding feet, group dances | [ANIMATION](docs/ANIMATION.md) |
| Places, light, camera | Fifteen sets, six seasons, five kinds of weather, eleven lights, eight shot sizes, fourteen camera moves | [PLACES_LIGHT_CAMERA](docs/PLACES_LIGHT_CAMERA.md) |
| Sound | Song analysis, song editing (length, silence, loudness), voice clean-up and tuning, a built-in singer and band, mixing to YouTube loudness | [AUDIO](docs/AUDIO.md) |
| Rendering | Resumable, repairs itself, shares the work between processes; prepared for graphics cards and several computers, which are not tested yet | [RENDERING](docs/RENDERING.md) |
| Quality control | 26 automatic checks, each proven on a good and a bad example | [QUALITY](docs/QUALITY.md) |
| Delivery | YouTube 1080p and 4K, vertical, master, sound files, thumbnail, every file checked | [EXPORT](docs/EXPORT.md) |

## Start

Install everything (Linux and macOS; [docs/INSTALLATION.md](docs/INSTALLATION.md) explains it and has the steps for Windows):

```bash
bash tools/setup.sh
```

```bash
. .venv/bin/activate
```

**A whole film from a song:**

```bash
python -m studio produce my_song.mp3 --title "My Song"
```

It edits the song, listens to it, invents a new child, directs, corrects, renders, inspects and exports. Stop it whenever you like; the same command continues. On a computer without a graphics card the pictures of a 2:30 film take about a day. In a new Claude chat with this repository, a song and the words "make a video" are enough: [CLAUDE.md](CLAUDE.md) tells the chat what to do.

What each part of this first version has and has not been through is written down in [docs/STATUS.md](docs/STATUS.md).

```bash
python -m studio preview mimi --clip wave --emotion joy --place farm --out mimi.png
```

The same film step by step, if you want to steer every department yourself:

```bash
python -m studio plan my_song.wav --title "My Song" --words --out shows/my_song/show.json
```

```bash
python -m studio storyboard shows/my_song
```

```bash
python -m studio render shows/my_song --preset final
```

```bash
python -m studio qc shows/my_song --redo
```

```bash
python -m studio export shows/my_song --formats youtube_1080p,master --thumb 40
```

`python -m studio` without a command lists all commands, and `python -m studio list` shows every character, movement, place, light, camera move, hook and prop.

## Example productions

All four songs are original: written, sung and mixed by the studio itself.

- `shows/wake_up_farm`, "Good Morning, Farm!": six shots on a sunny farm with Mimi, Leo, two friends and the animals.
- `shows/puddle_parade`, "Puddle Parade": five shots on a rainy street with Poppy, Ravi, Kai and dad Sam, ending under a rainbow.
- `shows/big_red_bus`, "Big Red Bus": six shots on a singing bus with Zuri, Sana, Lila, toddler Bo, grandfather Otto at the wheel and a surprise cow.
- `shows/barnyard_boogie`, "Barnyard Boogie": six shots in a barn at dusk, danced and sung by five animals; no person appears.

`python -m studio make wake_up_farm` rebuilds its music and shot list from nothing.

## Where things are

```
studio/      the engine (one folder per module)
library/     base human, fonts, characters and movements written as text files
shows/       productions, one folder each
tests/       automatic tests
docs/        manuals
legacy/      the earlier production "Beep Beep Farm Dance", kept unchanged
tools/       maintenance scripts
```

The recording of "Beep Beep Farm Dance" is not in the repository, because its rights have not been settled. Whoever has it puts it at `legacy/beep-beep-farm-dance/audio/Beep Beep Farmbeat.mp3`; everything else works without it.

For a new chat or a new developer: read [CLAUDE.md](CLAUDE.md) first, then [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). What it cannot do yet is written down in [docs/LIMITS_AND_ROADMAP.md](docs/LIMITS_AND_ROADMAP.md).
