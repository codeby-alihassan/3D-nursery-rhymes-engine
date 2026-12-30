# Known limits and next steps

Written plainly so nobody is surprised. How far each part has been checked is in [STATUS](STATUS.md).

## Limits today

**Speed.** On a 4-core processor a final 1080p frame takes 20 seconds or more, so a 2:30 film needs about a day. The target of one to two hours needs a graphics card, or several computers. Neither has been tested, because renting one was not approved. No speed claim is made.

**Cloud sessions.** A chat session in the cloud has no folder that outlives it. A full film renders for about a day there, and if the session is reclaimed before the reels were copied elsewhere, finished frames are lost (the plan, the characters and the corrections are not, if they were committed). Safer: render on your own computer, or hand over the reels as files now and then. Reels do not belong in the repository.

**Looks.** The second generation of faces is rounder, softer and friendlier than the first. Whether the films reach or outclass the best-known channels is for viewers to judge; it is not proven. Weak spots that are visible close up: folds in clothes stay the same when a limb bends, bangs do not move with the wind, the edges of some hair ties are a little jagged, printed stars smear slightly at the inner knee of the pyjamas.

**Singing.** The built-in voice is clear and in tune but synthetic. Releases should use a recorded or licensed voice.

**Automatic direction.** The planner chooses theme, cast, clothes, places and light from the words, and avoids repeating earlier films. It understands English words from fourteen themes (songs in other languages through the recogniser's translation) and tells one of ten story arcs; irony and stories told between the lines escape it. A brief written by a person or a chat that has read the lyrics makes a clearly more personal film.

**New characters** are combinations of tested hair, clothes, bodies and colours. They are new people, not new designs: a new hairstyle or garment is still written in Python.

**Editing a song** works on bar lines of steady music. It cannot write a new ending or a new verse.

**Lip-sync.** The built-in singer is English only. Songs in other languages use the pronunciation library of that language; this has not been watched in a film yet.

**Clothing and hair simulation.** Skirts, pigtails and hair tips swing by springs, not by cloth simulation.

**Hands and objects.** Stems are held in the fist, other things stand on the open hand or are carried between both hands. Fingers do not close around every shape individually, and two people cannot yet carry one object together.

**Platforms.** Tested on Linux only.

**4K.** The export enlarges 1080p frames. For real 4K set the show's `size` to 3840×2160. One such frame was rendered and checked (224 seconds with two of four processor cores while other renders were running, 4.6 GB of memory). A complete 4K film has not been rendered.

**Frame rate.** Set `fps` in the show. Tests prove that 24, 25, 30 and 60 pictures per second keep every movement on the beat. Complete films were made at 30.

**Voice separation** is good enough for timing, not for a clean solo track.

## Next steps, in order of value

1. A speed test on one graphics card (needs approval of the cost).
2. Owner's decision on the studio versions of Mimi and Leo.
3. More places (space, under water, supermarket, bus from inside) and more hairstyles and garments.
4. A bus and other vehicles that children can sit in.
5. Folds that deepen when an elbow or knee bends.
6. A browser page for the storyboard, to change shots without editing JSON.
7. Spanish and Hindi pronunciation.
