"""Sets, seasons, weather, light, effects and cameras. The slow test renders every light and measures that it looks as promised."""
import numpy as np
import pytest
from studio.animation.performance import Clock, Performance
from studio.camera import MOVES, SIZES
from studio.environments.fx import BURSTS, WEATHER
from studio.environments.sets import SEASONS, SETS
from studio.lighting import PRESETS
from studio.render.scene import Scene

C = Clock(bpm=120)


def scene(set_="stage", light=None, n=30, who=("mimi",), shot=None, **k):
    s = Scene(set_, light, seconds=n / 30, clock=C, detail=.25, **k)
    for i, w in enumerate(who):
        s.cast(w, Performance(w, C).play("groove", -4), ((i - (len(who) - 1) / 2) * 1.2, 0), strands=False)
    s.shoot(**(shot or dict(size="full"))); s.lit(); return s


@pytest.mark.parametrize("name", sorted(SETS))
def test_set(name):
    """Builds, has ground under the stage area, objects with materials and nothing standing where people dance."""
    import bpy
    from mathutils import Vector
    s = Scene(name, seconds=.1, clock=C, detail=.25); s.shoot(size="wide"); s.frame(0); bpy.context.view_layer.update(); L = [o for o in bpy.context.scene.objects if o.type == "MESH"]; assert len(L) >= (1 if name == "stage" else 8); assert all(o.data.materials for o in L if len(o.data.polygons)); G = s.set.ground; g = G(np.array([-1., 0, 1.]), np.zeros(3)); assert np.ptp(np.asarray(g) * np.ones(3)) < .12; dg = bpy.context.evaluated_depsgraph_get()
    for x in (-1., 0, 1.):
        z = float(np.asarray(G(np.array([x]), np.array([0.]))).ravel()[0]); hit, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((x, 0, z + 1.6)), Vector((0, 0, -1)), distance=3.); assert hit and abs(loc[2] - z) < .30, f"something {loc[2] - z:.2f} m high stands on the stage at x={x}"


def test_same_seed_same_place_other_seed_other_place():
    import bpy
    def sig(seed): Scene("park", seconds=.1, clock=C, detail=.25, set_opts=dict(seed=seed)); return sorted(tuple(round(float(q), 3) for q in o.location) for o in bpy.context.scene.objects)
    a, b, c = sig(1), sig(1), sig(2); assert a == b and a != c


@pytest.mark.parametrize("season", SEASONS)
def test_seasons_build(season): scene("park", who=(), set_opts=dict(season=season))


@pytest.mark.parametrize("size", sorted(SIZES))
def test_shot_sizes_frame_the_child(size):
    from studio.qc import stage
    D = stage.track(scene(shot=dict(size=size), n=6)); U = D["uv"]["mimi"][0]; h = U[2, 1] - U[3, 1]; tops = dict(extreme_close=(.5, 1.3), close=(.4, 1.), medium_close=(.3, .8), medium=(.25, .65), cowboy=(.2, .55), full=(.15, .5), wide=(.1, .35), establishing=(.03, .15)); lo, hi = tops[size]; assert lo < h < hi, f"head fills {h:.2f} of the picture"; assert abs(U[0, 0] - .5) < .12


@pytest.mark.parametrize("move", MOVES)
def test_camera_moves(move):
    """Every move is smooth, really moves (except static) and keeps the face in the picture."""
    from studio.qc import stage
    D = stage.track(scene(shot=dict(size="full", move=move, amount=1.), n=45)); assert all(f.ok for f in stage.camera(D)), [f.detail for f in stage.camera(D)]; f = 20 if move in ("whip_in", "reveal") else 0; assert all(q.ok for q in stage.in_frame(D, hidden_until=f)); c, U = D["camera"], D["uv"]["mimi"][:, 0, :2]; moved = np.ptp(c, 0).max() + np.ptp(U, 0).max(); assert (moved > .05) or move == "static"


