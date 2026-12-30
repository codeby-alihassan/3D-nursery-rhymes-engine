# Extending the studio

First check whether a JSON file is enough: [new character](CHARACTERS.md#a-new-character-without-programming), [new movement](ANIMATION.md#a-new-movement-without-programming).

After any addition, `python -m studio list` shows it, the show checker knows it, and the tests that run over all clips, sets, lights and characters include it by themselves.

**Movement in Python** (`studio/animation/clips.py`): a function of the beat that returns a pose.

```python
@clip("nod_twice", beats=2, energy=.3, tags="yes okay")
def nod_twice(b):
    """Two friendly nods."""
    return blend(idle(b), 1., nx=.25 * abs(math.sin(math.pi * b)), smile=.7)
```

**Place** (`studio/environments/sets.py`): a function with `@register("beach", light="noon")` that returns a `Set`. Vehicles are in `rides.py`: the vehicle stands still and `belt` and `passing` move the landscape. Give it a ground function, objects (`s.add`), marks, and `s.ticks` for things that move. Keep the area from −3 to 3 m in x and −2 to 2 m in y free.

**Outfit, hairstyle, accessory** (`studio/characters/outfits.py`, `styles.py`): a function added to `OUTFITS`, `STYLES` or `WEAR`.

**Theme** (`studio/planning/treatment.py`): one entry in `THEMES` with the words that call it, places, light, dances, hooks, clothes and props.

**Prop** (`studio/environments/kit.py`): a function that returns one object standing on z = 0.

**Light**: one entry in `PRESETS` in `studio/lighting/__init__.py`.

**Story**: a function with `@arc(name, words, themes, about=...)` in `studio/planning/story.py` that changes feelings, looks and things held on finished shots.

**Staging**: a function with `@staging(name, kids, guests, beats)` in `studio/planning/staging.py` that places people and camera of one shot.

**Correction**: a function with `@remedy("name of the check")` in `studio/planning/repair.py`.

**Hook**: a function with `@hook("name", beats)` in `studio/planning/hooks.py` that returns a shot.

**Check**: a function with `@check(name, group, what it finds)` in `studio/qc/`, returning `found(name, is_bad, detail)`. Then add a good and a bad example to `tests/test_qc.py`; without them the suite fails.

**Export format**: one entry in `FORMATS` in `studio/export/deliver.py`.

**Module**: a new folder in `studio/`, its functions called from `cli.py`, its tests in `tests/test_<module>.py`, its manual in `docs/`, a line in ARCHITECTURE.md. If it changes pictures, add the folder to `engine_key()` in `studio/planning/show.py`.

## Before you finish

1. `python -m pytest`
2. `python -m studio qc wake_up_farm --scene`
3. Render one frame and look at it.
4. Write the change into CHANGELOG.md.
