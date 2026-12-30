"""Hairstyles, accessories, outfits, hems and film-specific clothes. Every one is built on a child and on a grown-up and measured."""
import numpy as np
import pytest
from studio.characters import outfits, styles
from studio.characters.library import get, make, sheet, variant
from studio.characters.human import Human
from studio.render.scene import clear


def points(o):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float)


def build(base, **changes):
    clear(); s = variant(base, "Test", **changes); return Human(outfits.resolve(styles.resolve(s)), strands=False)


@pytest.mark.parametrize("base", ["leo", "joe"])
@pytest.mark.parametrize("name", sorted(outfits.OUTFITS))
def test_outfit(name, base):
    """Complete, finite, with materials; the torso stays covered from neck to hip."""
    ch = build(base, hair="fringe", outfit=dict(style=name)); own = {k: o for k, o in ch.objects.items() if o.type == "MESH" and k not in ("skin", "eyeL", "eyeR")}; assert all(np.isfinite(points(o)).all() and len(o.data.materials) for o in own.values())
    neck, hips = ch.J["neck"][0][2], ch.J["hips"][0][2]; cloth = np.concatenate([points(o) for k, o in own.items() if not any(w in k.lower() for w in ("hair", "brow", "lash", "teeth", "tongue", "shoe", "boot"))]); near = cloth[np.abs(cloth[:, 0]) < .12]
    for z in np.linspace(hips, neck - .06, 8):
        ring = near[np.abs(near[:, 2] - z) < .035]; assert len(ring) and ring[:, 1].min() < ch.J["hips"][0][1] and ring[:, 1].max() > ch.J["hips"][0][1], f"{name}: nothing in front of or behind the body at {z:.2f} m"


def in_the_eyes(ch):
    """Share of hair points that hang in front of an eye."""
    v = np.concatenate([points(o) for k, o in ch.objects.items() if o.type == "MESH" and "hair" in k.lower()]); d = v - ch.J["head"][0] - ch.rig.head_centre; az, el = ch.rig.eye_at; f = np.arctan2(np.abs(d[:, 0]), -d[:, 1]); e = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))
    return float(((np.abs(f - az) < .10) & (np.abs(e - el) < .10)).mean())


@pytest.mark.parametrize("name", sorted(styles.STYLES))
def test_hairstyle(name):
    """Every style builds on a child, sits on the head and leaves both eyes free."""
    ch = build("leo", hair=dict(style=name)); v = np.concatenate([points(o) for k, o in ch.objects.items() if o.type == "MESH" and "hair" in k.lower()]); assert np.percentile(np.linalg.norm((v - ch.J["head"][0] - ch.rig.head_centre) / ch.rig.head_radii, axis=1), 50) < 1.6; assert in_the_eyes(ch) == 0, "hair hangs in the eyes"


def test_the_hair_check_sees_a_fringe_that_is_too_long(): assert in_the_eyes(build("leo", hair=dict(style="fringe", end=-.25))) > 0


@pytest.mark.parametrize("name", sorted(styles.WEAR))
def test_accessory(name):
    a = build("leo", hair="fringe"); n = len(a.objects); b = build("leo", hair="fringe", wear=[name]); assert len(b.objects) > n and all(np.isfinite(points(o)).all() for o in b.objects.values() if o.type == "MESH")


@pytest.mark.parametrize("key, value", [("hair", "mohawk"), ("outfit", "armour"), ("wear", ["jetpack"])])
def test_unknown_names_are_refused(key, value):
    with pytest.raises(KeyError, match=value if isinstance(value, str) else value[0]):
        outfits.resolve(styles.resolve(variant("leo", "X", **{key: value})))


def gap(ch, leg="trousers"):
    """Largest distance between the inside of the turned-up hem and the cloth of the leg, seen from above."""
    from studio.characters.wardrobe import smooth_shape
    out = 0.
    for s, sg in (("L", 1), ("R", -1)):
        c = points(ch.objects[f"{leg}_cuff{s}"]); v = smooth_shape(ch.objects[leg]); v = v[(v[:, 0] * sg > 0) & (v[:, 2] > c[:, 2].min()) & (v[:, 2] < c[:, 2].max() + .01)]; m = c[:, :2].mean(0); ang = lambda p: np.arctan2(p[:, 1] - m[1], p[:, 0] - m[0]); r = lambda p: np.linalg.norm(p[:, :2] - m, axis=1)
        for a in np.arange(12) * np.pi / 6:
            i, j = np.abs(np.angle(np.exp(1j * (ang(c) - a)))) < .28, np.abs(np.angle(np.exp(1j * (ang(v) - a)))) < .28
            if j.any():
                out = max(out, r(c[i]).min() - r(v[j]).max())
    return out


@pytest.mark.parametrize("who", ["kai", "sam", "rosa", "otto", "lila"])
def test_hems_sit_on_the_leg(who):
    clear(); ch = make(who, strands=False); assert gap(ch) < .012, f"the hem of {who} stands {gap(ch) * 1000:.0f} mm away from the leg"


