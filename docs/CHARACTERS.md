# Characters

![Approved Mimi and Leo beside the studio versions](images/mimi_leo_comparison.jpg)

Left: the approved models, kept in `legacy/`. Right: the studio versions, candidates until the owner approves them.

![The cast](images/cast.jpg)

| Who | |
|---|---|
| `mimi`, `leo` | the benchmark children; all others are built on their skull, skeleton and expressions |
| `zuri`, `kai`, `ravi`, `poppy`, `sana`, `lila` | children with their own faces, hair, clothes and proportions |
| `bo` | a toddler in a bear sleepsuit |
| `rosa`, `sam` | mum and dad |
| `amara` | teacher |
| `nana`, `otto` | grandmother and grandfather |
| `joe` | farmer |
| `cow, sheep, pig, horse, dog, cat, duck, chick` | animals |

Look at anyone:

```bash
python -m studio preview leo --size close --dials smile=1,open=0.4 --out leo.png
```

## A new character by one command

```bash
python -m studio invent --who girl --theme ocean --seed 4 --save
```

Hair, clothes and body come from recipes that work on this rig; colours, combination, proportions and name are new. A character that looks too much like an existing one is drawn again. The result is an ordinary text file in `library/characters/` that you can edit. `produce` invents one child per film if the brief names nobody. Look at a new face with `preview` before a long render.

## A new character without programming

Put a file into `library/characters/`. Its name is the character's name. This is `ravi.json`:

```json
{
 "name": "Ravi",
 "based_on": "leo",
 "skin": "#a5673f",
 "freckles": [],
 "eye": {"iris": "#3b2414", "iris2": "#7a4a22"},
 "brow": {"color": "#17100d"},
 "body": {"height": 1.31},
 "recolour": {"#c23c0a": "#1c1512", "#1f86e8": "#ff8f2b"}
}
```

Everything you leave out stays as in the template. `recolour` replaces one colour by another in hair and clothes; the template's colours are at the top of `studio/characters/library/leo.py`, `mimi.py` and `farmer.py`.

| Key | Meaning |
|---|---|
| `skin`, `blush`, `blush_amount`, `lips`, `freckles` | complexion |
| `eye` | `iris` (outer), `iris2` (inner glow) |
| `face` | shape: `eye_az`, `eye_el`, `eye_w`, `eye_h` (place and size of the eyes), `mouth_el`, `mouth_curve`, `nose_button`, `skull` |
| `brow`, `lash` | colour, thickness, arch |
| `body` | `height` in metres; `torso`, `arm`, `hand`, `leg`, `foot` as (length, thickness) |

### Hair, clothes and accessories by name

These three keys dress a character without programming:

```json
{
 "hair": {"style": "braids", "color": "#c4552a", "tip": "#f08a4a"},
 "outfit": {"style": "raincoat", "top": "#ffc21f", "trim": "#ffe9a8", "boot": "#e2342c"},
 "wear": ["glasses", {"item": "clip", "kind": "star"}]
}
```

| Key | Choices |
|---|---|
| `hair.style` | bob, curls, puffs, bun, braids, side_part, bowl, thinning, fringe (only the front hair, for hoods and hats) |
| `outfit.style` | tee, hoodie, pyjamas, sleepsuit, raincoat, dress, cardigan |
| `wear` | glasses, headband, clip, animal_hood, rain_hood, beanie, moustache |

Every outfit is measured on the body that wears it, so the same one fits a toddler, a child and an adult. The colours each one accepts are the arguments of its function in `studio/characters/outfits.py` and `styles.py`.

**Folds.** Garments get soft folds at elbows, knees, waist and shoulders by themselves (`folds.py`). `"folds": 0` in the character's file makes clothes smooth, `1.4` makes them baggy.

**Other clothes for one film.** A show file can dress anybody differently without touching the character:

```json
{"wardrobe": {"ravi": {"outfit": {"style": "raincoat", "top": "#66c454"}, "wear": ["rain_hood"]}}}
```

A new hairstyle, garment or accessory is one Python function added to `STYLES`, `OUTFITS` or `WEAR`; it is then known by name everywhere and tested on a child and an adult by the existing tests.

## How a person is built

1. **Body.** A public-domain human mesh (MakeHuman, CC0) with clean quad topology. It already has eyelids, lips, a mouth cavity and five separate fingers.
2. **Stylisation** (`toon.py`). Landmarks of the face are moved onto a designed skull: large round eyes placed low, a wide soft face, small nose, full cheeks. Because topology never changes, every expression and garment fits every character.
3. **Face** (`face.py`). Eyes with cornea and iris depth, lashes and brows that follow the lids, teeth, tongue, and face shapes for speech and emotion.
4. **Hair** (`hair.py`). Guide curves become clumps of strands over a solid core.
5. **Clothes** (`wardrobe.py`). Shells grown from the body take over its joint weights. Skin under clothes is removed, so nothing pokes through. `folds.py` adds the wrinkles.
6. **Skeleton** (`rig.py`). 60 bones with twist bones in the arms and three bones per finger, plus bones for skirts, pigtails and hair that swing by themselves.

## Approval

The studio's Mimi and Leo are **candidates**. The approved originals are untouched in `legacy/beep-beep-farm-dance`. Nobody replaces them until the owner says so.
