# Troubleshooting

| What you see | Cause and remedy |
|---|---|
| `No matching distribution found for bpy` | Wrong Python. It must be 3.13, 64 bit. |
| `libXrender.so.1: cannot open shared object file` or similar | Linux without desktop libraries: `sudo apt-get install -y libx11-6 libxrender1 libxfixes3 libxi6 libxkbcommon0 libxext6 libsm6 libice6 libgl1` |
| `CUEW initialization failed`, `HIPEW initialization failed` | Harmless. Blender looked for a graphics card and found none. |
| `ffmpeg` missing in `doctor` | Install it and open a new terminal. |
| `No module named pkg_resources` | `pip install "setuptools<81"` |
| Singing says the voice model is missing | `python -m studio voices` |
| `produce` stopped | Run the same command again. `shows/<name>/production.json` holds the error of the stage. |
| The words are wrong | `--lyrics words.txt` with the real text, then `--again words`. |
| A shot is good but was "corrected" | Edit it in `show.json`; the film is planned only once. `earlier/` keeps replaced plans. |
| "belong to other versions of these shots" | Code or shot changed since the reel was made. Use the same project version, or let the shots render again. |
| `check` reports PROBLEM | The message names shot and entry. Correct the show file. |
| Rendering stops with "incomplete" | `status` shows failed frames and the error. Correct it, then `redo` the shot. |
| Everything renders again after an update | Code that draws pictures changed; old frames would not match. For a long render work on a copy of the project. |
| Rendering is slow | See [RENDERING](RENDERING.md#speed-measured). Use `draft` until the timing is right. Leave two threads per worker. |
| Computer runs out of memory | `--workers 1`. A shot needs 1.5 to 3 GB. |
| Disk full | `python -m studio clean my_song`, then with `--delete`. |
| The mouth moves wrongly | Give the exact lyrics: `plan ... --lyrics words.txt`. Check `clock.first`. |
| Lips early or late in the finished film | `python -m studio qc my_song --sound` measures it. |
| A hand goes through something | `reach` to a point in front of it, or move the prop. |
| Feet slide | Use `travel`, not `path`, for walking. |

If nothing helps, run `python -m studio doctor` and the test of the module concerned, and read its first error.
