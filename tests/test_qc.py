"""Every quality check is proven on a known-good and a known-bad example. test_every_check_is_proven fails if one is missing."""
import copy
import numpy as np
import pytest
from PIL import Image
from conftest import SR, picture, tune_with_beat
from studio.qc import CHECKS, images, report, sound, stage

PROVEN = {}


def proof(check, good, bad, frames=None):
    """good must pass and bad must be caught; frames: numbers that must be among those reported."""
    L = lambda r: r if isinstance(r, list) else [r]; g, b = L(good), L(bad)
    assert all(f.ok for f in g), f"{check} complains about the good example: {[f.detail for f in g if not f.ok]}"
    assert any(not f.ok for f in b), f"{check} misses the bad example: {[f.detail for f in b]}"
    if frames:
        got = {i for f in b for i in f.frames}; assert set(frames) <= got, f"{check} reports frames {sorted(got)}, expected {frames}"
    PROVEN[check] = PROVEN.get(check, 0) + 1


# ---- pictures
def M(film): return images.measure_all(film)


def spoilt(film, tmp_path, k, fn):
    """The good film with frame(s) k changed by fn."""
    out = []
    for i, p in enumerate(film):
        q = tmp_path / p.name
        if i in k:
            r = fn(Image.open(p).convert("RGB")); r.save(q) if r is not None else q.write_bytes(p.read_bytes()[:900])
        else:
            q.write_bytes(p.read_bytes())
        out.append(q)
    return images.measure_all(out)


def test_frames_complete(film, tmp_path):
    proof("frames complete", images.complete(M(film), size=(640, 360)), images.complete(spoilt(film, tmp_path, [7], lambda im: None), size=(640, 360)), [7])
    assert not images.complete(spoilt(film, tmp_path, [3], lambda im: im.resize((320, 180))), size=(640, 360)).ok


def test_not_blank(film, tmp_path):
    proof("not blank", images.blank(M(film)), images.blank(spoilt(film, tmp_path, [5], lambda im: Image.new("RGB", im.size, "black"))), [5])
    assert not images.blank(spoilt(film, tmp_path, [6], lambda im: Image.new("RGB", im.size, "#808080"))).ok


def test_not_frozen(film, tmp_path):
    still = [film[min(i, 12) if i < 24 else i] for i in range(40)]; proof("not frozen", images.frozen(M(film)), images.frozen(images.measure_all(still)), [15, 20])


def test_no_flicker(film, tmp_path):
    flash = lambda im: Image.blend(im, Image.new("RGB", im.size, "white"), .35); proof("no flicker", images.flicker(M(film)), images.flicker(spoilt(film, tmp_path, [20], flash)), [20])


def test_steady_light(film, tmp_path):
    dim = lambda im: im.point(lambda v: int(v * .7)); proof("steady light", images.light_jump(M(film)), images.light_jump(spoilt(film, tmp_path, range(20, 40), dim)), [20])


def test_well_exposed(film, tmp_path):
    proof("well exposed", images.exposure(M(film)), images.exposure(spoilt(film, tmp_path, [9], lambda im: im.point(lambda v: int(v * .12)))), [9])
    assert not images.exposure(spoilt(film, tmp_path, [9], lambda im: im.point(lambda v: min(255, v * 4)))).ok and not images.exposure(spoilt(film, tmp_path, [9], lambda im: im.convert("L").convert("RGB"))).ok


def test_clean_picture(film, tmp_path):
    r = np.random.RandomState(1)
    def grain(im): return Image.fromarray(np.clip(np.asarray(im, float) + r.normal(0, 14, (*im.size[::-1], 1)), 0, 255).astype(np.uint8))
    def dots(im): a = np.asarray(im).copy(); a[r.randint(0, 360, 160), r.randint(0, 640, 160)] = 255; return Image.fromarray(a)
    proof("clean picture", images.noise(M(film)), images.noise(spoilt(film, tmp_path, [11], grain)), [11]); assert not images.noise(spoilt(film, tmp_path, [12], dots)).ok


def test_sharp_picture(film, tmp_path):
    from PIL import ImageFilter
    proof("sharp picture", images.sharp(M(film)), images.sharp(spoilt(film, tmp_path, [4], lambda im: im.filter(ImageFilter.GaussianBlur(9)))), [4])


# ---- sound
@pytest.fixture(scope="module")
def song():
    from studio.audio.voice import normalise
    x = tune_with_beat(16., 120.); return normalise(np.stack([x, x], 1), -14., -1.2)


def test_loudness(song): proof("loudness", sound.loud(song), sound.loud(song * .35))


