"""Every person and animal is built and examined: complete, dressed, the face really does what the dials say, same identity every time."""
import numpy as np
import pytest
from studio.characters.library import CAST, get, kind, make, variant
from studio.render.scene import clear

HUMANS = sorted(k for k in CAST if kind(k) != "animal"); ANIMALS = sorted(k for k in CAST if kind(k) == "animal")


def points(o, posed=False):
    import bpy
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh() if posed else o.data; v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float)


@pytest.fixture(scope="module", params=HUMANS)
def person(request): clear(); return request.param, make(request.param, strands=False)


def test_complete(person):
    name, ch = person; have = set(ch.objects); assert {"skin", "eyeL", "eyeR", "browL", "browR", "lashL", "lashR"} <= have and {"Teeth", "Tongue"} <= have, have; assert len(ch.sheet["hair"]) and len(ch.sheet["outfit"]) and len(ch.rig.obj.data.bones) >= 50
    for k, o in ch.objects.items():
        if o.type == "MESH":
            v = points(o); assert len(v) and np.isfinite(v).all(), k; assert len(o.data.materials) and all(o.data.materials), f"{k} has no material"


def test_never_undressed(person):
    _, ch = person; H = ch.H; torso = (ch.W[:, :3].sum(1) > .6) & (H.rest[:, 2] < ch.J["neck"][0][2] - .05); skin = points(ch.objects["skin"]); from scipy.spatial import cKDTree
    d, _ = cKDTree(H.rest[torso & (np.arange(len(H.rest)) < 13380)]).query(skin); assert (d < 1e-6).sum() == 0, "skin of the torso is still there"; hips = ch.J["hips"][0][2]; assert any(points(o)[:, 2].min() < hips < points(o)[:, 2].max() for k, o in ch.objects.items() if o.type == "MESH" and k not in ("skin",) and "hair" not in k.lower() and o.vertex_groups), "nothing covers the hips"


def lids(H, s, **c): P = H.shape(**c); m = H.eye[s]["margin"]; q = P[[H._inv[int(t)] for t in H.eye[s]["rings"][m]]]; return np.ptp(q[:, 2])


def test_eyes_close(person):
    H = person[1].H
    for s in "LR":
        a, h, b = (lids(H, s, **{"blink" + s: k}) for k in (0., .5, 1.)); assert b < .45 * a and b < h < a


def lips(H, **c): P = H.shape(**c); i = H._inv; return P[i[H.lip_up]], P[i[H.lip_dn]], P[i[H.corner["L"]]], P[i[H.corner["R"]]]


def grin(H, k=1.):
    """How far a full smile pulls the corners up and apart, as shares of the mouth's width."""
    _, _, l, r = lips(H); _, _, l2, r2 = lips(H, smile=k); w = abs(l[0] - r[0]); return (l2[2] - l[2]) / w, abs(l2[0] - r2[0]) / w - 1


def test_a_full_smile_is_sweet(person):
    """Corners once went up high and wide: a grin. The second line proves that the check would see it."""
    up, wide = grin(person[1].H); assert .02 < up < .20 and 0 < wide < .30, (up, wide); up, wide = grin(person[1].H, 2.); assert up > .20 or wide > .30


def test_an_open_mouth_has_no_horns():
    from studio.animation.bake import face_controls
    from studio.animation.pose import IX as I
    v = np.zeros(len(I)); v[I["smile"]] = 1.; a = face_controls(v)["smile"]; v[I["open"]] = .7; assert a == 1. and face_controls(v)["smile"] < .6


def test_mouth_shapes(person):
    H = person[1].H; u, d, l, r = lips(H); gap = lambda **c: np.linalg.norm(lips(H, **c)[0] - lips(H, **c)[1]); assert gap(open=1.) > gap() + .025; s = lips(H, smile=1.); f = lips(H, frown=1.); assert s[2][2] > l[2] + .004 and s[3][2] > r[2] + .004 and f[2][2] < l[2] - .004; w = lambda **c: abs(lips(H, **c)[2][0] - lips(H, **c)[3][0]); assert w(pucker=1.) < .8 * w() < w(wide=1.)


