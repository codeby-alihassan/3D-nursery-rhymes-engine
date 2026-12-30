"""Movement library, blending, travel without sliding, gaze, reaching, groups and reusable clips."""
import numpy as np
import pytest
from studio.animation import clips as C
from studio.animation.ease import CURVES, Track, window
from studio.animation.group import choreograph, formation
from studio.animation.performance import Clock, Performance, load_clip, record
from studio.animation.pose import DIALS, IX

FPS = 30; CLOCK = Clock(bpm=120)
MOTION = [IX[k] for k in ("hx", "hy", "hz", "cx", "cy", "cz", "nx", "ny", "nz", "lx", "ly", "lz", "rx", "ry", "rz", "flx", "fly", "flz", "frx", "fry", "frz")]


@pytest.mark.parametrize("name", sorted(C.CLIPS))
def test_clip(name):
    """Every clip: right size, finite, sensible range, no jumps, really moves, and a loop closes on itself."""
    c = C.CLIPS[name]; b = np.arange(-1, max(c.beats, 4) + 2, CLOCK.bpm / 60 / FPS); V = np.stack([c(x) for x in b]); assert V.shape[1] == len(DIALS) and np.isfinite(V).all() and np.abs(V[:, MOTION]).max() < 3.2
    a = np.abs(np.diff(V[:, MOTION], 2, axis=0)); assert a.max() < .75, f"{DIALS[MOTION[a.max(0).argmax()]]} jumps by {a.max():.2f} at beat {b[a.max(1).argmax()]:.2f}"; assert np.ptp(V, axis=0).max() > (.005 if name == "freeze" else .02)
    e = 1e-3; q = np.arange(0, 2 * c.beats + 1e-6, 1 / 48); s = np.abs(np.array([c(x + 1e-6) - c(x - e) for x in q[1:-1]])); assert s.max() < .05, f"{DIALS[s.max(0).argmax()]} snaps by {s.max():.2f} at beat {q[1:-1][s.max(1).argmax()]:.2f}"      # nothing may move in no time, not even fingers
    if c.loop:
        assert np.abs(c(.3)[MOTION] - c(.3 + 8 * c.beats)[MOTION]).max() < .35, "loop does not close"


def test_library_covers_the_basics():
    need = "walk run jump sit stand clap wave point sing laugh cry groove".split(); have = " ".join(C.CLIPS) + " " + " ".join(t for c in C.CLIPS.values() for t in c.tags); missing = [n for n in need if n not in have]; assert not missing, missing; assert len(C.CLIPS) >= 50


def test_emotions_change_the_face():
    n = C.idle(0.); F = {e: C.emote(n, e, 1.) for e in C.EMOTIONS}; L = list(F.values()); assert len(F) >= 6; assert all(np.abs(a - n).max() > .2 for k, a in F.items() if k not in ("neutral", "calm")), "an emotion does nothing"; assert all(np.abs(a - b).max() > .1 for i, a in enumerate(L) for b in L[:i]), "two emotions look alike"


def test_blend_is_smooth_and_complete():
    p = Performance("a", CLOCK).play("idle", -9).play("disco", 4, blend=1.); p._blink = lambda t: 0.; V = p.sample(0, 120)["V"]; w = np.array([C.CLIPS["disco"](b - 4) for b in p.sample(0, 120)["beats"]]); assert np.abs(V[90:] - w[90:]).max() < 1e-6 and np.abs(np.diff(V[:, MOTION], 2, axis=0)).max() < .3


def test_speed_offset_mirror_overlay():
    p = Performance("a", CLOCK).play("wave", 0, mirror=True); q = Performance("a", CLOCK).play("wave", 0); a, b = p.pose(1.), q.pose(1.); assert abs(a[IX["lz"]] - b[IX["rz"]]) < 1e-9 and abs(a[IX["lz"]] - b[IX["lz"]]) > .3; r = Performance("a", CLOCK).play("groove", 0, speed=.5); assert np.allclose(r.pose(4.), C.CLIPS["groove"](2.)); o = Performance("a", CLOCK).play("walk", 0).overlay("wave", 0, 8, "left_arm" if False else "arms"); v, w = o.pose(4.), C.CLIPS["walk"](4.); assert abs(v[IX["flz"]] - w[IX["flz"]]) < 1e-9 and np.abs(v - w).max() > .2


def test_path_gaze_and_reach():
    p = Performance("a", CLOCK).play("idle", 0).at(0, 0, 0).at(4, 2, -1).look(0, 9, (0, -5, 1)).reach("L", 0, 9, (.5, -.3, 1.)); s = p.sample(0, 90); assert np.allclose(s["world"][-1, :2], [2, -1]) and s["look"][1].max() == 1 and np.allclose(s["reach"]["L"][0][40], [.5, -.3, 1.])