def test_no_overload(song): proof("no overload", sound.overload(song), sound.overload(np.clip(song * 4, -1, 1)))


def test_no_gaps(song):
    b = song.copy(); b[5 * SR:7 * SR] = 0; proof("no gaps", sound.gaps(song), sound.gaps(b))


def test_no_clicks(song):
    b = song.copy(); b[int(3.37 * SR)] += .8; b[int(9.11 * SR)] -= .8; proof("no clicks", sound.clicks(song), sound.clicks(b))


def test_balanced(song):
    proof("balanced", sound.balance(song), sound.balance(song * np.array([1., .5]))); assert not sound.balance(song + .05).ok


def test_sound_fits_picture(song): proof("sound fits picture", sound.length(song, 16.), sound.length(song[:13 * SR], 16.))


def test_tempo_matches(song):
    from studio.animation.performance import Clock
    proof("tempo matches", sound.tempo(song, Clock(bpm=120)), sound.tempo(song, Clock(bpm=120, first=.15))); assert not sound.tempo(song, Clock(bpm=113)).ok


def syllables(shift=0., n=240):
    """A hummed voice of separate syllables, and a mouth that follows it (optionally late)."""
    r = np.random.RandomState(2); t = np.arange(n * SR // 30) / SR; v = np.zeros(len(t)); m = np.zeros(n); at = .3
    while at < n / 30 - .6:
        d = r.uniform(.16, .5); e = np.clip(np.minimum((t - at) / .03, (at + d - t) / .05), 0, 1); v += e * sum(np.sin(2 * np.pi * 220 * k * t) / k for k in range(1, 9)) * .1; f = np.arange(n) / 30; m = np.maximum(m, np.clip(np.minimum((f - at - shift + .03) / .06, (at + shift + d + .04 - f) / .08), 0, 1)); at += d + r.uniform(.1, .4)
    return m, v


def test_mouth_in_sync():
    m, v = syllables(); late, _ = syllables(.2); proof("mouth in sync", sound.lips(m, v), sound.lips(late, v)); assert not sound.lips(np.zeros(240) + .2, v).ok
    n, q = len(m), 48000 // 30; loud = [m * .5, m * 1.6 + .3]; assert sound.lips(loud, [v, v]).ok                 # a cheerful, wider mouth in one shot is no fault
    held = np.r_[m, np.full(60, .7)]; quiet = np.r_[v, np.zeros(60 * q)]; assert sound.lips([held], [quiet]).ok and not sound.lips([np.r_[late, np.full(60, .7)]], [quiet]).ok     # neither is a smile held after the last word
    chatter = np.r_[m[:90], np.abs(np.sin(np.arange(200) * .9))]; assert not sound.lips([chatter], [np.r_[v[:90 * q], np.zeros(200 * q)]]).ok, "moving lips without a voice"


# ---- scene: real shots built in Blender, one tidy and several spoilt on purpose
def shot(cast, cam=None, frames=40, set_="stage"):
    from studio.planning.show import Show, assemble
    s = Show(dict(title="t", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=frames / 15, set=set_, camera=cam or {}, cast=cast)])); sc, _ = assemble(s, "1", "preview"); return stage.track(sc)


who = lambda n, x=0., y=0., clip="groove", **k: dict(name=n, at=[x, y], play=[dict(clip=clip, start=-8)], **k)


@pytest.fixture(scope="module")
def tidy(): return shot([who("mimi", -.7), who("leo", .7)])


def test_a_flower_over_an_eye_is_seen_and_cleared():
    """A tulip once covered the duck's eye while the middle of the face stayed free. The engine clears such flowers; the check sees them if it does not."""
    import bpy
    from studio.planning.show import Show, assemble
    sc, _ = assemble(Show(dict(title="t", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=.8, set="farm", light="noon", camera=dict(size="full", height="low"), cast=[who("duck", -.6, clip="look"), who("chick", .6, clip="look")])])), "1", "preview")
    sizes = lambda: np.array([q.value for q in bpy.data.objects["flowers"].data.attributes["scl"].data]); start = sizes(); assert (start == 0).mean() < .15, "most of the meadow is kept"; good = stage.visible(stage.track(sc, 3))
    sc.frame(0); bpy.context.view_layer.update(); C = np.array(sc.camera.matrix_world.translation); F = sc.face(sc.chars["duck"], True); p = C + .45 * (F[3] - C); o = bpy.data.objects["flowers"]; tall = max(v.co.z for v in bpy.data.objects["flowers_02"].data.vertices); o.data.vertices[0].co = p - [0, 0, 1.2 * (tall - .04)]; o.data.attributes["scl"].data[0].value = 1.2; o.data.attributes["pick"].data[0].value = 2; o.data.update()
    bad = stage.visible(stage.track(sc, 3)); proof("faces visible", good, bad); assert ["duck" in f.detail for f in bad if not f.ok] == [True]
    sc.clear_view(); assert sizes()[0] == 0 and all(f.ok for f in stage.visible(stage.track(sc, 3)))


