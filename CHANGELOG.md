# Changes

## Three of the new movements repaired, 30 December 2026

No change to the program, the characters, the approved originals or older films.

- `sneeze`: the hands move to the mouth in half a beat instead of a quarter. Measured: 1.7 m/s instead of 4.1 m/s, largest jump between two pictures 3 cm instead of 17 cm.
- `stomp_hey`: the arms swing through after every stomp instead of stopping dead.
- `blow_kiss`: the hand comes to the lips in front of the face. Before, the fingertips sank into the cheek for half a second, seen only in Full HD.
- All ten new movements have now been seen in moving previews (480 x 270, 10 pictures a second), not only in still pictures.

## Ten new movements, December 2026

No change to the program, the characters, the approved originals or older films.

- Ten new movements in `library/clips/`: `tip_tip_toe`, `shh`, `sneak`, `sneeze`, `phew`, `stomp_hey`, `clap_hey`, `lie_asleep`, `lean_kiss`, `blow_kiss`.
- They were measured in 3D and looked at in still pictures, not yet as moving video. The number of movements in the documents is corrected from 70 to 80.
- Found and avoided, not repaired: with fully pursed lips (`pucker` above about .5) a hard edge shows around the mouth of the children. The new movements stay at .4 or below; the older `kiss` movement still has it.

## Documentation, 30 December 2026

No change to the program, the characters, the films, the sound or the settings.

- New: [QUICK_START.md](QUICK_START.md) for a first film without programming, and [docs/COMPLETE_USER_MANUAL.md](docs/COMPLETE_USER_MANUAL.md) after an inspection of the whole project: every module with its tested state, the production line, the library, measured speeds, troubleshooting, and ten weak points that were found and not repaired.
- Index extended in `README.md` and `CLAUDE.md`.
- Corrected in [docs/STATUS.md](docs/STATUS.md): it spoke of four rendered example films. Only "Good Morning, Farm!" was rendered completely.

## 1.2.0

From a song to a film with one command. What of this has been seen working and what has not is listed in [docs/STATUS.md](docs/STATUS.md).

**Production**

- `python -m studio produce song.mp3`: song, analysis, words, characters, plan, check, sound, pictures, render, inspection, export and report in one go (`studio/produce.py`). Every stage is remembered in `production.json`; the same command continues after a stop, and only what depends on a change is done again. Plans that are replaced move to `earlier/`.
- A shot that cannot be built, or a mistake in the show file, stops the production before the long render. The report names stages that are not done yet.
- A cover picture and the text for the upload are prepared. Nothing is ever published.
- `tools/setup.sh` installs everything with one command. `CLAUDE.md` tells a new chat what to do when it hears "make a video".

**Direction**

- Ten story arcs with a beginning, a middle, a turn and an ending (`planning/story.py`), chosen from the words, the cast and the last films.
- A brief (`planning/brief.py`): what you want the film to be, as a small optional file, down to single passages of the song. Mistakes in it are named before work begins.
- Corrections before rendering (`planning/repair.py`): faults of the scene check get a remedy: first the same movement gentler, because the words may ask for it, then a quieter one, then a plain staging. The best measured version stays.
- A library of sixteen stagings (`planning/staging.py`): near and far, canon, walk up, boots up, big face and others, instead of rows of dancers. No staging twice within a few shots; `check` reports monotonous staging.
- A place that is sung is the place that is seen in that shot. Friends who join later are not on the bus before. Children and grown-ups no longer stand closer than 75 centimetres.
- The camera can aim from one point to another (`to`) and change its distance during a shot (two numbers for `dolly`); `faces_from` tells the check from which beat faces must be seen.

**Characters**

- `python -m studio invent`: new children from recipes that work on this rig, with checked distance to everybody who exists. `produce` invents one per film if the brief names nobody.

**Sound**

- Song editing (`audio/edit.py`): silence, loudness, fades, and shorter or longer versions cut on bar lines between sung words.
- Words in other languages than English, and mouths that follow the voice itself where nobody can be understood. Sentences that recognition invents on instrumental music are thrown away.

**Animation**

- After a turn nobody unwinds: whole turns are kept when the next movement begins.
- A change from one movement to another takes at least a fifth of a second, also in quick songs, and feet that must stand elsewhere get there with a small hop instead of sliding.
- The elbow changes its direction gradually while a hand rises; it used to flip at one height. Arms swing less wide in run and rock, and boo opens the hands a little earlier and slower.
- Who arrives running lets the swinging foot run out instead of stopping dead (the jolt fell from 16 to 8 centimetres per frame, the level of running itself), turns round in 0.6 seconds also in quick songs, and begins the next movement when the feet stand.
- A twirl keeps an almost even speed and takes at least 1.65 seconds; the standing foot rubs a third less than before.
- All of this was measured with numbers only; it has not been looked at in pictures yet.

**Rendering**

- `backup` run inside the project folder puts everything under the project's name; before, the checksum list had an absolute path.
- `reels` stores finished shots as small files in a safe place and brings them back; `--part 1/4` shares a film between computers that have no common folder; `status` forecasts the remaining time.

## 1.1.0

