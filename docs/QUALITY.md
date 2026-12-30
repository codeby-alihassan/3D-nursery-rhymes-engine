# Quality

## Standards

| Area | Standard |
|---|---|
| Characters | on model in every shot; always dressed; no holes, no skin through clothes |
| Faces | eyes alive, blinking, looking somewhere on purpose; mouth in sync within 2 frames |
| Movement | on the beat; planted feet do not slide; nothing jumps between frames; nobody freezes unintentionally |
| Picture | faces inside the frame and unobstructed; no burnt-out or black areas; no flicker; clean, sharp |
| Pace | face within 1.5 s, change within 3 s, no more than 5 cuts and 3 bursts in 10 s |
| Sound | −14 LUFS ± 1, true peak below −1 dB, no clicks, gaps or distortion |
| Delivery | exact length, picture and sound start together, correct colour tags, plays from start to end |

## Automatic checks

```bash
python -m studio qc my_song --scene
```

before rendering (a few seconds per shot), and

```bash
python -m studio qc my_song --redo
```

after it. The report is `qc.md` in the output folder, with a contact sheet. `--redo` puts defective frames aside; the next `render` replaces only those.

**Scene:** faces in frame, faces visible, feet on the ground, no sliding feet, no collisions, clothes fit, hands outside head, camera placement, no jerks, keeps moving. "Faces visible" sends nine rays to every face and fails when more than 15 % of it is covered.
**Render:** frames complete, not blank, not frozen, no flicker, steady light, well exposed, clean picture, sharp picture.
**Sound and sync:** loudness, no overload, no gaps, no clicks, balanced, sound fits picture, tempo matches, mouth in sync.

`tests/test_qc.py` runs every check on a good and on a deliberately broken example. A check without such a proof makes the test suite fail, so none can be added unproven.

## Corrections

`produce` corrects what the scene check finds before a single frame is rendered (`studio/planning/repair.py`). Every fault has a remedy that is tried gently, then firmly: the camera goes back or holds still, people move apart, a movement gets more time and only then gives way to a quieter one, a prop is put down. If nothing helps, the shot gets a plain staging. The best version that was measured is kept, never a worse one, and what stays open is listed in `PRODUCTION.md`.

## Checks by eye

Programs do not see everything. Before a delivery a person looks at:

1. the storyboard, before rendering: does the story read without sound?
2. the contact sheet: is every character on model, is the picture appealing?
3. one frame of each shot at full size: eyes, mouth, hands, edges of clothes
4. the whole film with sound, once at normal speed, once without sound

Findings "to look at" in the report are for this step.