def test_the_meadow_is_the_same_at_every_quality():
    import bpy
    from studio.render.scene import Scene
    def flowers(detail): Scene("farm", "noon", .1, detail=detail); m = bpy.data.objects["flowers"].data; return np.array([v.co[:] for v in m.vertices])
    assert np.array_equal(flowers(.35), flowers(1.))


def test_scene_framing_and_view(tidy):
    proof("faces in frame", stage.in_frame(tidy), stage.in_frame(shot([who("mimi", -.7), who("leo", .7)], dict(offset=[.55, 0]), 12)))
    proof("faces visible", stage.visible(tidy), stage.visible(shot([who("mimi"), who("cow", 0, -.95, "idle")], dict(on=["mimi"]), 24)))


def test_scene_feet(tidy):
    lift = lambda z: [[-9, 0, 0, 0, z, "hold"], [99, 0, 0, 0, z, "hold"]]; proof("feet on the ground", stage.grounded(tidy), stage.grounded(shot([who("mimi", path=lift(.25))]))); assert any(not f.ok for f in stage.grounded(shot([who("mimi", path=lift(-.15))], frames=12)))
    skate = shot([who("mimi", clip="idle", path=[[0, -1, 0, 0, 0, "hold"], [2.6, 1, 0, 0, 0, "linear"]])]); proof("no sliding feet", stage.sliding(tidy), stage.sliding(skate))


def test_scene_collisions_and_hands(tidy):
    proof("no collisions", stage.collisions(tidy), stage.collisions(shot([who("mimi", -.12), who("leo", .12)], frames=12)))
    bad = copy.deepcopy({k: v for k, v in tidy.items() if k == "frames"}); bad["people"] = {"mimi": {**tidy["people"]["mimi"], "handin": np.full(len(tidy["frames"]), .5)}}; proof("hands outside head", stage.hands(tidy), stage.hands(bad))


def test_scene_clothes(tidy, monkeypatch):
    from studio.animation.pose import Poser
    good = shot([who("mimi", clip="march")], frames=30); real = Poser._cloth
    def stiff(self, D, pos, v, q):                              # a skirt that ignores the legs
        real(self, D, pos, v, q)
        for k in self.skirt:
            D[k + "a"] = D[k + "b"] = D["hips"]
    monkeypatch.setattr(Poser, "_cloth", stiff); proof("clothes fit", stage.clothes(good), stage.clothes(shot([who("mimi", clip="march")], frames=30)))


def test_scene_movement(tidy):
    jump = shot([who("mimi", path=[[0, 0, 0, 0, 0, "hold"], [1.3, .8, 0, 0, 0, "hold"], [9, .8, 0, 0, 0, "hold"]])]); proof("no jerks", stage.pops(tidy), stage.pops(jump))
    p = tidy["people"]["mimi"]; statue = dict(frames=tidy["frames"], people={"mimi": {**p, "pos": np.repeat(p["pos"][:1], len(p["pos"]), 0)}}); proof("keeps moving", stage.alive(tidy), stage.alive(statue))


def test_scene_camera(tidy):
    cam = dict(on=["mimi"], size="close"); y = shot([who("mimi")], cam, 6)["camera"][0, 1]; c = shot([who("mimi"), who("cow", 0, y + .55, "idle", scale=1.35)], cam, 6); proof("camera placement", stage.camera(tidy), stage.camera(c)); j = dict(tidy, camera=tidy["camera"] + (np.arange(len(tidy["frames"])) % 9 == 0)[:, None] * .5); assert not stage.camera(j).ok if not isinstance(stage.camera(j), list) else any(not f.ok for f in stage.camera(j))


def test_report_names_the_frames_to_redo(film, tmp_path):
    L, _ = images.all_checks(film, "010", (640, 360)); m = spoilt(film, tmp_path, [20], lambda im: Image.new("RGB", im.size, "black")); r = report.write(L + [images.blank(m, "020")], tmp_path / "r", "test"); assert r["redo"] == {"020": [20]} and r["failed"] == 1 and "020" in (tmp_path / "r" / "qc.md").read_text()


def test_every_check_is_proven():
    missing = set(CHECKS) - set(PROVEN); assert not missing, f"checks without a good and a bad example: {sorted(missing)}"