Second generation of characters, and variety: every song gets its own direction, cast, clothes and place.

**Characters**

- Faces redesigned for warmth: wide soft skull, large round eyes placed low, small button nose, full cheeks, sweeter smile, cleaner eyelids and mouth. Mimi, Leo and Joe follow; their approved originals in `legacy/` are untouched.
- The planner knows which places lie next door: a farm film visits the barn, the garden or the bus, not the sea, unless the words say so; when home is sung about, the film is there.
- `shows/beep_beep_farm_dance`: the shot list of the first song, planned from its measured words (52 shots, 2:30).
- Duck and chick smile: larger heads, the corners of the beak curl up, cheerful brows, wings with feather tips (they looked worried before).
- `plan` stores the song relative to the show, so a planned film finds it on another computer (it stored the full path of this one).
- Dog, cat and horse redrawn: long floppy ears, an eye patch, a curved tail, a pink nose, a forelock and a mane of single locks.
- Workers stop when their render is stopped. Before, a killed render left them running for hours.
- Storybook houses: boarded walls, scalloped roofs, arched doors with awnings, shutters, curtains, flower boxes, brick chimneys. Before, they were plain boxes.
- Ducks and chicks open their beak at its hinge. Before, the lower beak came out of the breast, with plumage in between.
- A quicker, softer blink for people and animals; lids no longer stop halfway.
- A sweeter smile for everybody: rounder and smaller, and an open mouth laughs with its lower edge. Before, a full smile pulled the corners high and wide, which looked like a grin.
- Fifteen people instead of six: new are Poppy, Sana, Lila, toddler Bo, mum Rosa, dad Sam, teacher Amara, grandmother Nana and grandfather Otto. Zuri, Kai and Ravi were rebuilt. All new ones are text files.
- Hair, clothes and accessories are libraries chosen by name: nine hairstyles, seven outfits, seven accessories. They fit every body.
- Clothes have soft folds at elbows, knees, waist and shoulders (`characters/folds.py`); smooth plastic-looking sleeves and trousers are gone. Nana's apron has a bib, a waistband, a pocket and straps.
- A film can dress anybody differently (`wardrobe` in the show file).
- Trouser legs end in a turned-up hem that follows the leg; shorts move with the thigh.
- Animals with bigger, friendlier heads and eyes; lighter sheep.
- Animals close their eyes properly: lids hug the eye, highlights disappear, a dark lash line shows. Before, the lid slid down like a visor and the eye looked out above it for a few frames of every blink.
- Animals look kinder: the lash line is short on the inside and full on the outside (it used to frown), and pig, dog, duck and chick have small raised brows.
- Animals sing visibly: the mouth lies on the muzzle, opens in stages with a tongue and a lower lip, and the chin drops with it. Before, the mouth of four-legged animals opened inside the head and nobody ever saw it.
- The camera measures how tall an animal really stands. Before, small animals counted as little more than half their height and could lose their heads at the edge of the picture.
- Animals can be the stars: on two legs, with arms, dancing, singing and dressed (bow tie, scarf, straw hat, party hat, flower, bow). A song about animals can get a cast of only animals.

**Animation**

- Ten movements: lullaby, stretch, skip, swim, stir, wash, splash, airplane, twinkle, boo.
- Sixteen dances for animals on two legs; every movement of people has a nearest animal movement.
- Animals read `path` in the same order as people (facing, then height). Before, an animal that should jump up stayed on the ground.
- `honk`, `stomp`, `skip` and the animals' `nod` no longer snap from one instant to the next; every movement is now tested for that.
- Peekaboo really covers the eyes. New dials `cover` and `stretch`; arms can grow for a moment, as in drawn cartoons.

**Places, light, camera, effects**

- Kitchen, bathroom and beach. Rooms have ceilings.
- A singing bus with a face, flower wheels and a steering wheel that turns with the driver; country or town rolls past.
- The inside of a barn with hay, a gate to the evening fields, bunting and strings of lights that blink on the beat; light `lantern` belongs to it.
- Street: pavement of stone slabs, wet ground with puddles, rainbow.
- Props for holding: teddy, umbrella, balloon, book, mixing bowl, toothbrush, wand, lantern. Puddle.
- Burst `splash`: a crown of water with rings.
- Petals, leaves, snow and rain fade out before they can pass between the camera and a face.
- Softer, warmer light; brighter grass and leaves; the depth of field keeps every face sharp by itself.

**Planning**

- Creative direction (`studio/planning/treatment.py`): fourteen themes decide mood, cast, clothes, place, light path, dances, weather, props and hooks from the words of the song, with reasons. Earlier films are remembered so that cast and places do not repeat.
- A place named in the title or often in the words becomes the setting; long songs travel through several places, and animals are visited where they live.
- `plan --out` takes a folder as well as a file name.
- Songs about rain: puddles under the children who jump, splashes on the landing beat, a wet street, rain behind the faces and a rainbow once it clears up.
- Songs about a bus: the ride is the setting, a grown-up always drives, the horn sounds when the words say beep, and a colour sung before "bus" is the colour of the bus.
- Verses are shared by one or two children, choruses bring everybody together; grown-ups stand outside and behind.