def test_save_and_reload(tmp_path):
    p = Performance("a", CLOCK, seed=4).play("groove", 0).play("jump", 4, blend=.2).feel("joy", 1, 3).at(0, 0, 0).at(4, 1, 0); p.save(tmp_path / "p.json"); import json; q = Performance.from_dict(json.load(open(tmp_path / "p.json")), CLOCK); a, b = p.sample(0, 90), q.sample(0, 90); assert np.allclose(a["V"], b["V"]) and np.allclose(a["world"], b["world"])


def test_recorded_clip_plays_back(tmp_path):
    V = np.stack([C.CLIPS["twist"](b) for b in np.linspace(0, 4, 61)]); record(tmp_path / "mine.npz", V, FPS, 4., name="my_twist", tags="mine"); n = load_clip(tmp_path / "mine.npz")
    try:
        assert n == "my_twist" and np.abs(C.CLIPS[n](1.37) - C.CLIPS["twist"](1.37)).max() < .08
    finally:
        C.CLIPS.pop(n)


@pytest.mark.parametrize("kind", ["line", "vee", "arc", "circle", "stagger", "pairs"])
def test_formations_keep_distance(kind):
    P = np.array(formation(kind, 4, 1.05)); d = np.linalg.norm(P[:, None] - P[None], axis=2) + 9 * np.eye(4); assert d.min() > .6 and abs(P[:, 0].mean()) < .01


def test_group_styles():
    R = [("clap", 0, 4, {}), ("wave", 4, 8, {})]; G = lambda s: choreograph(["a", "b"], R, CLOCK, "line", s); u, m, c, k = (G(s) for s in ("unison", "mirror", "canon", "call")); assert np.allclose(u["a"].pose(2.), u["b"].pose(2.)); assert abs(m["a"].pose(5.)[IX["lz"]] - m["b"].pose(5.)[IX["rz"]]) < 1e-9; assert np.allclose(c["a"].pose(2.), c["b"].pose(3.)); assert not np.allclose(k["a"].pose(2.), k["b"].pose(2.))


def test_clock_and_curves():
    c = Clock(bpm=90, first=.4); assert abs(float(c.beat(c.time(17.5))) - 17.5) < 1e-6; d = Clock(beats=[.1, .62, 1.1, 1.66, 2.2]); assert abs(float(d.beat(d.time(2.5))) - 2.5) < 1e-6 and abs(float(d.time(3)) - 1.66) < 1e-6
    for n, f in CURVES.items():
        assert abs(f(1.) - 1) < 1e-6 and (n == "hold" or abs(f(0.)) < 1e-6), n
    t = Track([(0, 1.), (2, 3.)]); assert t(-1) == 1 and t(9) == 3 and t(1) == 2 and window(5, 0, 1) == 0 and window(.5, 0, 1) == 1


# ---- with a real body in Blender
def body(perf, who="mimi", n=60):
    from studio.qc import stage
    from studio.render.scene import Scene
    s = Scene("stage", seconds=n / FPS, clock=CLOCK, detail=.3); s.cast(who, perf); s.shoot(size="full"); s.lit(); return stage.track(s), s


@pytest.mark.parametrize("clip,beats", [("walk", 4.), ("run", 2.)])
def test_travel_does_not_slide(clip, beats):
    from studio.qc import stage
    p = Performance("mimi", CLOCK).play("idle", -9).travel(1.5, 1.5 + beats, (-1., 0), (1., 0), clip); D, _ = body(p, n=105); w = D["people"]["mimi"]["pos"][:, 0]; assert w[-1, 0] - w[0, 0] > 1.8; f = stage.sliding(D, speed=.45); assert all(q.ok for q in f), [q.detail for q in f]


def test_hand_reaches_its_target():
    from mathutils import Vector
    goal = (.33, -.20, .78); p = Performance("mimi", CLOCK).play("idle", -9).reach("L", 0, 9, goal, fade=.3); D, _ = body(p, n=40); h = D["people"]["mimi"]["pos"][30, D["people"]["mimi"]["keep"].index("hand.L")]; assert np.linalg.norm(h - goal) < .06, h


def test_head_follows_gaze():
    yaw = {}
    for k, x in (("left", 4.), ("right", -4.)):
        D, _ = body(Performance("mimi", CLOCK).play("idle", -9).look(-4, 9, (x, -3, 1.)), n=20); f = D["people"]["mimi"]["face"][15]; d = f[1] - f[0]; yaw[k] = np.degrees(np.arctan2(d[0], -d[1]))
    assert yaw["left"] > 12 and yaw["right"] < -12, yaw


def test_clap_brings_hands_together():
    D, _ = body(Performance("mimi", CLOCK).play("clap", -8), n=45); P = D["people"]["mimi"]; k = P["keep"]; d = np.linalg.norm(P["pos"][:, k.index("hand.L")] - P["pos"][:, k.index("hand.R")], axis=1); assert d.min() < .13 and d.max() > .20, (d.min(), d.max())



