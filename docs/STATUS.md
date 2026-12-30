# What is finished, and how far it has been checked

Honest state of version 1.2.0. "Finished" means that rendered results were looked at. One example film, "Good Morning, Farm!" (653 frames, made with a version before 1.2.0), was rendered completely, checked and exported. "Puddle Parade" stopped at 308 of 429 frames, "Barnyard Boogie" at 183 of 389, and of "Big Red Bus" there are test pictures only. "Written" means that the code is there and was tried with numbers, without a single picture: it has not carried a whole film yet. By the owner's decision no film, frame or video was rendered for this version; the first complete production is the test.

| Part | State | Seen working | Not seen yet |
|---|---|---|---|
| Characters, clothes, hair, faces | finished | rendered, looked at, automatic tests | in films by other people's songs; the owner has not approved the new Mimi and Leo |
| 80 movements, emotions, lip-sync | finished; the ten of December 2026 only measured and seen in still pictures, not yet in motion | many of them in one complete and two partly rendered example films, automatic tests | the corrections of elbows, twirls, arrivals and steps made last: measured with numbers, not looked at in pictures |
| Places, light, weather, cameras | finished | rendered, looked at, automatic tests | |
| 16 stagings (who stands where) | finished | one picture of each was looked at | corrections made after that; a complete film with them |
| Song analysis and word recognition | finished | several songs, measured against known times | languages other than English |
| Song editing (`audio/edit.py`) | written | cuts stay on the beat, tempo unchanged, loudness: with a synthetic song | how a cut sounds in a real song; listen to it |
| Mouth movement straight from the voice | written | finds syllables and vowels of a synthetic voice | a real song without recognised words |
| New characters (`characters/invent.py`) | written | valid sheets, names, distance to others; one was built and measured in every shot of a film; recipes are those of existing characters | pictures: look at every new face with `preview` before a render |
| Ten story arcs, brief | written | plans for fourteen kinds of songs without mistakes, storyboards read | on screen |
| Corrections before rendering (`planning/repair.py`) | written | the real scene check over a whole planned film (51 shots, 2:29): 45 were clean at once, 6 were corrected, all 51 measured clean at the end; about 20 seconds per shot | whether a corrected shot also looks better to a person |
| One command (`produce`) | written | song to plan with two real runs, continuing, changed wishes, failures; the later stages with stand-ins for Blender and the video encoder | the whole way to the finished film in one go |
| Rendering, resuming, several processes | finished | one complete and two partly rendered short films, interrupted and continued; automatic tests | a film of more than 22 seconds; a complete film with version 1.2 |
| Safe reels, shares for several computers | written | shares are complete and even | writing and restoring real reels; several computers |
| Frame inspection, export, upload files | finished | inspection and YouTube 1080p with one complete short film; the other formats, the cover picture and the upload text in automatic tests | inspection and repeated frames driven by `produce` |
| `tools/setup.sh` | written | a complete installation into an empty environment on Linux, `doctor` says Ready; ffmpeg and system libraries were there before | on a fresh computer; macOS |
| Graphics card | prepared | | never tried: no card was available. No speed is promised |

The numbers behind these statements are in [QUALITY](QUALITY.md), [RENDERING](RENDERING.md) and [AUDIO](AUDIO.md). When something in the right-hand column has been seen working, move it.