**Sound**

- Three more styles for the built-in band, `puddle`, `ride` and `lullaby`; rain, drops, splashes, a round toy horn and a purring engine.

**Example**

- `shows/puddle_parade`, a second original song and film.
- `shows/big_red_bus`, a third one: a ride through the country with a grandfather who drives.
- `shows/barnyard_boogie`, a fourth one: an evening in the barn with five singing animals and no people.

### Faults found while testing, and corrected

- Thin rings floated around trouser legs.
- With two hands a bowl was held by its spoon: the hands hovered above the rim. They now take a thing by its body.
- Puddle surfaces faced the ground and were black.
- Arms snapped down within one frame on the splash landing.
- The lip-sync check compared shots of different loudness with each other and took a smile held after the song for singing. It now judges each shot by itself, and in addition finds lips that chatter while nobody sings.
- A petal drifted across a child's mouth in a finished film frame.
- Raised hands went through the hood of the bear suit; they now go round it.
- A bare spot showed at the parting of combed hair.
- Leggings bulged over the rims of rubber boots, and Joe's boots through his trousers. Boot shafts now lean with the leg, leggings end inside them.
- An umbrella touched the head of the child holding it.
- The horn movement threw the hand forward 19 cm in no time; `stomp` and `skip` had smaller snaps. The old test looked at whole frames and missed them.
- A driver of any height got the same steering wheel; it hung in front of a small driver's face.
- Seen from the front, children in the bus hid each other.
- The pop-up opening began with five empty, blurred frames. Two eyes now peek over the edge from the very first frame, for small and tall characters alike.
- Stars and confetti of a burst could cross a face; they now fly round it.
- Strands of hair came through the hood of the bear suit.
- The sunset light was too dark for a party; it is brighter, and the evening fills the last fifth of a film instead of the last third.
- One sung "fall" turned a whole film into autumn.
- A killed render process that the system had not collected yet still counted as working, so its mark stayed.
- Ten planned films in a row had only five different casts.
- A test for fringes hanging into the eyes could not fail. It is now proven on a fringe that is too long.

## 1.0.0

First complete version of the studio.

- Core: settings, catalogue, one command line, characters and movements as JSON files
- Characters: public-domain base human stylised into Mimi, Leo, Zuri, Kai, Ravi and Farmer Joe; 60-bone rig with fingers, face shapes, hair, clothes; eight animals with their own rig
- Animation: 60 movements on the beat, emotions, blending, overlays, planted walking and turning, gaze, reaching, group choreography, soft hair and skirts
- Places: ten sets, six seasons, five kinds of weather, five bursts, 36 props
- Camera and light: eight sizes, fourteen moves, ten light presets; clouds, windows and lamps follow the time of day
- Sound: analysis, word times, voice chain, singing, band, mixing, lip-sync
- Planning: automatic shot list, seven hooks, pace review, storyboard and schedule
- Rendering: shared, resumable and self-repairing; finishing after rendering
- Quality control: 26 checks, each proven on a good and a bad example
- Export: six formats, checks, thumbnail, backup

### Faults found while testing, and corrected

- Feet slid at the start and end of walks. Walks now begin mid-stride and turn with steps.
- Leg check reported skirts as torn because it counted invisible helper vertices.
- White sliver at Mimi's waist and skin over the boot rim.
- A ledge above the upper lip looked like a moustache in side light. Cheeks beside the nose are now full.
- Clouds glowed at night, sunset was too red, faces indoors at night too dark.
- `transition` was rejected by the show checker.
- Weather written as a single word stopped a render; unknown weather, seasons, effects and props are now reported before rendering.
- Grass threw green light onto faces, so chins looked olive. Grass and leaves now light their surroundings neutrally.
- Mimi's and Leo's skin had become darker than in the approved models, and their eyes smaller. Both follow the approved values again; a test guards this.
- Half-closed eyelids sloped inwards, so "sleepy", "proud" and "love" looked sly. They now fall outwards.
- Foreground flowers could cover a face. They are removed from the camera's view automatically, and the check now tests nine points per face instead of one.
- The flowers of a meadow stood in different places at preview and final quality, so a preview check said little about the final.
- Floating petals and leaves looked like dark specks against the sky.
- Held props stuck out sideways and were too large; `start` and `end` of props did nothing. Props are now carried upright, stems in the fist, other things on the open hand or between both hands.
- Word recognition gave different results on every run and once lost a minute of a song. It is now repeatable, understands more, and word times are measured from the sound.
- The automatic plan ignored animals named in the words, jumped between places inside a section and never changed the light.
- Hard folds beside the mouth when singing. Skin around the lips now follows elastically.
- Animals stretched unnaturally in jumps; confetti looked dark against the sky.
- Settings for size, preset and loudness in `studio.toml` were not used everywhere.
- A render that was killed just as a shot finished left a "worker busy" mark on that shot.
- A sound package tried to send usage statistics. This is switched off.
- Killed render processes kept their marks and slowed the others.
- `analyse()` assumed another sample rate than all other sound functions.

## Before 1.0

"Beep Beep Farm Dance", kept unchanged in `legacy/`.