def test_every_face_dial_moves_the_real_mesh(person):
    from studio.characters import face as F
    _, ch = person; o = ch.objects["skin"]; ch.face(); a = points(o, True)
    for k in ("open", "smile", "frown", "pucker", "funnel", "upper", "lower", "press", "tuck", "cheek", "puff", "blinkL", "blinkR"):
        ch.face(**{k: 1.}); assert np.abs(points(o, True) - a).max() > .002, f"{k} does nothing"
    ch.face(); assert set(F.SHAPES) <= {k.name for k in o.data.shape_keys.key_blocks}


def test_left_and_right_match(person):
    H = person[1].H; v = H.rest[H.head_idx[H.head_idx < 13380]]; from scipy.spatial import cKDTree
    d, _ = cKDTree(v).query(v * [-1, 1, 1]); assert np.percentile(d, 95) < .008


def test_hands_have_five_working_fingers(person):
    ch = person[1]
    for s in "LR":
        for f in ("thumb", "index", "middle", "ring", "pinky"):
            for j in (1, 2, 3):
                g = f"{f}{j}.{s}"; assert g in ch.rig.obj.data.bones and g in ch.objects["skin"].vertex_groups, g


def test_identity_is_stable_and_variants_differ():
    clear(); a = points(make("mimi", strands=False, head_only=True).objects["skin"]); clear(); b = points(make("mimi", strands=False, head_only=True).objects["skin"]); assert np.array_equal(a, b); assert get("zuri")["skin"] != get("mimi")["skin"] and get("mimi")["name"] == "Mimi"


def test_mimi_and_leo_keep_the_approved_skin_and_large_eyes():
    """Compared with the values of the approved models in legacy/."""
    import re
    from pathlib import Path
    from studio.characters.toon import FACE_DEFAULTS as F
    text = (Path(__file__).parents[1] / "legacy/beep-beep-farm-dance/scripts/bb/chars.py").read_text(); rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)])
    for who in ("mimi", "leo"):
        old = re.search(rf"^{who.upper()}=dict\(skin='(#\w+)'", text, re.M).group(1); new = get(who)["skin"]; assert np.abs(rgb(old) - rgb(new)).max() <= 10, f"{who}: approved {old}, now {new}"
        f = {**F, **get(who)["face"]}; assert f["eye_w"] * f["eye_h"] >= .195 * .29, f"{who}: eyes smaller than agreed"        # area of the opening


def test_new_child_from_a_template():
    """The way to add a character: change a few entries of an existing sheet."""
    from studio.characters.human import Human
    s = variant("leo", "Ravi", skin="#a5673f", eye=dict(iris="#3b2414", iris2="#7a4a22"), body=dict(height=1.30), recolour={"#2f7bf0": "#1fae8a"}); assert get("leo")["name"] == "Leo" and get("leo")["skin"] != s["skin"]; clear(); ch = Human(s, strands=False); z = max(points(o)[:, 2].max() for k, o in ch.objects.items() if k == "skin"); clear(); q = make("leo", strands=False); assert ch.name == "Ravi" and z < points(q.objects["skin"])[:, 2].max() - .05


@pytest.mark.parametrize("name", ANIMALS)
def test_animal(name):
    import bpy
    from studio.characters import animals as A
    clear(); ch = make(name); assert len(ch.arm.data.bones) >= 15
    for k, o in ch.objects.items():
        if o.type == "MESH":
            v = points(o); assert np.isfinite(v).all() and len(v) and o.data.materials, k
    bpy.context.view_layer.update(); lo = min((np.array(o.matrix_world) @ np.c_[points(o), np.ones(len(points(o)))].T)[2].min() for o in ch.objects.values() if o.type == "MESH"); assert abs(lo) < .05, f"stands {lo:.2f} m from the floor"
    for c in A.CLIPS:
        V = A.timeline([dict(clip=c, start=0)], np.linspace(0, 4, 40)); assert np.isfinite(V).all() and np.ptp(V, 0).max() > .01, c
    ch.perform(A.timeline([dict(clip="walk", start=0)], np.linspace(0, 4, 20))); P = []
    for f in (1, 6, 11):
        bpy.context.scene.frame_set(f); P.append(np.array(ch.arm.pose.bones["legFL"].matrix))
    assert np.abs(P[0] - P[1]).max() > .05, "legs do not move"
