# Animation

A **clip** is a movement written on the beat, so it fits any song. `python -m studio list clips` shows all of them with length, energy and the words that call them automatically.

## Combining movements

```python
from studio.animation.performance import Clock, Performance

p = Performance("mimi", Clock(bpm=124))
p.play("groove", start=-4)                       # already moving when the shot starts
p.travel(4, 10, (-3, 0), (0, 0), clip="walk")    # turns, walks with planted feet, turns back
p.play("clap", start=10, blend=.5)
p.overlay("wave", 14, 18, mask="left_arm")       # only the left arm waves
p.feel("joy", 10, 18)
p.look(10, 18, (0, -4, 1.2))
```

The same words exist in the show file: `play`, `travel`, `overlay`, `feel`, `look`, `reach`, `path`, `dials`.

`lullaby, stretch, skip, swim, stir, wash, splash, airplane, twinkle, boo` were written for bedtime, food, bath, rain, travel and star songs. `splash` lands on beat 1.25 of its two beats: start it 1.25 beats before the word and the feet meet the water with it.

The performance adds blinking, breathing, small delays in head and hands, and swinging hair and skirts.

**Groups.** `studio.animation.group.choreograph(names, routine, clock, form, style)` gives one routine to several people. Forms: line, vee, arc, circle, pairs, stagger. Styles: unison, mirror (neighbours mirrored), canon (each starts later), call (the first leads, the others answer).

## A new movement without programming

Put a file into `library/clips/`. Its name is the clip's name. Key poses at beats are laid over an existing clip:

```json
{
 "about": "Both arms swing up on beat 1.",
 "beats": 2,
 "energy": 0.6,
 "tags": "up sky reach",
 "based_on": "groove",
 "keys": [
  {"beat": 0, "lx": 0.35, "ly": 0.35, "lz": -0.75, "rx": 0.35, "ry": 0.35, "rz": -0.75},
  {"beat": 1, "curve": "back", "lx": 0.6, "ly": 0.1, "lz": 0.7, "rx": 0.6, "ry": 0.1, "rz": 0.7}
 ]
}
```

`mode: "add"` adds to the base clip instead of replacing its values. Curves: linear, smooth, ease_in, ease_out, back (overshoots), pop, bounce, spring, hold. The curve shapes the way *to* its key.

## Pose dials

Hands are measured in arm lengths from the shoulder, everything else in metres and radians.

| Dials | Meaning |
|---|---|
| `lx ly lz`, `rx ry rz` | left and right hand: outwards, forwards, up |
| `cover` | 0 to 1: both palms over the eyes (peekaboo). The arms grow slightly for it, as in drawn cartoons, because a big head on a small body is out of reach otherwise |
| `stretch` | lets the arms grow for other far reaches; 0 keeps their length |
| `lt rt`, `lpalm rpalm`, `lwrist rwrist` | twist, palm direction, wrist bend |
| `lelb relb` | elbow outwards |
| `lcurl rcurl`, `lspread rspread`, `lpoint rpoint`, `lthumb rthumb` | fist, spread fingers, pointing finger, thumb |
| `cl` | clap: turns palms to each other |
| `shrugl shrugr` | shoulders |
| `z spin lean pitch sq` | whole body: height, turn, lean sideways, tilt, squash and stretch |
| `rootx rooty` | whole body sideways, forwards |
| `hx hy hz hrz` | hips: sideways, forwards, up, turn |
| `cx cy cz`, `nx ny nz` | chest and head: nod, tilt, turn |
| `flx fly flz flp`, `frx fry frz frp` | left and right foot: outwards, forwards, up, pitch |
| `open smile frown wideM pucker funnel upper lower press tuck tongue` | mouth |
| `cheek sneer puff` | cheeks and nose |
| `blinkL blinkR squint browUp browDown browSad browAngry` | eyes and brows |
| `gx gz` | gaze |

## Singing and speaking

`lipsync.curves([(sound, start, end), ...], frames)` turns timed sounds into mouth movement. Timed sounds come from the built-in singer, from known lyrics aligned to a recording, or from recognised words. Everybody in a shot sings by default; `"sing": false` stops one.

## Animals

Animals have their own skeleton and clips. On four legs: `idle, bounce, sway, nod, walk, jump, call, eat, look, sleep, flap`. `call` opens the mouth on the beat. On two legs, with the front legs as arms (wings for birds): `stand, groove, twist, arms_up, clap, wave, stomp, march, hop, spin, roll, wiggle, disco, pump, side_reach, freeze`.

An animal with `"stand": true` does everything upright, and one with `"sing": true` follows the song's words. Every other clip name of a person works too: the animal does the nearest thing it can (`INSTEAD` in `characters/animals.py`), so a cast can be swapped without touching the movements.

Animals can dress up: `"wear"` in the film's `wardrobe`, or `"opts": {"wear": [...]}` for one shot, with `bowtie, scarf, straw_hat, party_hat, flower, bow`. Colours are optional: `{"item": "scarf", "color": "#e2342c", "stripe": "#ffffff"}`. Add your own with one function in `WEAR` (`characters/animals.py`).
