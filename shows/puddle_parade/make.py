"""Builds the second example production: python -m studio make shows/puddle_parade
Song (words, tune, band, singing voices) -> show.json (the editable shot list) -> ready to render."""
import json
from pathlib import Path
from studio.audio import io
from . import song

HERE = Path(__file__).parent; TITLE = song.TITLE; END = 26.7
RAIN = dict(set="street", set_opts=dict(wet=True, cars=False, season="spring"), light="overcast", weather=dict(kind="rain", box=[-8, 8, .9, 14]))      # the rain falls behind the children, so no streak crosses a face
coat = lambda top, trim, boot: dict(outfit=dict(style="raincoat", top=top, trim=trim, boot=boot))
WARDROBE = dict(ravi=coat("#66c454", "#d4f2c4", "#e2342c"), kai=coat("#ff6b5e", "#ffc2b8", "#2f8fe0"))
LEFT, RIGHT = (-1.12, -.50), (.98, -.70)      # where the puddles lie
SPLASH, JUMP = 12 - 1.25, 20.05 - 1.2                            # these start beats make the feet land on beats 12, 14 and on the cut at 20


def who(name, x=0., y=0., *clips, **k):
    """Cast entry. clips: (clip, start beat, options)."""
    return dict(name=name, at=[x, y], play=[dict(clip=c, start=b, **(o[0] if o else {})) for c, b, *o in clips], **k)


def shots():
    cam = lambda a, b, w=1.: dict(start=a, end=b, at="camera", weight=w); joy = lambda a, b, k=.7: dict(emotion="joy", start=a, end=b, amount=k); wet = lambda b, p, n=90, s=1.: dict(kind="splash", beat=b, at=[p[0], p[1], .1], n=n, size=s); L = []
    L.append(dict(id="010", start=0, end=4, **RAIN, hook="big_face", lyric="Drip, drop!", notes="Hook: Poppy under her umbrella hears the first drops, looks up, then shares the secret with the viewer.", camera=dict(size="medium_close", move="pull", amount=.35, on=["poppy"], yaw=8),
        cast=[who("poppy", 0, 0, ("groove", -4), look=[dict(start=-2, end=1.3, at=[.5, -1.2, 2.3]), cam(1.4, 5)], feel=[dict(emotion="surprised", start=-1, end=1.3, amount=.6), joy(1.7, 5)], seed=4)], props=[dict(prop="umbrella", hold="poppy", side="L", scale=1.)]))
    L.append(dict(id="020", start=4, end=12, **RAIN, lyric="Rain, rain, drip, drop, drip! Put my boots on, zip, zip, zip!", notes="Two friends join in; on 'zip, zip, zip' everybody stamps the boots on.", camera=dict(size="full", yaw=-12, move="truck_right", amount=.8),
        cast=[who("poppy", -1.2, -.05, ("groove", 0), ("stomp", 10, dict(blend=.4)), look=[cam(3, 13, .8)], facing=6), who("ravi", 0, -.3, ("side_reach", 0), ("stomp", 10, dict(blend=.4, mirror=True)), look=[cam(3, 13, .8)], seed=2), who("kai", 1.25, 0, ("twist", 0), ("stomp", 10, dict(blend=.4)), look=[cam(3, 13, .8)], facing=-6), who("duck", 2.05, -.35, ("flap", 0), sing=True, facing=-14)], props=[dict(prop="umbrella", hold="poppy", side="L", scale=1.)]))
    L.append(dict(id="030", start=12, end=16, **RAIN, lyric="Splash, splash, jump with me!", notes="Feet hit the water exactly on both splashes and on 'me'.", camera=dict(size="full", yaw=9, height="low", move="push", amount=.7, dolly=.92, offset=[0, -.02]),
        cast=[who("poppy", *LEFT, ("splash", SPLASH), look=[cam(11, 17, .8)], feel=[joy(12, 17)], facing=8), who("kai", *RIGHT, ("splash", SPLASH + 1), look=[cam(11, 17, .8)], feel=[joy(12, 17)], facing=-6), who("ravi", -.05, .05, ("splash", SPLASH + 1), look=[cam(11, 17, .8)], feel=[joy(12, 17)])], fx=[wet(12., LEFT), wet(13., RIGHT), wet(13.03, (-.05, .05), 50, .8), wet(14., LEFT), wet(15., RIGHT), wet(15.03, (-.05, .05), 50, .8)]))
    L.append(dict(id="040", start=16, end=20, **RAIN, lyric="Puddles, puddles, one, two, three!", notes="Dad counts and they all take off together; the biggest splash falls on the cut to the sunshine.", camera=dict(size="full", yaw=-6, height="low", move="bounce", amount=.9, dolly=.90, offset=[0, .03]),
        cast=[who("ravi", -1.62, -.1, ("clap", 12), ("jump", JUMP, dict(blend=.6)), look=[cam(15, 21, .8)], feel=[joy(18, 21)], facing=8), who("poppy", -.62, -.42, ("clap", 12), ("jump", JUMP, dict(blend=.6)), look=[cam(15, 21, .8)], feel=[joy(18, 21)]), who("kai", .46, -.42, ("clap", 12), ("jump", JUMP, dict(blend=.6)), look=[cam(15, 21, .8)], feel=[joy(18, 21)]), who("sam", 1.52, .12, ("point", 12), ("jump", JUMP, dict(blend=.6)), look=[dict(start=15, end=18, at="kai", weight=.6), cam(18.2, 21, .8)], feel=[joy(17, 21)], facing=-10)]))
    L.append(dict(id="050", start=20, end=END, set="street", set_opts=dict(wet=True, cars=False, rainbow=True, season="spring"), light="golden", lyric="Look up high, a rainbow sky!", notes="The rain stops, the light turns warm, a rainbow stands over the roofs. Final pose with the last chord on beat 24.", camera=dict(size="full", yaw=0, move="pull", amount=.7, height="low", offset=[0, .06]),
        cast=[who("poppy", -.62, -.55, ("point", 16), ("arms_up", 22.2, dict(blend=.8)), look=[dict(start=19, end=21.6, at=[2.5, 20, 11.]), cam(22, 28)], feel=[joy(20, 28)]), who("kai", .62, -.55, ("point", 16, dict(mirror=True)), ("arms_up", 22.2, dict(blend=.8, mirror=True)), look=[dict(start=19, end=21.6, at=[2.5, 20, 11.]), cam(22, 28)], feel=[joy(20, 28)]), who("ravi", -1.66, -.2, ("groove", 16), ("arms_up", 22.6, dict(blend=.8)), look=[dict(start=19, end=21.4, at=[2.5, 20, 11.]), cam(22, 28)], feel=[joy(20, 28)], facing=8), who("sam", 1.74, .1, ("wave", 16), ("arms_up", 22.6, dict(blend=.8)), look=[cam(19, 28, .9)], feel=[joy(20, 28)], facing=-8), who("duck", -2.42, -.35, ("flap", 16), ("jump", 24, dict(blend=.3)), sing=True, facing=14)], fx=[wet(20.0, (-.62, -.55), 120, 1.15), wet(20.0, (.62, -.55), 120, 1.15), dict(kind="stars", beat=24, at=[0, .6, 1.9], n=60)]))
    return L