@pytest.mark.parametrize("prop, side, fist", [("flower", "L", True), ("pumpkin", "R", False), ("drum", "L", False), ("ball", "R", False), ("bucket", "L", False), ("balloon", "R", True), ("toothbrush", "L", True)])
def test_holding_a_prop(prop, side, fist):
    """It stays at the palm while the character dances, upright, of sensible size, and is there only between its beats."""
    import bpy
    from studio.planning.show import Show, assemble
    s = Show(dict(title="h", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", cast=[dict(name="leo", at=[.4, 0], facing=25, play=[dict(clip="groove", start=-4)])], props=[dict(prop=prop, hold="leo", side=side, start=1, end=3)])])); assert s.problems() == []
    sc, _ = assemble(s, "1", "preview"); arm = sc.chars["leo"].rig.obj; o = next(q for q in bpy.context.scene.objects if q.name.split(".")[0] == prop or (q.name.startswith(prop) and q.parent is None))
    def look(i): sc.frame(i); bpy.context.view_layer.update(); B = arm.pose.bones; palm = arm.matrix_world @ ((B[f"hand.{side}"].head + B[f"middle1.{side}"].head) / 2); V = np.array([o.matrix_world @ v.co for v in o.data.vertices]); return np.array(palm), V, np.array(o.matrix_world)
    for i in (18, 25, 32, 40):
        palm, V, M = look(i); size = np.ptp(V, 0).max(); assert .1 < size < .45, size; assert M[2, 2] / np.linalg.norm(M[:3, 2]) > .999, "not upright"; gap = np.linalg.norm(V - palm, axis=1).min(); assert gap < .08, gap; assert fist or V[:, 2].min() > palm[2], "goes through the open hand"
    assert np.ptp(look(5)[1], 0).max() < .001 and np.ptp(look(55)[1], 0).max() < .001


@pytest.mark.parametrize("who, prop", [("mimi", "pumpkin"), ("leo", "ball"), ("joe", "bucket"), ("leo", "drum"), ("lila", "teddy"), ("sana", "mixing_bowl")])
def test_carrying_with_both_hands(who, prop):
    """The object fills the space between the palms: hands touch it from both sides and are neither inside it nor away from it."""
    import bpy
    from studio.planning.show import Show, assemble
    s = Show(dict(title="h", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", cast=[dict(name=who, at=[.3, 0], facing=-30, play=[dict(clip="groove", start=-4)])], props=[dict(prop=prop, hold=who, side="both")])])); assert s.problems() == []
    sc, _ = assemble(s, "1", "preview"); ch = sc.chars[who]; arm = ch.rig.obj; o = next(q for q in bpy.context.scene.objects if q.name.split(".")[0] == prop)
    for i in (0, 17, 34, 50):
        sc.frame(i); bpy.context.view_layer.update(); B = arm.pose.bones; P = [np.array(arm.matrix_world @ ((B[f"hand.{q}"].head + B[f"middle1.{q}"].head) / 2)) for q in "LR"]; apart = np.linalg.norm(P[0] - P[1]); ax = (P[0] - P[1]) / apart; V = np.array([o.matrix_world @ v.co for v in o.data.vertices]); c = (P[0] + P[1]) / 2
        A, Z = (V[[e.vertices[j] for e in o.data.edges]] for j in (0, 1)); h = (c[2] - A[:, 2]) / np.where(np.abs(Z[:, 2] - A[:, 2]) < 1e-6, np.nan, Z[:, 2] - A[:, 2]); cut = (h > -.01) & (h < 1.01); d = (A + h[:, None] * (Z - A) - c)[cut] @ ax     # outline at the height of the hands
        room = apart / 2 - np.array([d.max(), -d.min()]); assert (room > -.03).all() and (room < .06).all(), (prop, i, room.round(3))


def test_a_prop_cannot_be_held_by_someone_absent():
    from studio.planning.show import Show
    make = lambda who: Show(dict(title="h", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", cast=[dict(name="leo", at=[0, 0]), dict(name="cow", at=[1, 1])], props=[dict(prop="flower", hold=who)])])).problems(); assert make("leo") == [] and "mimi" in make("mimi")[0] and "cow" in make("cow")[0]


@pytest.mark.parametrize("kind", WEATHER)
def test_weather_moves(kind):
    import bpy
    from studio.planning.show import Show, assemble
    s = Show(dict(title="w", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=2, set="park", weather=kind, cast=[])])); assert s.problems() == []; sc, _ = assemble(s, "1", "preview"); assert sc.n == 30
    pts = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.vertices)]; read = lambda: {o.name: np.array([v.co[:] for v in o.data.vertices[:60]]) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3] for o in pts}; sc.frame(0); bpy.context.view_layer.update(); a = read(); sc.frame(12); bpy.context.view_layer.update(); b = read(); assert any(np.abs(a[k] - b[k]).max() > .02 for k in a if kind in k.lower()) or any(np.abs(a[k] - b[k]).max() > .02 for k in a), "nothing moves"


@pytest.mark.parametrize("kind", BURSTS)
def test_bursts(kind):
    from studio.planning.show import Show, assemble
    s = Show(dict(title="b", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", fx=[dict(kind=kind, beat=1)], cast=[])])); assert s.problems() == []; sc, _ = assemble(s, "1", "preview"); sc.frame(30)


@pytest.mark.slow
def test_every_light_looks_as_promised(tmp_path):
    """Night is dark but readable, day is bright, faces are never lost, nothing is burnt out."""
    from PIL import Image
    from studio.qc import stage
    from studio.render.settings import setup
    L = {}
    for name in PRESETS:
        s = scene("bedroom" if "indoor" in name else "stage" if name == "studio" else "park", name, n=2, shot=dict(size="medium")); setup("preview", 320, 180, scale=1., spp=8); s.render(0, tmp_path / "a.png"); D = stage.track(s); u, v = D["uv"]["mimi"][0, 1, :2]; a = np.asarray(Image.open(tmp_path / "a.png").convert("L"), float); y, x = int((1 - v) * 180), int(u * 320); f = a[max(y - 8, 0):y + 25, max(x - 25, 0):x + 25]; L[name] = (a.mean(), f.mean(), (a > 253).mean())
    print({k: tuple(round(float(q), 2) for q in v) for k, v in L.items()}); assert all(75 < f < 235 for _, f, _ in L.values()), L; assert all(b < .10 for *_, b in L.values()), L; assert L["night"][0] < .75 * L["noon"][0] and L["indoor_night"][0] < .8 * L["indoor_day"][0], L


def where():
    """Where everything except the people is: placement and, for clouds of points such as bubbles, the points themselves."""
    import bpy
    return {o.name: (np.array(o.matrix_world), np.array([v.co for v in o.data.vertices]) if len(o.data.vertices) < 4000 else 0.) for o in bpy.context.scene.objects if o.type == "MESH" and "mimi" not in o.name.lower()}


def moved(a, b): return sum(max(np.abs(p - q).max() for p, q in zip(a[k], b[k])) > .01 for k in a)


def test_movement_is_not_seen_where_nothing_moves():
    import bpy
    s = scene("kitchen", n=40); s.frame(0); bpy.context.view_layer.update(); a = where(); s.frame(0); bpy.context.view_layer.update(); assert moved(a, where()) == 0


@pytest.mark.parametrize("name", ["kitchen", "bathroom", "beach"])
def test_new_places_move_and_show_faces(name):
    """Steam, bubbles, duck and surf move by themselves; the stage in front is free, so that a face in the middle is not hidden."""
    import bpy
    s = scene(name, n=40); s.frame(0); bpy.context.view_layer.update(); a = where(); s.frame(39); bpy.context.view_layer.update(); assert moved(a, where()) >= 2
    from mathutils import Vector
    c = bpy.context.scene.camera.matrix_world.translation; f = s.face(s.chars["mimi"])[1]; dg = bpy.context.evaluated_depsgraph_get(); hit, loc, *_ = bpy.context.scene.ray_cast(dg, c, (Vector(f) - c).normalized()); assert hit and (loc - Vector(f)).length < .15


def test_ceilings_are_seen_but_keep_no_light_out():
    import bpy
    scene("kitchen", who=()); o = next(o for o in bpy.context.scene.objects if o.name.startswith("Ceiling")); assert o.visible_camera and not o.visible_shadow and not o.visible_diffuse


def test_a_splash_flies_up_falls_back_and_ends():
    import bpy
    from studio.planning.show import Show, assemble
    s = Show(dict(title="p", fps=30, clock=dict(bpm=120), shots=[dict(id="1", start=0, end=6, set="street", set_opts=dict(wet=True), fx=[dict(kind="splash", beat=2, at=[.98, -.70, .1])], cast=[dict(name="kai", at=[.98, -.70], play=[dict(clip="splash", start=.75)])])])); assert s.problems() == []; sc, _ = assemble(s, "1", "preview")
    o = next(o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("splash")); top = []

    def look(i):
        sc.frame(i); bpy.context.view_layer.update(); z = np.array([v.co[2] for v in o.data.vertices]); k = np.array([a.value for a in o.data.attributes["scl"].data]) > 0; return (z[k].max() if k.any() else 0.), int(k.sum())
    before, *flight, after = [look(i) for i in (28, 31, 36, 45, 55, 75)]; assert before[1] == 0 and after[1] == 0, "drops hang in the air"; top = [h for h, n in flight]; assert max(top) > .35 and top[-1] < max(top) - .15, top
    P = sc.people["kai"]; z = P["V"][:, __import__("studio.animation.pose", fromlist=["IX"]).IX["z"]]; land = next(i for i in range(12, 40) if z[i] < .01 and z[i - 1] > .01); assert abs(land - 30) <= 1, "the feet must land with the splash"


def test_puddles_face_the_sky():
    from studio.environments import kit
    N = np.array([p.normal[:] for p in kit.puddle().data.polygons]); assert (N[:, 2] > 0).all(), "a puddle facing down is black"


def test_street_options():
    import bpy
    dry = scene("street", who=()); n = len(bpy.context.scene.objects); names = {o.name.split(".")[0].lower() for o in bpy.context.scene.objects}; assert "puddle" not in names
    from studio.planning.show import Show, assemble
    s = Show(dict(title="w", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="street", set_opts=dict(wet=True, rainbow=True), cast=[])])); assert s.problems() == []; sc, _ = assemble(s, "1", "preview"); assert len(bpy.context.scene.objects) > n and {"puddle_left", "puddle_right"} <= set(sc.set.marks)


def test_nothing_drifts_in_front_of_a_face():
    """Petals between the camera and a face fade away; without that rule they cover it."""
    from studio.environments import fx
    from studio.planning.show import Show, assemble
    s = Show(dict(title="v", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=8, set="garden", weather=dict(kind="petals", amount=4., box=[-2, 2, -4, 1]), cast=[dict(name="leo", play=[dict(clip="groove", start=-4)]), dict(name="duck", at=[1., 0], play=[dict(clip="idle", start=0)])], camera=dict(size="medium"))])); sc, _ = assemble(s, "1", "preview"); import bpy
    o = next(o for o in bpy.context.scene.objects if o.name.startswith("petals")); bad = ok = 0
    for i in range(0, 110, 6):
        sc.frame(i); P = np.array([v.co[:] for v in o.data.vertices]); k = np.array([a.value for a in o.data.attributes["scl"].data]); R = sc.sight(); assert len(R) == 2
        for C, m, r in R:
            d = m - C; u = (P - C) @ d / (d @ d); hit = (u > .05) & (u < .97) & (np.linalg.norm(P - C - u[:, None] * d, axis=1) < u * r); bad += int((k[hit] > .02).sum()); ok += int(hit.sum())
    assert ok > 5 and bad == 0, (ok, bad); assert (k > .5).mean() > .5, "the other petals stay"
    assert fx.free(np.array([[0., 0, 0], [3., 0, 0]]), [(np.array([0., -4, 0]), np.array([0., 1, 0]), .3)]).round(2).tolist() == [0., 1.]


