"""Animals as stars: they stand on two legs, dance like people, dress up, follow a path and can carry a film alone."""
import bpy
import numpy as np
import pytest
from studio.animation import clips as C
from studio.characters import animals as A
from studio.characters.library import make
from studio.render.scene import clear
from studio.planning import director
from studio.planning.show import Show

IX = A.IX; FPS = 30; UPRIGHT = [k for k in A.CLIPS if A.CLIPS[k](1.3)[IX["up"]] > .5]; FOUR = [k for k in ("cow", "sheep", "pig", "horse", "dog", "cat")]


def world(o):
    """Vertices of an object as rendered: skinning and bones included."""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); e.to_mesh_clear(); return (np.array(e.matrix_world) @ np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)].T).T[:, :3]


def posed(name, clip, beats, stand=True, **opts):
    clear(); ch = make(name, **opts); ch.perform(A.timeline([dict(clip=clip, start=-8)], beats, stand=stand)); return ch


def test_every_dance_of_people_has_an_animal_counterpart():
    """A cast can be swapped without touching the movements."""
    missing = [k for k in C.CLIPS if k not in A.CLIPS and k not in A.INSTEAD]; assert not missing, missing; assert set(A.INSTEAD.values()) <= set(A.CLIPS)
    with pytest.raises(KeyError):
        A.timeline([dict(clip="moonwalk", start=0)], [0.])


@pytest.mark.parametrize("clip", sorted(A.CLIPS))
def test_animal_clips_never_snap(clip):
    """Nothing moves in no time, on four legs or on two."""
    c = A.CLIPS[clip]; q = np.arange(0, 16, 1 / 48); s = np.abs(np.array([c(x + 1e-6) - c(x - 1e-3) for x in q[1:-1]])); assert s.max() < .05, f"dial {s.max(0).argmax()} snaps by {s.max():.2f} at beat {q[1:-1][s.max(1).argmax()]:.2f}"


def test_the_snap_check_sees_a_snap():
    s = lambda c: max(np.abs(c(x + 1e-6) - c(x - 1e-3)).max() for x in np.arange(1 / 48, 8, 1 / 48)); assert s(lambda b: A.CLIPS["groove"](b) + (b % 4 > 2) * .3) > .2


@pytest.mark.parametrize("name", FOUR)
def test_an_animal_stands_on_two_legs(name):
    """Feet on the ground, higher than on four legs, face to the front, arms up when the dance says so."""
    b = np.linspace(0, 4, 9); low = posed(name, "idle", b, False); bpy.context.scene.frame_set(4); four = world(low.objects["skin"])[:, 2].max()
    ch = posed(name, "stand", b); feet, top, turn = [], [], []
    for f in (1, 4, 7):
        bpy.context.scene.frame_set(f); feet.append(min(world(o)[:, 2].min() for o in ch.objects.values() if o.type == "MESH")); top.append(world(ch.objects["skin"])[:, 2].max()); m = np.array(ch.arm.pose.bones["head"].matrix) @ np.linalg.inv(np.array(ch.arm.pose.bones["head"].bone.matrix_local)); turn.append(np.degrees(np.arccos(np.clip(m[2, 2] / np.linalg.norm(m[:3, 2]), -1, 1))))
    assert max(np.abs(feet)) < .06, f"feet {feet}"; assert min(top) > 1.12 * four, (top, four); assert max(turn) < 25, f"head leans {turn}"
    hand = lambda clip: (posed(name, clip, b), bpy.context.scene.frame_set(4), np.array(bpy.data.objects[bpy.context.scene.objects[0].name].matrix_world))[0]
    tips = []
    for clip in ("stand", "arms_up"):
        ch = hand(clip); p = ch.arm.pose.bones["legFL"]; m = np.array(p.matrix) @ np.linalg.inv(np.array(p.bone.matrix_local)); rest = np.array(p.bone.head_local); tips.append((m @ [rest[0], rest[1], .04, 1])[2])
    assert tips[1] > tips[0] + .3, f"arms do not go up: {tips}"


