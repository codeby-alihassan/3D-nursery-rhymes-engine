# Sound

Everything inside is 48 kHz. Any audio or video file can be read.

## Analysing a finished song

```bash
python -m studio analyse song.wav --words
```

Finds tempo, beats, bars, sections, energy and vocal entries, and with `--words` the sung words with their times. With `--lyrics words.txt` your own text is aligned to the recording, which is more reliable than recognition.

Recognition gives the same answer on every run, and every word is moved to the measured start of its sound. Measured on two songs: words within 0.1 s of the true time rose from 23 % to 52 % (Beep Beep Farm Dance, full mix) and from 9 % to 73 % (Good Morning, Farm!). About two thirds of the words of a dense mix are understood correctly, so read the planned words before relying on them.

Measured on test songs with a known tempo: 123.9 for 124 and 138.0 for 138 beats per minute.

Other languages: `produce --language es` (or `hi`, `ur`, `de` ...) uses a larger model, takes the meaning in English for the direction, and the pronunciation of that language for the mouth. Where nobody can be understood, `lipsync.from_voice` opens the mouth with every syllable it hears.

## Editing a finished song

`produce` works on a copy. `studio/audio/edit.py` cuts silence at both ends, sets the loudness and fades an abrupt end. With `--seconds 90` it shortens or lengthens the song: it compares all bar lines and jumps only where the music before and after the join is alike and no word is cut, at most two cuts, joined over 40 milliseconds. If there is no good place it says so and leaves the length alone. `--keep-song` leaves everything as it is.

## Improving a voice recording

```python
from studio.audio import io, voice

x = io.load("take1.wav")
y = voice.process(x, preset="sung", tuning=dict(key=0, strength=.8))    # C major
io.save("take1_clean.wav", y)
```

| Step | Function |
|---|---|
| Noise reduction | `denoise` |
| Low rumble, tone | `highpass`, `lowpass`, `eq` |
| Dynamics, sibilance | `compress`, `deess` |
| Pitch | `tune` (to a key, or to given notes) |
| Timing | `retime` (pitch stays) |
| Level | `normalise`, `limit` |
| Voice out of a finished mix | `separate` |

`separate` uses position and harmonic structure. It is good enough for lip-sync and word recognition, not for a clean solo voice.

## Singing without a singer

`studio.audio.singing.sing_line(text, notes, clock, voice="heart")` sings. Notes are `(pitch, start beat, length)`, one per syllable. `choir` sings several voices together. The voices `heart, bella, emma, puck` are synthetic (Kokoro-82M, Apache 2.0) and imitate nobody.

Honest assessment: words are clear (90 % recognised by a listener program when the voice is alone, about 59 % in the full mix) and the pitch is exact, but it does not have the warmth of a real child or a professional singer. For a release, a recorded singer, or a licensed voice, is the better choice; the whole chain accepts one.

`studio.audio.band` plays drums, bass, ukulele, marimba, glockenspiel, accordion, whistle and effects such as rain, drops, splashes and whooshes. `backing(..., groove=)` has four styles: `farm` (country dance), `puddle` (bouncy marimba with a strolling bass), `ride` (rolling train beat with brushes and plucked strings) and `lullaby` (music box without drums). Every sound is computed, so there are no sample licences.

## Mixing

`mix.mixdown({"voice": v, "music": m, "fx": f})` makes room for the voice, balances, and sets the loudness to −14 LUFS with true peaks below −1 dB. The report says what was reached.

## Rights

Use only songs, recordings and voices you own or have permission for, and write the source in the production's `NOTES.md`.
