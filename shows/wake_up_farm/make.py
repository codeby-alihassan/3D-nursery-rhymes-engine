"""Builds the example production from nothing: python -m studio make shows/wake_up_farm
Song (words, tune, band, singing voices) -> show.json (the editable shot list) -> ready to render."""
import json
from pathlib import Path
from studio.audio import io
from . import song

HERE = Path(__file__).parent
TITLE = "Good Morning, Farm!"


def who(name, x=0., y=0., *clips, **k):
    """Cast entry. clips: (clip, start beat, options)."""
    return dict(name=name, at=[x, y], play=[dict(clip=c, start=b, **(o[0] if o else {})) for c, b, *o in clips], **k)


def shots():
    cam = lambda a, b, w=1.: dict(start=a, end=b, at="camera", weight=w); L = []; joy = [dict(emotion="joy", start=42.4, end=60, amount=.7)]
    L.append(dict(id="010", start=0, end=4, set="farm", light="morning", hook="pop_up", lyric="Good morning!", notes="Hook: Mimi peeks in from the first frame, ducks, then springs up straight at the viewer.", camera=dict(size="medium_close", move="reveal", amount=.45, on=["mimi"], height="low", offset=[0, -.035]),
        cast=[who("mimi", 0, 0, ("wave", -8), path=[[-9, 0, 0, 0, -.41, "hold"], [0, 0, 0, 0, -.41, "hold"], [.42, 0, 0, 0, -.52, "smooth"], [1.25, 0, 0, 0, 0., "pop"], [9, 0, 0, 0, 0., "smooth"]], look=[cam(-4, 9)], feel=[dict(emotion="joy", start=1.6, end=6, amount=.6)], seed=5), who("chick", .95, .55, ("idle", -8), ("jump", 2, dict(blend=.2)), facing=-18)], fx=[dict(kind="stars", beat=.6, at=[0, .9, .9], n=36)]))
    L.append(dict(id="020", start=4, end=12, set="farm", set_opts=dict(sun=True, sunrise=[4.4, 7.2], sun_at=[-17.2, 31.8, 9.1]), light="morning", lyric="Wake up, wake up, sleepy sun!", notes="They call the sun; it climbs up smiling behind the hill.", camera=dict(size="full", yaw=16, height="low", move="push", amount=.5, offset=[.15, .05]),
        cast=[who("mimi", -.15, 0, ("beckon", -4), ("arms_up", 8, dict(blend=.7)), look=[dict(start=3, end=7.4, at=[-17.2, 31.8, 7.]), cam(8, 14)]), who("leo", 1.0, .1, ("beckon", -4, dict(mirror=True)), ("arms_up", 8, dict(blend=.7, mirror=True)), look=[dict(start=3, end=7.4, at=[-17.2, 31.8, 7.]), cam(8, 14)])]))
    L.append(dict(id="030", start=12, end=20, set="farm", light="noon", lyric="Clap your hands with everyone!", notes="Clapping on the claps in the song; the cow keeps time.", camera=dict(size="full", yaw=-10, move="truck_right", amount=.9),
        cast=[who("mimi", -1.0, 0, ("clap", 8), look=[cam(11, 21, .8)]), who("leo", 1.0, 0, ("clap", 8), look=[cam(11, 21, .8)]), who("cow", 0, 1.15, ("bounce", 0), sing=True)]))
    L.append(dict(id="040", start=20, end=28, set="farm", set_opts=dict(season="spring"), light="morning", lyric="Flap your wings and start to fly!", notes="Leo leads the birds; petals drift through.", camera=dict(size="full", yaw=15, height="low", move="orbit_left", amount=.8),
        cast=[who("leo", 0, .25, ("bird", 12), ("arms_up", 26, dict(blend=1.)), look=[cam(19, 29, .8)]), who("duck", -1.05, -.1, ("flap", 0), ("jump", 24.5, dict(blend=.3)), sing=True, facing=8), who("chick", .95, -.25, ("flap", 1), ("jump", 24, dict(blend=.3)), facing=-10)], weather=dict(kind="petals")))
    L.append(dict(id="050", start=28, end=36, set="farm", light="noon", lyric="Jump so high, reach the sky!", notes="Four friends and two animals leave the ground in turn; confetti on the high note.", camera=dict(size="full", yaw=-7, height="low", move="bounce", amount=1.2),
        cast=[who("mimi", -.62, -.15, ("jump", 28, dict(blend=.2)), ("arms_up", 32, dict(blend=.6)), look=[cam(27, 37, .8)]), who("leo", .62, -.15, ("jump", 28, dict(blend=.2)), ("arms_up", 32, dict(blend=.6, mirror=True)), look=[cam(27, 37, .8)]), who("zuri", -1.72, .12, ("hop", 28, dict(blend=.2)), ("arms_up", 32, dict(blend=.6)), look=[cam(27, 37, .8)], facing=8), who("kai", 1.66, .12, ("jump", 28, dict(blend=.2)), ("arms_up", 32, dict(blend=.6)), look=[cam(27, 37, .8)], facing=-8), who("sheep", -2.62, .8, ("jump", 28), facing=16, sing=True), who("pig", 2.72, .75, ("jump", 29), facing=-16)], fx=[dict(kind="confetti", beat=34, at=[0, .8, 1.5])]))
    L.append(dict(id="060", start=36, end=45, set="farm", set_opts=dict(sun=True, sun_at=[-9.6, 33.8, 5.8]), light="golden", lyric="Good morning, farm!", notes="The whole gang waves; final pose with the last chord at beat 40.", camera=dict(size="full", yaw=7, move="pull", amount=.55, height="eye"),
        cast=[who("mimi", -.74, -.35, ("wave", 32, dict(mirror=True)), ("arms_up", 40, dict(blend=.9)), look=[cam(35, 46)], feel=joy), who("leo", .74, -.35, ("wave", 32), ("arms_up", 40, dict(blend=.5, mirror=True)), look=[cam(35, 46)], feel=joy), who("zuri", -1.86, -.05, ("groove", 32), ("arms_up", 40.5, dict(blend=.8)), look=[cam(35, 46)], feel=joy, facing=8), who("kai", 1.86, -.05, ("wave", 33, dict(mirror=True)), ("arms_up", 40.5, dict(blend=.6, mirror=True)), look=[cam(35, 46)], feel=joy, facing=-8), who("cow", -2.85, 1.05, ("bounce", 0), sing=True, facing=14), who("pig", 2.85, 1.05, ("bounce", 1), sing=True, facing=-14), who("sheep", 0, .75, ("sway", 0), sing=True, scale=1.12), who("duck", -2.55, -.55, ("bounce", 0), facing=12), who("chick", 2.5, -.55, ("bounce", 1), facing=-12)], fx=[dict(kind="confetti", beat=40, at=[0, 1.1, 1.6], n=120)]))
    return L


def show(info, audio="audio/mix.wav"):
    return dict(version=1, title=TITLE, slug="good-morning-farm", fps=30, size=[1920, 1080], clock=dict(bpm=song.BPM), audio=dict(mix=audio, voice="audio/voice.wav", sounds={"mimi": info["spoken"] + info["sung"], "*": info["sung"]}), post=dict(glow=.22, fade_out=.35, titles=[dict(text=TITLE, start=40.2, end=45, at=[.5, .16], size=.105)]), shots=shots())


def main(log=print):
    mix, stems, info = song.build(); a = HERE / "audio"; a.mkdir(exist_ok=True); io.save(a / "mix.wav", mix); io.save(a / "voice.wav", stems["voice"]); (a / "song.json").write_text(json.dumps(info, indent=1, default=float)); d = show(info); (HERE / "show.json").write_text(json.dumps(d, indent=1, default=float)); log(f"{TITLE}: {info['seconds']:.1f} s of music, {len(d['shots'])} shots -> {HERE / 'show.json'}"); return HERE / "show.json"