def test_four_legs_stay_on_the_ground_without_stand():
    """The old way is unchanged: without "stand" nobody gets up."""
    V = A.timeline([dict(clip="bounce", start=0)], np.linspace(0, 4, 30)); assert np.abs(V[:, IX["up"]]).max() == 0; assert A.timeline([dict(clip="bounce", start=0)], np.linspace(0, 4, 30), stand=True)[:, IX["up"]].min() == 1


@pytest.mark.parametrize("item", sorted(A.WEAR))
@pytest.mark.parametrize("name", ["cow", "sheep", "chick"])
def test_accessories_can_be_seen(name, item):
    """Worn things sit on the outside: on the head or round the neck, not sunk into wool or coat."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    D = Vector((.31, -.52, .79)).normalized(); clear(); ch = make(name, wear=[item]); o = ch.objects[item]; me = o.data; v = np.array([p.co[:] for p in me.vertices]); assert np.isfinite(v).all(); T = [BVHTree.FromPolygons([p.co[:] for p in q.data.vertices], [tuple(f.vertices) for f in q.data.polygons]) for k, q in ch.objects.items() if k in ("skin", "wool", "curls")]
    def inside(q):                # a ray from inside a closed surface leaves it an odd number of times
        def odd(tree):
            n, x = 0, Vector(q)
            while (h := tree.ray_cast(x, D))[0] is not None:
                n += 1; x = h[0] + D * 1e-4
            return n % 2
        return any(odd(tree) for tree in T)
    out = 1 - np.mean([inside(p) for p in v[::7]]); assert out > .45, f"only {out:.0%} of the {item} shows on the {name}"


def film(who, **k):
    s = dict(id="010", start=0, end=4, set="farm", cast=[dict(name=who, stand=True, play=[dict(clip="groove", start=-4)], **k)]); return dict(title="t", fps=30, clock=dict(bpm=120), shots=[s])


def test_wardrobe_of_an_animal():
    ok = Show({**film("cow"), "wardrobe": dict(cow=dict(wear=["straw_hat"]))}); assert ok.problems() == []; bad = lambda w: " ".join(Show({**film("cow"), "wardrobe": dict(cow=w)}).problems()); assert "unknown accessory" in bad(dict(wear=["crown_of_ice"])) and "not outfits" in bad(dict(outfit="pyjamas"))


def test_a_path_means_the_same_for_people_and_animals():
    """[beat, x, y, facing, z, curve]. Animals once read height and facing the wrong way round: they stood where they should have jumped up."""
    from studio.planning.show import assemble
    P = [[-1, .5, .3, 30, -.8, "hold"], [2, .5, .3, 30, .4, "hold"]]; got = {}
    for who in ("cow", "mimi"):
        d = film(who, path=P); who == "mimi" and d["shots"][0]["cast"][0].pop("stand"); sc = assemble(Show(d), "010", "preview")[0]; got[who] = sc.people[who]["world"][[3, -1]], np.degrees(sc.people[who]["facing"][[3, -1]])
    for a, b in zip(got["cow"], got["mimi"]):
        assert np.abs(a - b).max() < .02, got
    assert abs(got["cow"][0][1, 2] - got["cow"][0][0, 2] - 1.2) < .02


SONG = dict(bpm=120, beats=[i * .5 for i in range(65)], duration=32., downbeat=0, steady=True, energy=[.4 + .5 * (i % 32 > 15) for i in range(65)], sections=[dict(start_beat=0, end_beat=16, label="A", energy=.4), dict(start_beat=16, end_beat=32, label="B", energy=.9), dict(start_beat=32, end_beat=48, label="A", energy=.4), dict(start_beat=48, end_beat=64, label="B", energy=.9)])
WORDS = [(w, i * .5, i * .5 + .4) for i, w in enumerate("the cow says moo the pig says oink the duck says quack they dance and jump and clap around the barn all day".split())]


def test_a_film_with_only_animals():
    """They sing and stand in every shot, wear something, and no human face or hand is asked for."""
    d = director.plan(SONG, WORDS, ("cow", "pig", "duck"), "Barn Dance"); s = Show(d); assert s.problems() == []; Q = [c for q in d["shots"] for c in q["cast"] if c["name"] in ("cow", "pig", "duck")]; assert len(Q) > 12 and all(c.get("stand") and c.get("sing") for c in Q) and not any(k in c for c in Q for k in ("feel", "dials", "look")); assert {c["name"] for c in Q} == {"cow", "pig", "duck"} and set(d["wardrobe"]) == {"cow", "pig", "duck"}; assert not any(c["name"] in ("mimi", "leo") for q in d["shots"] for c in q["cast"] if q["set"] != "bus")
    kids = director.plan(SONG, WORDS, ("mimi", "leo"), "Barn Dance"); assert not any(c.get("stand") for q in kids["shots"] for c in q["cast"]), "visiting animals stay animals"


def seen(name, blink):
    """Share of rays from the front that reach an eyeball or its highlight, aimed all over both eyes."""
    from mathutils import Vector
    clear(); ch = make(name); V = np.zeros((3, len(A.DIALS))); V[:, IX["blink"]] = blink; ch.perform(V); bpy.context.scene.frame_set(2); dep = bpy.context.evaluated_depsgraph_get(); eye = tot = 0
    for s in "LR":
        p = world(ch.objects["eye" + s]); lo, hi = p.min(0), p.max(0)
        for x in np.linspace(lo[0], hi[0], 15)[1:-1]:
            for z in np.linspace(lo[2], hi[2], 17)[1:-1]:
                ok, _, _, _, o, _ = bpy.context.scene.ray_cast(dep, Vector((x, lo[1] - 1, z)), Vector((0, 1, 0))); tot += 1; eye += ok and o.name.startswith(("eye", "shine"))
    return eye / tot


@pytest.mark.parametrize("name", ["cow", "sheep", "pig", "horse", "dog", "cat", "duck", "chick"])
def test_eyes_open_wide_and_shut_completely(name):
    """A blink once slid over the eyes like a visor, with the eye looking out above it; and highlights shone through closed lids."""
    assert seen(name, 0) > .45 and seen(name, 1) < .02, (seen(name, 0), seen(name, 1))


def test_the_eye_check_sees_a_visor(monkeypatch):
    monkeypatch.setattr(A, "SHUT", 1.1); assert seen("cow", 1) > .1


def mouth(name, wide, push=0.):
    """Area of the open mouth a viewer sees from the front, in square centimetres at the size of a cow. push: moves it into the head, as it once was."""
    from mathutils import Vector
    clear(); ch = make(name); V = np.zeros((3, len(A.DIALS))); V[:, IX["open"]] = wide; ch.perform(V); bpy.context.scene.frame_set(2); q = ("mouth",) if "mouth" in ch.objects else ("throat", "jaw")
    if push:
        ch.objects["mouth"].location.y += push
    bpy.context.view_layer.update(); dep = bpy.context.evaluated_depsgraph_get(); k = ch.scale; h, r = np.array(ch.head_centre) * k, ch.head_radii * k; n = 0; step = .006 * k
    for x in np.arange(-r[0], r[0], step):
        for z in np.arange(h[2] - r[2] * 1.25, h[2], step):
            ok, _, _, _, o, _ = bpy.context.scene.ray_cast(dep, Vector((x, -3, z)), Vector((0, 1, 0))); n += ok and o.name.startswith(q)
    return n * .6 ** 2


def between(name, wide, off=0.):
    """What the camera sees from the upper beak down to the tip of the lower one: the share that is plumage. off: lowers the lower beak, as it once was."""
    from mathutils import Vector
    clear(); ch = make(name); V = np.zeros((3, len(A.DIALS))); V[:, IX["open"]] = wide; ch.perform(V); bpy.context.scene.frame_set(2); jaw = ch.objects["jaw"]; jaw.location.z -= off; bpy.context.view_layer.update(); dep = bpy.context.evaluated_depsgraph_get(); seen = []
    for z in np.arange(ch.head_centre[2] * ch.scale + .02, .02, -.0015):
        ok, _, _, _, o, _ = bpy.context.scene.ray_cast(dep, Vector((0, -3, z)), Vector((0, 1, 0))); seen.append(o.name.split(".")[0] if ok else "")
    a, b = seen.index("beak"), len(seen) - seen[::-1].index("jaw"); return np.mean([s.endswith("_skin") for s in seen[a:b]])


@pytest.mark.parametrize("name", ["duck", "chick"])
def test_a_beak_opens_at_its_hinge(name):
    """The lower beak once came out of the breast, with white plumage between it and the upper one. The last line proves that the check would see it."""
    assert all(between(name, k) < .02 for k in (.35, 1.)); assert between(name, 1., .05) > .15


@pytest.mark.parametrize("name", FOUR)
def test_a_singing_mouth_is_seen(name):
    """For a while the mouth opened inside the head: the value moved, the picture did not."""
    shut, half, wide = (mouth(name, k) for k in (0, .4, 1)); assert shut < 6 and half > 18 and wide > 1.6 * half, (shut, half, wide)


def test_the_mouth_check_sees_a_hidden_mouth(): assert mouth("cow", 1, .05) < 10


@pytest.mark.parametrize("stand", [True, False])
@pytest.mark.parametrize("name", FOUR + ["duck", "chick"])
def test_the_camera_knows_how_tall_an_animal_is(name, stand):
    """Ducks and chicks once counted as half their size, so the camera cut off their heads."""
    from studio.render.scene import Scene
    sc = Scene("stage", seconds=.5, t0=2.); ch = sc.animal(name, name, dict(play=[dict(clip="idle", start=-8)], stand=stand)); top = world(ch.objects["skin"])[:, 2]; bpy.context.scene.frame_set(8); top = world(ch.objects["skin"])[:, 2].max(); assert abs(sc.people[name]["height"] / top - 1) < .12, (sc.people[name]["height"], top)


def cheer(brow, beak):
    """How far the outer end of a brow lies above the inner one, and the corners of the closed beak above its lower edge in the middle, in millimetres."""
    x, w = np.abs(brow[:, 0]), np.abs(beak[:, 0]) / np.abs(beak[:, 0]).max(); return 1000 * (brow[x > np.quantile(x, .92), 2].mean() - brow[x < np.quantile(x, .08), 2].mean()), 1000 * (beak[w > .92, 2].mean() - beak[w < .2, 2].min())


@pytest.mark.parametrize("kind", ["duck", "chick"])
def test_a_bird_looks_happy(kind):
    """The brows do not fall to the outside and the corners of the beak curl up."""
    clear(); a = A.Animal(kind); brow, beak = (np.array([v.co for v in a.objects[k].data.vertices]) for k in ("browL", "beak")); good = cheer(brow, beak); assert good[0] > -11 and good[1] > 6, good
    x, w = np.abs(brow[:, 0]), np.abs(beak[:, 0]) / np.abs(beak[:, 0]).max(); worried, flat = brow.copy(), beak.copy(); worried[:, 2] -= .13 * (x - x.min()); k = np.clip((w - .35) / .7, 0, 1); flat[:, 2] -= (.030 if kind == "duck" else .012) * k * k * (3 - 2 * k); bad = cheer(worried, flat); assert bad[0] < -11 and bad[1] < 6, f"known bad: the first duck, brows -15 mm, beak 5 mm {bad}"
