"""Builds the third example production: python -m studio make shows/big_red_bus
Song (words, tune, band, singing voices) -> show.json (the editable shot list) -> ready to render."""
import json
from pathlib import Path
from studio.audio import io
from studio.planning.director import BUSES, diagonal
from . import song

HERE = Path(__file__).parent; TITLE = song.TITLE; END = 26.7; KIDS = ("zuri", "sana", "bo", "lila")
WARDROBE = dict(lila=dict(outfit=dict(style="hoodie", top="#ffc93c", bottom="#3f8fbf", lining="#fff7e0", shoe="#ff6f61")))      # her own clothes are pyjamas
ROW = dict(zuri=-2.0, sana=-1.12, bo=-.24, lila=.62)      # places at the open side; the driver stands at the wheel
FRONT = diagonal(4)                                         # places for the views from the front


def ride(light="morning", view="country", **k): return dict(set="bus", light=light, set_opts=dict(season="summer", view=view, seed=2, **BUSES["red"], **k))


def who(name, x, y, *clips, **k):
    """Cast entry. clips: (clip, start beat, options)."""
    return dict(name=name, at=[x, y], play=[dict(clip=c, start=b, **(o[0] if o else {})) for c, b, *o in clips], **k)


def shots():
    cam = lambda a, b, w=1.: dict(start=a, end=b, at="camera", weight=w); joy = lambda a, b, k=.7: dict(emotion="joy", start=a, end=b, amount=k); L = []
    kid = lambda n, *c, y=-.34, x=None, **k: who(n, ROW[n] if x is None else x, y, *c, **k); otto = lambda *c, **k: who("otto", 1.66, .068, *c, facing=78, **k)
    L.append(dict(id="010", start=0, end=4, **ride(), hook="big_face", lyric="All aboard!", notes="Hook: the bus itself looks at us with its big round eyes, honks twice, and grandfather Otto calls everybody aboard.", camera=dict(size="full", yaw=50, target=[1.80, -.10, 1.08], dolly=1.66, height=4, move="reveal", amount=.45),
        cast=[otto(("honk", -8.5), ("drive", 2, dict(blend=.5)), look=[dict(start=-2, end=1.2, at=[9, -1, 1.4]), cam(1.4, 5)], feel=[joy(0, 5)])] + [kid(n, (c, -4), x=FRONT[i][0], y=FRONT[i][1], facing=44, look=[cam(-1, 5, .8)], feel=[joy(0, 5)], seed=i) for i, (n, c) in enumerate((("zuri", "wave"), ("sana", "clap"), ("lila", "wave"), ("bo", "groove")))]))
    L.append(dict(id="020", start=4, end=8, **ride(), lyric="Hop on the big red bus!", notes="Four friends in a row, one hop on the first word, then they dance; the farm rolls past behind them.", camera=dict(size="cowboy", yaw=6, move="truck_right", amount=.6, on=list(KIDS), dolly=.88, offset=[0, -.06]),
        cast=[kid("zuri", ("jump", 2.8), ("twist", 5.2, dict(blend=.5)), look=[cam(3, 9, .8)], feel=[joy(4, 9)], seed=1), kid("sana", ("jump", 2.8), ("clap", 5.2, dict(blend=.5)), look=[cam(3, 9, .8)], feel=[joy(4, 9)], seed=2), kid("bo", ("jump", 2.8), ("groove", 5.2, dict(blend=.5)), look=[cam(3, 9, .8)], feel=[joy(4, 9)], seed=3, y=-.42), kid("lila", ("jump", 2.8), ("side_reach", 5.2, dict(blend=.5)), look=[cam(3, 9, .8)], feel=[joy(4, 9)], seed=4), otto(("drive", -4))]))
    L.append(dict(id="030", start=8, end=12, **ride(), lyric="Beep, beep, sing with us!", notes="Otto presses the horn on both beeps, then turns to the viewer and sings along.", camera=dict(size="medium", yaw=25, target=[1.42, -.05, 1.33], dolly=1.12, height=3, move="push", amount=.5),
        cast=[otto(("honk", 4), ("drive", 10, dict(blend=.4)), look=[dict(start=6, end=9.4, at=[9, -1, 1.4], weight=.6), cam(9.6, 13)], feel=[joy(9, 13)]), kid("lila", ("clap", 4), x=.70, look=[dict(start=7, end=9.6, at="otto", weight=.6), cam(9.9, 13)], feel=[joy(8, 13)], facing=14, seed=4)]))
    c = dict(zuri=-1.98, sana=-1.16, cow=-.36, bo=.40, lila=1.04)      # a gap in the row for the cow
    L.append(dict(id="040", start=12, end=16, **ride(speed=0.), lyric="Wave to the cow, moo, moo!", notes="The bus stops. A cow pops up between the friends and sings her moo; everybody waves.", camera=dict(size="cowboy", yaw=4, height=5, move="push", amount=.5, on=["zuri", "sana", "lila"], dolly=.84, offset=[0, -.07]),
        cast=[kid("zuri", ("wave", 8), x=c["zuri"], look=[cam(11, 13.2, .8), dict(start=13.3, end=14.6, at="cow", weight=.8), cam(14.8, 17)], feel=[joy(12, 17)], facing=12, seed=1), kid("sana", ("wave", 8, dict(mirror=True)), x=c["sana"], look=[cam(11, 13, .8), dict(start=13.1, end=14.9, at="cow", weight=.8), cam(15.1, 17)], feel=[dict(emotion="surprised", start=13.2, end=14.2, amount=.6), joy(14.4, 17)], facing=10, seed=2), kid("bo", ("clap", 8), x=c["bo"], look=[cam(11, 13.3), dict(start=13.4, end=14.8, at="cow", weight=.7), cam(15, 17)], feel=[dict(emotion="surprised", start=13.4, end=14.6, amount=.7), joy(14.8, 17)], y=-.42, facing=-8, seed=3), kid("lila", ("wave", 8, dict(mirror=True)), x=c["lila"], look=[cam(11, 13.2, .8), dict(start=13.3, end=14.6, at="cow", weight=.8), cam(14.8, 17)], feel=[joy(12, 17)], facing=-12, seed=4),
              who("cow", c["cow"], 1.62, ("bounce", 8), ("call", 14, dict(blend=.3)), look=[cam(11, 17)], scale=1.2, path=[[11, c["cow"], 1.62, 0, -.55, "hold"], [12.7, c["cow"], 1.62, 0, -.55, "hold"], [13.7, c["cow"], 1.62, 0, .13, "pop"], [18, c["cow"], 1.62, 0, .13, "smooth"]]), otto(("drive", 8), look=[dict(start=11, end=17, at="cow", weight=.6)], feel=[joy(13, 17)])]))
    L.append(dict(id="050", start=16, end=20, **ride("noon", bumps=song.BUMPS), lyric="Bumpety bump, woo hoo!", notes="Four bumps in the road, one per beat: bus, friends and suitcases hop together.", camera=dict(size="wide", yaw=20, target=[.35, -.2, 1.08], dolly=1.42, height=2, move="truck_right", amount=.6),
        cast=[kid(n, (c, 12, dict(mirror=bool(i % 2))), look=[cam(15, 21, .8)], feel=[joy(16, 21)], facing=10, seed=i) for i, (n, c) in enumerate((("zuri", "hop"), ("sana", "pump"), ("bo", "hop"), ("lila", "disco")))] + [otto(("drive", 12), look=[cam(18, 21, .6)], feel=[joy(17, 21)])]))
    L.append(dict(id="060", start=20, end=END, **ride("golden"), lyric="Everyone rides with us!", notes="Evening light, the whole bus from the front, arms up on the last word, a last honk with the final chord on beat 24.", camera=dict(size="wide", yaw=56, target=[1.55, -.1, 1.10], dolly=1.36, height=5, move="pull", amount=.45, offset=[0, .05]),
        cast=[kid(n, (c, 16), ("arms_up", 22.2 + .15 * i, dict(blend=.8)), look=[cam(19, 28)], x=FRONT[i][0], y=FRONT[i][1], feel=[joy(20, 28)], facing=40, seed=i) for i, (n, c) in enumerate((("zuri", "groove"), ("sana", "clap"), ("lila", "side_reach"), ("bo", "groove")))] + [otto(("drive", 16), ("honk", 23.5, dict(blend=.4)), ("drive", 25, dict(blend=.5)), look=[cam(19.5, 28, .9)], feel=[joy(20, 28)])], fx=[dict(kind="confetti", beat=24, at=[.4, -.6, 2.3])]))
    return L


