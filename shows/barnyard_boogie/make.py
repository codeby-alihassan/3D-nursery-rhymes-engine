"""Builds the fourth example production, a film without people: python -m studio make shows/barnyard_boogie
Song (words, tune, band, singing voices) -> show.json (the editable shot list) -> ready to render."""
import json
from pathlib import Path
from studio.audio import io
from . import song

HERE = Path(__file__).parent; TITLE = song.TITLE; END = 27.2
WARDROBE = dict(cow=dict(wear=["flower"]), duck=dict(wear=[dict(item="scarf", color="#e2342c")]), pig=dict(wear=["straw_hat", dict(item="bowtie", color="#3f8fe8")]), sheep=dict(wear=[dict(item="bowtie", color="#7d6be0")]), chick=dict(wear=["party_hat"]))
ROW = dict(sheep=(-2.1, .35), cow=(-1.05, 0), duck=(-.12, -.45), pig=(.85, 0), chick=(1.52, -.45))


def inside(**k): return dict(set="barn", light="lantern", **k)


def star(name, *clips, at=None, **k):
    """An animal on two legs that sings. clips: (clip, start beat, options)."""
    return dict(name=name, at=list(at or ROW[name]), stand=True, sing=True, play=[dict(clip=c, start=b, **(o[0] if o else {})) for c, b, *o in clips], **k)


def bales():
    """A wall of hay, two rows laid like bricks."""
    return [dict(prop="hay", kind="square", at=[(i - 1.5 - .5 * k) * .95, -1.0 + .02 * (i % 2), .44 * k], facing=(3, -2, 1, -3, 2)[i], s=1.05) for k in (0, 1) for i in range(4 + k)]


def shots():
    L = []; up = lambda n, b, x, y, low, z=0.: [[-2, x, y, 0, low, "hold"], [b, x, y, 0, low, "hold"], [b + .7, x, y, 0, z, "pop"], [6, x, y, 0, z, "smooth"]]
    row = (("cow", 0., -.92, 0., -.66, 0.), ("duck", 1., .0, -.42, .02, .58), ("pig", 2., .92, 0., -.60, 0.))
    L.append(dict(id="010", start=0, end=4, **inside(), hook="pop_up", lyric="", notes="Hook: horns and a hat peek over a wall of hay from the first frame; cow, duck and pig pop up behind it one after another, each on its own beat.", camera=dict(size="medium", target=[0, 0, 1.12], dolly=1.26, fstop=5., move="push", amount=.35), props=bales(),
        cast=[star(n, ("stand", -8), ("groove", b + .9, dict(blend=.5)), at=(x, y), path=up(n, b, x, y, low, z)) for n, b, x, y, low, z in row], fx=[dict(kind="stars", beat=3., at=[0, .6, 1.2], n=50)]))
    L.append(dict(id="020", start=4, end=8, **inside(), lyric="Do the barnyard boogie!", notes="The whole band on the barn floor, everybody with a movement of their own, under the coloured lights.", camera=dict(size="wide", yaw=-10, dolly=.88, move="pull", amount=.4),
        cast=[star("cow", ("twist", -4)), star("duck", ("groove", -4)), star("pig", ("groove", -4)), star("sheep", ("clap", -4)), star("chick", ("hop", -4))]))
    L.append(dict(id="030", start=8, end=12, **inside(), lyric="Stomp with the cow, moo, moo!", notes="The cow leads, a stomp on every beat, seen from below; the chick tries to keep up.", camera=dict(size="full", yaw=14, height=-4, dolly=.84, move="push", amount=.6, on=["cow", "chick"]),
        cast=[star("cow", ("stomp", 4), ("call", 10, dict(blend=.3)), at=(-.35, 0)), star("chick", ("stomp", 4), ("groove", 10, dict(blend=.3)), at=(.62, -.45))]))
    L.append(dict(id="040", start=12, end=16, **inside(), lyric="Flap with the duck, quack, quack!", notes="Close to the floor with the small ones; wings up, feathers of light behind them.", camera=dict(size="full", yaw=-14, move="truck_right", amount=.5, on=["duck", "chick"]),
        cast=[star("duck", ("flap", 8), ("arms_up", 14, dict(blend=.4)), at=(-.32, -.2)), star("chick", ("flap", 8), ("hop", 14, dict(blend=.4)), at=(.42, 0))]))
    L.append(dict(id="050", start=16, end=20, **inside(), lyric="Spin with the pig, oink, oink!", notes="A full turn on the first half, a proud pose on both oinks; cow and sheep clap.", camera=dict(size="full", yaw=8, move="orbit_left", amount=.5),
        cast=[star("pig", ("spin", 16), ("disco", 18, dict(blend=.35)), at=(0, -.15)), star("cow", ("clap", 12), at=(-1.25, .5), facing=14), star("sheep", ("clap", 12, dict(mirror=True)), at=(1.25, .5), facing=-14)]))
    L.append(dict(id="060", start=20, end=END, **inside(), lyric="Everyone boogie, hey, hey, hey!", notes="All together, three jumps on three heys, arms stay up on the last chord, confetti and the title.", camera=dict(size="wide", yaw=6, dolly=.97, move="reveal", amount=.5, offset=[0, .05]),
        cast=[star(n, (c, 16), ("arms_up", 21.8 + .1 * i, dict(blend=.5))) for i, (n, c) in enumerate((("cow", "groove"), ("duck", "twist"), ("pig", "groove"), ("sheep", "twist"), ("chick", "hop")))], fx=[dict(kind="confetti", beat=22, at=[-.8, .5, 1.8]), dict(kind="confetti", beat=24, at=[.6, .3, 2.0])]))
    return L


def show(info, audio="audio/mix.wav"):
    from studio.planning.treatment import treat
    d = treat(song.LYRICS, TITLE, song.BPM, cast=list(ROW), place="barn", recent=[])
    return dict(version=1, title=TITLE, slug="barnyard-boogie", fps=30, size=[1920, 1080], clock=dict(bpm=song.BPM), audio=dict(mix=audio, voice="audio/voice.wav", sounds={"*": info["sung"]}), post=dict(glow=.22, fade_out=.35, titles=[dict(text=TITLE, start=24.1, end=END, at=[.5, .14], size=.105)]), direction=dict(theme=d["theme"], mood=d["mood"], cast=d["cast"], home="barn", why=[w for w in d["why"] if not w.startswith(("Accessories", "Light", "Places"))] + ["Place: one evening inside the barn, under strings of lights."]), wardrobe=WARDROBE, shots=shots())


def main(log=print):
    mix, stems, info = song.build(); a = HERE / "audio"; a.mkdir(exist_ok=True); io.save(a / "mix.wav", mix); io.save(a / "voice.wav", stems["voice"]); (a / "song.json").write_text(json.dumps(info, indent=1, default=float)); d = show(info); (HERE / "show.json").write_text(json.dumps(d, indent=1, default=float)); log(f"{TITLE}: {info['seconds']:.1f} s of music, {len(d['shots'])} shots -> {HERE / 'show.json'}"); return HERE / "show.json"