def test_the_hem_check_sees_a_loose_ring():
    """Known-bad example: the same hem, shifted sideways as it was before the correction."""
    clear(); ch = make("kai", strands=False)
    for s, sg in (("L", 1), ("R", -1)):
        o = ch.objects[f"trousers_cuff{s}"]; v = points(o); v[:, 0] -= sg * .035; o.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    assert gap(ch) > .015


def test_clothes_for_one_film():
    """The wardrobe of a show changes the clothes, not the person, and only what is changed renders again."""
    from studio.planning.show import Show
    d = lambda **k: Show(dict(title="w", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", cast=[dict(name="kai", at=[0, 0], play=[])]), dict(id="2", start=4, end=8, set="stage", cast=[dict(name="ravi", at=[0, 0], play=[])])], **k))
    a, b = d(), d(wardrobe=dict(kai=dict(outfit=dict(style="raincoat")))); assert a.problems() == [] == b.problems(); assert a.key(a.shot("1")) != b.key(b.shot("1")) and a.key(a.shot("2")) == b.key(b.shot("2"))
    P = " ".join(d(wardrobe=dict(kai=dict(outfit="armour", wear=["jetpack"], shoes="red"), bob={})).problems()); assert all(w in P for w in ("armour", "jetpack", "shoes", "bob"))
    clear(); x = make("kai", strands=False); face = points(x.objects["skin"]).max(0)[2]; clear(); y = make("kai", strands=False, outfit=dict(style="raincoat")); assert "pouch" in x.objects and "pouch" not in y.objects, (sorted(x.objects), sorted(y.objects)); assert abs(points(y.objects["skin"]).max(0)[2] - face) < 1e-4 and set(x.objects) != set(y.objects)
    assert get("kai", outfit="tee")["skin"] == sheet("kai")["skin"]


@pytest.mark.parametrize("clip", ["wave", "arms_up"])
def test_raised_hands_go_round_a_hood(clip):
    """The fingers of a child with a thick hood stay outside it."""
    from studio.animation.performance import Clock, Performance
    from studio.render.scene import Scene
    s = Scene("stage", "studio", 2., clock=Clock(bpm=120)); s.cast("bo", Performance("bo", Clock(bpm=120), 30, 3).play(clip, 0), strands=False); ch = s.chars["bo"]; arm = ch.rig.obj; import bpy

    def deep(pad):                                                          # deepest fingertip inside the hood, as a share of its radius
        worst = 9.
        for i in range(8, 60, 6):
            s.frame(i); bpy.context.view_layer.update(); P = arm.pose.bones; M = np.array(P["head"].matrix) @ np.linalg.inv(ch.rig.rest["head"]); tips = np.array([P[b].tail[:] for b in P.keys() if b.split(".")[0] in ("thumb3", "index3", "middle3", "ring3", "pinky3")]); q = (np.c_[tips, np.ones(len(tips))] @ np.linalg.inv(M).T)[:, :3] - ch.J["head"][0] - ch.rig.head_centre; worst = min(worst, np.linalg.norm(q / (ch.rig.head_radii + pad), axis=1).min())
        return worst
    assert deep(.03) > 1., deep(.03); assert deep(.60) < 1., "the measurement must notice a hand that is inside"


def test_clothes_have_folds_where_limbs_bend():
    """Deep at elbow and knee, shallow between them; switched off by the sheet; the picture of a sleeve really changes."""
    from studio.characters import folds
    ch = make("kai"); J = ch.J

    def depth(key, at, r=.035):
        o = ch.objects[key]; P = np.array([v.co[:] for v in o.data.vertices]); d = np.array([a.vector[2] for a in o.data.attributes["fold"].data]); near = np.linalg.norm(P - at, axis=1); return d[near < np.sort(near)[12]].mean()
    mid = lambda a, b: (J[a][0] + J[b][0]) / 2
    assert depth("armL", J["forearm.L"][0]) > 1.5 * depth("armL", mid("upperarm.L", "forearm.L")); assert depth("trousers", J["shin.R"][0]) > 1.5 * depth("trousers", mid("thigh.R", "shin.R"))
    assert "fold" not in ch.objects["skin"].data.attributes; ch.sheet["folds"] = 0; assert folds.add(ch) == 0


@pytest.mark.parametrize("who", ["poppy", "ravi", "nana"])
def test_boot_rims_go_all_round_the_leg(who):
    """The rim of a rubber boot stays outside the leggings on every side. Known-bad: leggings two centimetres thicker."""
    ch = make(who, outfit=dict(style="raincoat")); b = np.array([v.co[:] for v in ch.objects["bootL"].data.vertices]); t = np.array([v.co[:] for v in ch.objects["tightsL"].data.vertices]); z = b[:, 2].max(); rim = b[b[:, 2] > z - .010]; c = rim[:, :2].mean(0); leg = t[(t[:, 2] < z + .004) & (t[:, 2] > z - .035)]; ang = lambda P: np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]); out = lambda P: np.linalg.norm(P[:, :2] - c, axis=1)

    def gap(extra):
        return min(out(rim[np.abs(np.angle(np.exp(1j * (ang(rim) - a)))) < .30]).max() - q - extra for a, q in zip(ang(leg), out(leg)))
    assert len(leg) > 10 and gap(0.) > 0, gap(0.); assert gap(.02) < 0
