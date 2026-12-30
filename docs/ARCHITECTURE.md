# Architecture

```mermaid
flowchart LR
  song[Song] --> audio[audio: analysis, voice, lip-sync]
  audio --> planning[planning: direction, story, staging, show file]
  planning --> scene[render/scene: one shot]
  characters --> scene
  animation --> scene
  environments --> scene
  cl[camera + lighting] --> scene
  scene --> qc1[qc: scene checks]
  qc1 -- corrections --> planning
  scene --> render[render/engine: frames]
  render --> qc2[qc: picture checks]
  qc2 -- defective frames --> render
  render --> post[render/composite: titles, glow, fades]
  post --> export[export: files, checks, backup]
  audio --> export
```

`studio/produce.py` runs this whole chain as one resumable production and stores its state in `shows/<name>/production.json`. It contains no craft of its own: every stage calls the module that can do it.

The **show file** (`shows/<name>/show.json`) is the only connection between planning and production. Everything after it can be repeated from it.

| Module | Files | Job |
|---|---|---|
| core | config, catalog, library, mathx, geo, materials | settings, list of assets, JSON assets, mathematics, meshes, materials |
| characters | base, toon, face, hair, wardrobe, rig, human, animals, library/ | builds rigged characters from sheets |
| animation | pose, clips, performance, group, ease, bake | dials → poses → movements → one performance → Blender keyframes |
| environments | kit, sets, fx, text | props, places, weather and bursts, letters |
| camera, lighting | `__init__` | framing and moves; light presets and colour |
| audio | io, analysis, edit, lyrics, voice, speech, singing, lipsync, band, mix | see AUDIO.md |
| planning | treatment, brief, director, staging, story, hooks, show, repair, scaffold | creative direction, wishes, shot list, who stands where, story arcs, openings, show file, corrections, new productions |
| render | scene, settings, engine, worker, reels, composite | one shot; quality; work sharing; storing finished shots; finishing |
| qc | images, sound, stage, report | checks and report |
| export | deliver | encoding, validation, thumbnail, backup |
| produce | | all stages from song to film, resumable |
| cli | | the command line; contains no logic of its own |

## Principles

**Beats, not frames.** Show files and clips use beats. `Clock` converts to seconds and frames once, for steady or changing tempo.

**Any frame on its own.** Effects, weather and performances are functions of time (springs are calculated from the start of the shot when it is built). Frame 80 looks the same whether or not frame 79 was rendered, which makes parallel rendering and repairs safe.

**Dials between animation and rig.** Clips produce a vector of named dials and never touch bones. Every clip therefore works on every person, and the rig can improve without rewriting clips.

**Fingerprints.** A shot's folder name contains a hash of the shot, its timing, its mouth sounds, the JSON assets it uses and the code that draws pictures. Old and new pictures can never mix.

**Colour attribute.** Meshes carry their colours; materials are shared. Recolouring a character needs no new material.

**Nothing downloaded silently.** Voice models are the only downloads and are requested by a command.

## Conventions

Metres, Z up, characters face −Y, their left is +X. Angles are radians in code and degrees in show files. Sound is float32 at 48 kHz. Files in the repository are found relative to `studio.core.config.ROOT`.