def show(info, audio="audio/mix.wav"):
    from studio.planning.treatment import treat
    d = treat(song.LYRICS, TITLE, song.BPM, cast=[*KIDS, "otto"], place="bus", recent=[])
    return dict(version=1, title=TITLE, slug="big-red-bus", fps=30, size=[1920, 1080], clock=dict(bpm=song.BPM), audio=dict(mix=audio, voice="audio/voice.wav", sounds={"otto": info["spoken"] + info["sung"], "*": info["sung"]}), post=dict(glow=.18, fade_out=.35, titles=[dict(text=TITLE, start=24.1, end=END, at=[.5, .14], size=.105)]), direction=dict(theme=d["theme"], mood=d["mood"], cast=d["cast"], home="bus", why=d["why"] + ["Clothes: Lila leaves her pyjamas at home and wears a yellow hoodie."]), wardrobe=WARDROBE, shots=shots())


def main(log=print):
    mix, stems, info = song.build(); a = HERE / "audio"; a.mkdir(exist_ok=True); io.save(a / "mix.wav", mix); io.save(a / "voice.wav", stems["voice"]); (a / "song.json").write_text(json.dumps(info, indent=1, default=float)); d = show(info); (HERE / "show.json").write_text(json.dumps(d, indent=1, default=float)); log(f"{TITLE}: {info['seconds']:.1f} s of music, {len(d['shots'])} shots -> {HERE / 'show.json'}"); return HERE / "show.json"