def show(info, audio="audio/mix.wav"):
    from studio.planning.treatment import treat
    d = treat(song.LYRICS + " daddy", TITLE, song.BPM, cast=["poppy", "ravi", "kai", "sam"], place="street", recent=[]); why = [w for w in d["why"] if not w.startswith("Clothes")] + ["Clothes: raincoats in yellow, green and red; dad stays in his blue hoodie."]
    return dict(version=1, title=TITLE, slug="puddle-parade", fps=30, size=[1920, 1080], clock=dict(bpm=song.BPM), audio=dict(mix=audio, voice="audio/voice.wav", sounds={"poppy": info["spoken"] + info["sung"], "*": info["sung"]}), post=dict(glow=.18, fade_out=.35, titles=[dict(text=TITLE, start=24.1, end=END, at=[.5, .16], size=.105)]), direction=dict(theme=d["theme"], mood=d["mood"], cast=d["cast"], home="street", why=why), wardrobe=WARDROBE, shots=shots())


def main(log=print):
    mix, stems, info = song.build(); a = HERE / "audio"; a.mkdir(exist_ok=True); io.save(a / "mix.wav", mix); io.save(a / "voice.wav", stems["voice"]); (a / "song.json").write_text(json.dumps(info, indent=1, default=float)); d = show(info); (HERE / "show.json").write_text(json.dumps(d, indent=1, default=float)); log(f"{TITLE}: {info['seconds']:.1f} s of music, {len(d['shots'])} shots -> {HERE / 'show.json'}"); return HERE / "show.json"
