# Export and delivery

```bash
python -m studio export my_song --formats youtube_1080p,master --thumb 40 --thumb-text "My Song" --audio wav,mp3
```

| Format | Content |
|---|---|
| youtube_1080p | H.264 High, AAC 384 kbit/s, for upload |
| youtube_4k | the same at 3840×2160, enlarged unless the show's `size` is 4K |
| vertical_1080p | 1080×1920, the middle cut out, for Shorts |
| hevc_1080p | smaller file, 10 bit |
| web_720p | for messages and previews |
| master | ProRes 422 HQ with uncompressed sound, for archives and editing |

`--fps 24`, `25` or `60` changes the frame rate of the file (frames are dropped or repeated; the film is not rendered again). `--thumb` is the number of a film frame; the cover picture stays below YouTube's 2 MB.

Every file is decoded completely and checked: size, frame rate, number of frames, length, colour tags, sound format, equal start and length of picture and sound, loudness, peaks, fast start. The result is written to `delivery.json`. Any other file can be checked too:

```bash
python -m studio validate film.mp4 --fps 30
```

## Backup

```bash
python -m studio backup
```

makes a zip of the project without rendered output, reads every file back and compares it.

To check a backup later, unpack it and run this in the folder where you unpacked it (one level above the project folder):

```bash
sha256sum -c animation-studio/CHECKSUMS.sha256 --quiet
```

No output means that every file is intact.

Uploading to YouTube is not part of the studio; a person does that.
