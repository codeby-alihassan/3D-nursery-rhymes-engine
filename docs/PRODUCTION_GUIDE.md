# Making a film

A film is one folder in `shows/` with a show file, its sound and notes. All times in a show file are **beats**, so picture and music cannot drift apart.

## One command

```bash
python -m studio produce my_song.mp3 --title "My Song"
```

| Stage | What happens | Written to the film's folder |
|---|---|---|
| song | copy, silence at the ends cut, length changed if you ask with `--seconds`, loudness set | `audio/` |
| analysis | tempo, bars, sections, energy, vocals | `analysis.json` |
| words | words with times, mouth movement; passages nobody understood follow the voice itself | `words.json` |
| characters | those of the brief, or one new child if nobody is named | `library/characters/` |
| plan | direction, story, shots; four drafts, the best one is kept | `show.json`, `STORYBOARD.md` |
| check | every shot is built and measured without rendering; faults are corrected, see [QUALITY](QUALITY.md#corrections) | `checks.json` |
| sound | loudness, clipping, length | |
| pictures | one small picture per shot | output folder, `storyboard/` |
| render | all frames, see [RENDERING](RENDERING.md) | output folder |
| inspect | every frame is examined, damaged ones are rendered again | output folder, `frames.md` |
| export | video files, cover picture, text for the upload | output folder, `delivery/` |
| report | what was done, corrected and is still open | `PRODUCTION.md` |

`production.json` remembers every stage. The same command, or the film's name instead of the song, continues; a stage runs again only if something it depends on has changed. Editing `show.json` by hand is safe: it is not planned again, and only edited shots are checked and rendered again. A new plan moves the old one to `earlier/`.

Often used: `--until pictures` (stop and look), `--again plan`, `--keep-song` (do not touch the song), `--lyrics words.txt`, `--language es`, `--cast poppy,kai`, `--new-characters 2`, `--formats youtube_1080p,vertical_1080p`, `--preset draft`, `--keep folder`, `--part 1/4`, `--time-limit 3600`.

A film that was planned by hand can be produced too (`python -m studio produce puddle_parade`). There, faults are only reported; `--repair` corrects them.

### The brief

What you, or the chat you talk to, want the film to be. Everything is optional, the studio decides the rest. Give it with `--brief brief.json`.

```json
{
 "title": "The Brave Little Boat",
 "theme": "ocean", "place": "beach", "away": ["street", "park"], "light": ["morning", "noon", "sunset"], "season": "summer", "hook": "pop_up",
 "cast": ["poppy", "Taro"],
 "characters": [{"name": "Taro", "who": "boy", "about": "a small sailor", "outfit": {"style": "tee", "top": "#ffffff", "stripes": "#2f6fe0"}}],
 "story": {"name": "lost_and_found", "hero": "Taro", "toy": "ball"},
 "wardrobe": {"poppy": {"wear": ["clip"]}},
 "scenes": [
  {"from": 0, "to": 9, "cast": ["Taro"], "feel": "curious", "notes": "alone at the sea"},
  {"when": "all my friends", "move": "arms_up", "light": "golden", "props": ["balloon"], "staging": "canon"}
 ]
}
```

`scenes` give single passages a wish, by seconds (`from`, `to`) or by sung words (`when`; every time they are sung). They can set `place`, `light`, `cast`, `move`, `feel`, `props`, `weather`, `staging`, `camera` and `notes`. More keys: `weather`, `props`, `burst`, `mood`, `seconds`, `language`, `lyrics`, `seed`, `bars_per_shot`, `new_characters`. A wrong name stops the production before any work is done and says which names exist.

### Stories

`python -m studio list stories` shows the arcs: together, shy_star, gather, lost_and_found, whole_day, rain_or_shine, big_show, journey, gift, first_time. Each has a beginning, a middle, a turn and an ending; it decides who is there yet and what they feel, hold and look at. Movements that the words name are never changed. The arc is chosen from the words, the cast and what the last films told.

## The twelve steps

| Step | Command or place |
|---|---|
| 1. Song analysis | `python -m studio analyse song.wav` |
| 2. Lyrics with times | add `--words` (recognise) or `--lyrics words.txt` (align known text) |
| 3. Structure and energy | part of the analysis: sections, energy per beat |
| 4. Hook | chosen from the theme, or `plan --hook peekaboo` |
| 5. Story and shot list | `python -m studio plan` writes `show.json` |
| 6. Characters | chosen from the story, or `plan --cast mimi,leo`, then edit |
| 7. Movements | chosen by matching the sung words with each clip's words, then edit |
| 8. Places | chosen from the words, or `plan --place farm` |
| 9. Cameras | varied automatically, no two neighbouring shots alike |
| 10. Effects and transitions | in the show file |
| 11. Storyboard and time estimate | `python -m studio storyboard` |
| 12. Schedule, render, check, deliver | `render`, `qc --redo`, `export` |

## Start from a finished song

```bash
python -m studio new "My Song" --song ~/Music/my_song.wav
```

```bash
python -m studio plan shows/my_song/audio/my_song.wav --title "My Song" --words --out shows/my_song/show.json
```

```bash
python -m studio check my_song
```

### Creative direction

Before the first shot is planned, the studio decides what kind of film the song wants: theme and mood from the words, place, light, who takes part and which grown-ups, what they wear, dances, weather, props and hooks. The decision and its reasons are stored in the show under `direction` and printed at the top of the storyboard.

The planner looks at the films already in `shows/` and avoids repeating their cast and places, so ten songs with the same theme do not become ten copies. Mimi and Leo take part only when they fit or when you ask for them.

Anything can be overruled: `--cast`, `--place`, `--season`, `--hook`, `--seed` (another choice for the same song), or by editing the show file.

![Seven songs, seven worlds](images/seven_songs.jpg)

Planned by the studio from seven different texts, one or two shots of each.

`check` finds mistakes (unknown names, overlapping shots, missing sounds) and reviews the hook and pace: a face within 1.5 seconds, a change within 3 seconds, shots of 2 to 6.5 seconds on average, at most five cuts and three effect bursts in ten seconds (water splashes under jumping feet do not count).

The automatic plan is a good first draft, not the finished direction. Read the storyboard, then edit the show file.

```bash
python -m studio storyboard my_song
```

This renders one small picture per shot and writes `storyboard/STORYBOARD.md`.

## The show file

```json
{
 "version": 1,
 "title": "My Song",
 "fps": 30,
 "size": [1920, 1080],
 "clock": {"bpm": 124.0, "first": 0.0},
 "audio": {},
 "post": {"glow": 0.2, "fade_out": 0.4, "titles": [{"text": "My Song", "start": 1, "end": 7, "at": [0.5, 0.16], "size": 0.1}]},
 "shots": [
  {
   "id": "010", "start": 0, "end": 8, "set": "farm", "light": "morning", "lyric": "Hello, hello!",
   "camera": {"size": "full", "move": "push", "amount": 0.8, "yaw": 10},
   "cast": [
    {"name": "mimi", "at": [-0.6, 0],
     "play": [{"clip": "groove", "start": -4}, {"clip": "wave", "start": 4, "blend": 0.5}],
     "feel": [{"emotion": "joy", "start": 4, "end": 8}],
     "look": [{"start": 0, "end": 8, "at": "camera"}]},
    {"name": "cow", "at": [1.3, 0.8], "facing": -20, "play": [{"clip": "sway", "start": -4}]}
   ],
   "fx": [{"kind": "confetti", "beat": 6, "at": [0, 0.5, 1.4]}]
  }
 ]
}
```

**Clock.** `bpm` and `first` (seconds of the first beat) for steady music. For music that speeds up or slows down give a list instead: `"beats": [0.41, 0.93, ...]`.

**Wardrobe.** `"wardrobe": {"kai": {"outfit": {"style": "raincoat"}, "wear": ["rain_hood"]}}` dresses a character for this film only; see [CHARACTERS](CHARACTERS.md).

**Shot**

| Key | Meaning |
|---|---|
| `id`, `start`, `end` | name, first and last beat |
| `set`, `set_opts` | place, and options such as `{"season": "autumn", "seed": 3}` |
| `light`, `light_opts` | light preset, and single values to change |
| `camera` | see [PLACES_LIGHT_CAMERA](PLACES_LIGHT_CAMERA.md) |
| `cast` | who is in the shot |
| `props` | `{"prop": "ball", "at": [1, 0]}`, or `{"prop": "drum", "hold": "leo", "side": "R"}` |
| `weather` | `"rain"`, or `{"kind": "petals", "amount": 0.5}` |
| `fx` | bursts at a beat: confetti, stars, hearts, notes, bubbles, splash |
| `transition` | how this shot begins: iris, flash or dip. Made after rendering |
| `lyric`, `notes`, `hook` | for people; changing them renders nothing again |

**Cast member**

| Key | Meaning |
|---|---|
| `name`, `who` | name in this shot; `who` if it differs from the character (two cows: `cow1`, `cow2`) |
| `at`, `facing`, `scale` | place on the floor in metres, degrees (0 = towards the camera), size |
| `play` | movements: `clip`, `start`, and optional `end`, `blend`, `mirror`, `speed`, `offset` |
| `overlay` | part of another movement on top: `{"clip": "clap", "start": 2, "end": 6, "mask": "arms"}` |
| `feel` | emotion from beat to beat |
| `look` | gaze at `"camera"`, at another name, or at a point `[x, y, z]` |
| `reach` | hand to a point or person: `{"side": "L", "start": 2, "end": 4, "at": [0.5, -0.3, 1.0]}` |
| `travel` | walk or run: `{"start": 0, "end": 6, "src": [-3, 0], "dst": [0, 0], "clip": "walk"}` |
| `path` | exact places: `[beat, x, y, facing, z, curve]` |
| `dials` | single joints or face controls: `{"start": 0, "end": 4, "smile": 1.0}` |
| `sing` | `false` keeps the mouth closed; an animal sings only with `true` |

## Openings and engagement

`python -m studio list hooks` shows the templates: pop_up, peekaboo, big_face, sun_rise, countdown, call_response, freeze. In Python, `studio.planning.hooks.make("peekaboo", 0, ["mimi"], "farm", "010")` returns a complete shot to put into a show file, and `suggest("wake up")` proposes hooks for a theme.

What the studio is built to encourage:

- **First second:** a face, close, looking at the child. A small surprise.
- **First five seconds:** the title line is sung and the main movement appears once.
- **Repeats:** when a chorus returns, keep the movement, change place, camera and companion. The planner does this by itself.
- **Guests:** an animal the words name (cow, sheep, pig, horse, dog, cat, duck, chick) joins that shot; everyone met on the way joins the ending.
- **One day:** a section stays in one place, and the light goes from morning to noon to golden (golden to night for lullabies).
- **Call and response:** leader for four beats, everybody for four beats.
- **Calm:** a rest after every busy moment. `check` measures it.

These are sensible rules from the craft. The studio does not measure audience retention.

## Songs made in the studio

`shows/wake_up_farm/song.py` and `make.py` show how a song is written as notes and words, sung, mixed and turned into a show. Rebuild it:

```bash
python -m studio make wake_up_farm
```

`shows/puddle_parade` is a second one with a different cast, place, groove and light. `shows/big_red_bus` is a third: a moving landscape, a vehicle with a face and four other children. `shows/barnyard_boogie` is a fourth, without any person: animals on two legs carry the film. Together they show how far apart films from the same studio can be.

## Finish

```bash
python -m studio qc my_song --scene
```

checks all shots in 3D before anything is rendered. Then:

```bash
python -m studio render my_song --preset draft
```

Watch it, correct the show file, and render the final. Only shots you changed render again.
