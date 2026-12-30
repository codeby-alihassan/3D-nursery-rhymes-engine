# Quick start: your first film

For people who do not program. Claude does the work; you give the song, look at the pictures and decide.

**Know this before you begin**

- The studio has finished one short film (22 seconds). It has **not yet** made a long film with the one command described here. Your first film is also the first real test, so begin with a **short version of about 30 seconds**.
- Calculating the pictures is slow without a graphics card. 30 seconds of film: about 5 to 7.5 hours. 2:30 minutes: about 24 to 38 hours. These are estimates from measured pictures.
- Use only a song that you own or have a licence for.
- The project on GitHub is public at the moment. Never let the song be saved there.

## 1. Open the studio

1. Go to [claude.ai/code](https://claude.ai/code) and sign in.
2. If it asks, connect GitHub and approve.
3. Start a new session and choose the repository `3D-nursery-rhymes-engine`.

## 2. Send this message

Attach your song file, put in your own title, and send:

> MAKE A VIDEO from the attached song. The title is "My Song".
> Make a short version of about 30 seconds first.
> Install the studio, plan the film and stop after the pictures.
> Do not start the long render until I say "go".
> Do not put the song or its words on GitHub.
> These are the real lyrics: (paste them here)

The lyrics matter most. Without them the studio must guess the words, and about one in three is wrong.

You can add wishes in your own words: "The hero is a shy boy called Omar", "It plays at the beach", "At the end everybody dances".

## 3. Look at the pictures

Claude shows you a storyboard with one small picture per shot. Ask yourself:

- Do I understand the story without sound?
- Is every face sweet and friendly? Ask for a close-up of every new character.
- Does something look strange, such as a hand, a dress or an object?

Say what you want to change, for example: "Shot 3 should be closer" or "Use other clothes for Omar". Ask for new pictures until you like them. This is quick; changing things after the render is slow.

## 4. Say "go"

**First save your film.** A chat in the cloud can pause or end, and its files disappear with it. Before you say "go", write:

> Save the film folder and the characters as two backup files and send them to me, as described in docs/COMPLETE_USER_MANUAL.md, chapter 5, step 9.

Download both files. Then:

> Go. Render the film, keep finished shots safe, and send me the finished parts from time to time.

Download every part that Claude sends you. You can stop at any time; finished pictures are kept. If the chat is lost, open a new one with the same repository, attach all of these files and write:

> Continue my film "My Song" from these files, as described in docs/COMPLETE_USER_MANUAL.md, chapter 5, step 9. Check that the plan is still the same before you render.

## 5. Watch and publish

Ask Claude for the finished film, the cover picture, the text for YouTube and the list of open points. Watch the film once with sound and once without. Then **you** upload it. The studio never publishes anything.

## The same on your own computer

For a long film your own computer is safer than a chat in the cloud, because it does not disappear. This was tested on Linux only. You need Python 3.13. In a terminal, one line after the other:

```bash
git clone https://github.com/codeby-alihassan/3D-nursery-rhymes-engine.git
```

```bash
cd 3D-nursery-rhymes-engine
```

```bash
bash tools/setup.sh
```

```bash
. .venv/bin/activate
```

Plan a short version and make the pictures. The song and the lyrics can lie anywhere outside the project folder; write their real places:

```bash
python -m studio produce ~/Music/my_song.mp3 --title "My Song" --lyrics ~/Music/lyrics.txt --seconds 30 --until pictures
```

Look at `output/my-song/storyboard/storyboard.png` and `shows/my_song/PRODUCTION.md`. When you like it, make the film. The same line also continues it after a stop:

```bash
python -m studio produce my_song --keep ~/film_parts
```

Your film is then in `output/my-song/delivery/`.

## If something goes wrong

Run the same command again; it goes on where it stopped. In a chat, write: "Read PRODUCTION.md and production.json of my film and tell me in simple words what failed."

Everything else is in the [complete user manual](docs/COMPLETE_USER_MANUAL.md): all parts of the studio, all commands, adding characters, and [what to do when something goes wrong](docs/COMPLETE_USER_MANUAL.md#11-when-something-goes-wrong).