def test_stars_fly_round_a_face():
    """A burst right in front of a child: stars that cross the face are not shown, the others are."""
    from studio.planning.show import Show, assemble
    s = Show(dict(title="v", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=6, set="garden", fx=[dict(kind="stars", beat=.5, at=[0, -.6, 1.1], n=160)], cast=[dict(name="leo", play=[dict(clip="groove", start=-4)])], camera=dict(size="medium"))])); sc, _ = assemble(s, "1", "preview"); import bpy
    o = next(o for o in bpy.context.scene.objects if o.name.startswith("stars")); bad = ok = shown = 0
    for i in range(12, 60, 4):
        sc.frame(i); P = np.array([v.co[:] for v in o.data.vertices]); k = np.array([a.value for a in o.data.attributes["scl"].data]); shown = max(shown, int((k > .5).sum()))
        for C, m, r in sc.sight():
            d = m - C; u = (P - C) @ d / (d @ d); hit = (u > .05) & (u < .97) & (np.linalg.norm(P - C - u[:, None] * d, axis=1) < u * r); bad += int((k[hit] > .02).sum()); ok += int(hit.sum())
    assert ok > 5 and bad == 0 and shown > 60, (ok, bad, shown)


@pytest.mark.parametrize("who", ["bo", "mimi", "sam"])
def test_the_opening_peeks_from_the_first_frame(who):
    """Two eyes over the lower edge at once, whatever the height; after the jump the whole face. Known bad: the old start far below shows an empty picture."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view as view
    from mathutils import Vector
    from studio.planning.hooks import make
    from studio.planning.show import Show, assemble
    def rows(shot, frame):
        s = Show(dict(title="p", clock=dict(bpm=120), shots=[shot])); sc, _ = assemble(s, "010", "preview"); sc.frame(frame); c = bpy.context.scene; ch = next(iter(sc.chars.values())); y = lambda P: [view(c, c.camera, Vector(p)).y for p in P]; F = y(sc.face(ch, True)); B = y(sc.face(ch)); return F[4], B[3], B[2]          # eyes, chin, crown
    q = make("pop_up", 0, [who], "stage", "010"); eyes, chin, _ = rows(q, 0); assert .02 < eyes < .45 and chin < .02, (eyes, chin); eyes, chin, crown = rows(q, 50); assert chin > .15 and crown < 1.02, (chin, crown)
    q["cast"][0]["path"][:2] = [[-1, 0, 0, 0, -1.25, "hold"], [0, 0, 0, 0, -1.25, "hold"]]; assert rows(q, 0)[0] < 0


def test_the_bus_rolls_and_the_driver_steers():
    """Wheels turn exactly as far as the road moves, the landscape passes without jumps, and the driver's hands stay on the steering wheel."""
    import bpy
    from studio.environments.rides import CAB, FLOOR, WHEEL
    s = Scene("bus", seconds=2., clock=C, detail=.25, set_opts=dict(speed=2.6))
    b = s.set.parts["bus"]; w = [o for o in b.children if o.get("wheel")]; road = next(o for o in bpy.data.objects if o.name.startswith("dashes")); assert len(w) == 4

    def at(t): s.set.tick(t, t * 2); return [np.array(o.matrix_basis) for o in w], float(road.location.x)
    (A, x0), (B, x1) = at(.10), at(.14); moved = (x0 - x1) % 2.4; assert abs(moved - 2.6 * .04) < 1e-4
    for o, p, q in zip(w, A, B):
        R = q[:3, :3] @ p[:3, :3].T; assert abs(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)) * o["wheel"] - moved) < 2e-3 and (R @ [0, 0, 1.])[0] > 0, "the top of a wheel that drives to +X moves to +X"
    d = np.diff([at(t)[1] for t in np.arange(0, 3, .02)]); assert (d[d < 0] > -.06).all() and (d[d > 0] > 2.3).all(), "either a small step or a whole tile"
    assert s.set.z(0, 0) == FLOOR and s.set.z(1.7, 0) == CAB and s.set.z(0, -2) == 0; helm = next(o for o in b.children_recursive if o.get("steer")); at_ = {}
    for who in ("sam", "otto"):                    # a tall and a small driver: the wheel comes to the hands
        s = Scene("bus", seconds=2., clock=C, detail=.25); s.cast(who, Performance(who, C).play("drive", -8), (1.66, .068), 78, strands=False); s.shoot(size="wide"); s.lit(); helm = next(o for o in s.set.parts["bus"].children_recursive if o.get("steer")); arm = s.chars[who].rig.obj; far = []
        for k in range(5, 60, 5):
            s.frame(k); bpy.context.view_layer.update(); M = np.linalg.inv(np.array(helm.matrix_world)); far += [abs(np.linalg.norm((M @ np.r_[np.array(arm.matrix_world @ ((arm.pose.bones[f"hand.{q}"].head + arm.pose.bones[f"middle1.{q}"].head) / 2)), 1.])[:3]) - .212) for q in "LR"]
        at_[who] = np.array(helm.matrix_world)[:3, 3]; assert max(far) < .07, f"a hand of {who} is {max(far):.3f} m off the rim"
    assert at_["sam"][2] - at_["otto"][2] > .05, "one wheel for all would hang in front of a small driver's face"; assert np.linalg.norm(at_["sam"] - WHEEL) < .06