def arms(who, clip=None, **dials):
    """Largest distance of a palm from its eye, and how much longer the forearms are than at rest, half a second into a pose."""
    import bpy
    from studio.render.scene import Scene
    s = Scene("stage", seconds=.2, clock=CLOCK, detail=.25); s.cast(who, Performance(who, CLOCK).play(clip or "idle", -4).dials(-9, 9, **dials), strands=False); s.shoot(); far, longer = [], []
    for i in (0, 3, 5):
        s.frame(i); bpy.context.view_layer.update(); ch = s.chars[who]; A = ch.rig.obj; B = A.pose.bones; M = np.array(B["head"].matrix) @ np.linalg.inv(ch.rig.rest["head"]); az, el = ch.rig.eye_at
        for q, sg in (("L", 1), ("R", -1)):
            n = np.array([np.sin(sg * az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]); e = (M @ np.r_[ch.J["head"][0] + ch.rig.head_centre + n * ch.rig.head_radii, 1.])[:3]; far.append(np.linalg.norm((np.array(B[f"hand.{q}"].head) + np.array(B[f"middle1.{q}"].head)) / 2 - e)); L = lambda a, b: np.linalg.norm(np.array(a) - np.array(b)); longer.append(L(B[f"hand.{q}"].head, B[f"forearm.{q}"].head) / L(A.data.bones[f"hand.{q}"].head_local, A.data.bones[f"forearm.{q}"].head_local))
    return max(far), max(longer), min(longer)


@pytest.mark.parametrize("who", ["mimi", "ravi", "joe"])
def test_peekaboo_covers_the_eyes(who):
    """Short arms stretch until both palms lie on the eyes; without the dial they stay away from them (known-bad)."""
    assert arms(who, cover=1.)[0] < .13 and arms(who)[0] > .25


@pytest.mark.parametrize("clip", ["arms_up", "disco", "wave", "clap", "groove"])
def test_arms_do_not_stretch_by_themselves(clip): _, hi, lo = arms("leo", clip); assert abs(hi - 1) < .01 and abs(lo - 1) < .01, (hi, lo)


def test_a_snap_would_be_found():
    """Known-bad example: the horn movement as it was, thrown forward from one instant to the next."""
    bad = lambda b: C.CLIPS["drive"](b)[MOTION] + .24 * (b % 1 < .5); s = [np.abs(bad(x + 1e-6) - bad(x - 1e-3)).max() for x in np.arange(1 / 48, 4, 1 / 48)]; good = [np.abs(C.CLIPS["honk"](x + 1e-6) - C.CLIPS["honk"](x - 1e-3)).max() for x in np.arange(1 / 48, 4, 1 / 48)]; assert max(s) > .05 > max(good)


def lingering(lid, fps=30):
    """The most frames one blink spends half closed (a quarter to three quarters), for any moment the frames may fall on."""
    x = np.arange(-.3, .3, 1 / fps); return max(int(((k > .25) & (k < .75)).sum()) for k in (np.array([float(lid(q + o)) for q in x]) for o in np.linspace(0, 1 / fps, 9)))


def test_a_blink_does_not_linger():
    """Lids that stopped halfway for four frames made happy children look bored. The second line is the old blink."""
    from studio.core.mathx import eyelid
    assert float(eyelid(0)) == 1 and float(eyelid(-.1)) == float(eyelid(.16)) == 0 and lingering(eyelid) <= 2; assert lingering(lambda y: np.clip(1.25 - abs(y) / .085, 0, 1)) > 2


@pytest.mark.parametrize("bpm", [90, 138])
def test_arrival_after_running_has_no_jolt(bpm):
    """The swinging foot runs out after the last step instead of stopping dead, in slow and in quick songs."""
    c = Clock(bpm); p = Performance("t", c, 30, 0).play("groove", -4).travel(0, 4, (-2.5, .1), (0, 0), "run"); q = p.sample(0., int(7 * 60 / bpm * 30)); V, W, F = q["V"], q["world"], q["facing"] + q["V"][:, IX["spin"]]; k = int(4 * 60 / bpm * 30)
    for s, sg in (("fl", 1), ("fr", -1)):
        x, y = sg * (.088 + V[:, IX[s + "x"]]), -V[:, IX[s + "y"]]; P = np.stack([W[:, 0] + np.cos(F) * x - np.sin(F) * y, W[:, 1] + np.sin(F) * x + np.cos(F) * y, V[:, IX[s + "z"]]], 1); a = np.linalg.norm(P[2:] - 2 * P[1:-1] + P[:-2], axis=1); assert a[k - 4:k + 8].max() < .11, (s, a[k - 4:k + 8].max())


def test_a_turn_keeps_an_even_speed():
    from studio.animation.clips import even
    x = np.linspace(0, 1, 601); y = np.array([even(0, 1, u) for u in x]); v = np.diff(y) * 600; assert y[0] == 0 and abs(y[-1] - 1) < 1e-9 and v.max() < 1.21 and v.min() >= 0 and np.abs(np.diff(v)).max() < .02
