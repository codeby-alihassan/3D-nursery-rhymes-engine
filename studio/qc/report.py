"""Runs quality control on a show and writes a report that says which shots need work."""
import json
import time
from pathlib import Path
import numpy as np
from . import CHECKS, found

ENOUGH = 180         # frames on screen before lip-sync is judged


def scene_report(show, shots=None, step=1, log=print):
    """Build every shot (nothing is rendered) and check staging, movement and lip sync."""
    from ..animation.performance import GROUPS
    from ..animation.pose import IX
    from ..audio.io import load
    from ..planning.show import assemble
    from . import sound, stage
    out, sung = [], {}; v = show.audio("voice") or show.audio("guide"); voice = load(v) if v and v.exists() else None
    for s in show.shots:
        if shots and s["id"] not in shots:
            continue
        t = time.time(); sc, _ = assemble(show, s["id"], "preview"); D = stage.track(sc, step); rises = any(k[4] < -.3 for q in s.get("cast", []) for k in q.get("path", [])); L = stage.all_checks(D, s["id"], show.fps / step, rises, max(int(round(float(show.clock.time(s["faces_from"])) * show.fps)) - show.frames(s)[0], 0) if "faces_from" in s else 0); a, n = show.frames(s)
        if voice is not None:
            snd = show.sounds()
            for q in s.get("cast", []):
                p = sc.people[q["name"]]
                if hasattr(sc.chars[q["name"]], "rig") and q.get("sing", True) and snd.get(q["name"], snd.get("*")):
                    k = int(a / show.fps * 48000); m = p["V"][:, IX["open"]] + .5 * p["V"][:, IX["wideM"]] + .3 * p["V"][:, IX["funnel"]]; sung.setdefault(q["name"], []).append((s["id"], m[:n], np.pad(voice, (0, 48000))[k: k + int(n / show.fps * 48000)]))
        out += L; log(f"shot {s['id']}: " + (f"{sum(not f.ok for f in L)} finding(s)" if any(not f.ok for f in L) else "clean") + f" ({time.time() - t:.0f} s)")
    for name, L in sung.items():                    # judged over everything the singer sings. Measured: single shots of 2 to 3 s point anywhere, 6 s and more show a mouth that is 3 frames late
        if (k := sum(len(x) for _, x, _ in L)) < ENOUGH:
            log(f"{name}: {k / show.fps:.1f} s on screen are too short to judge the lips")
        else:
            r = sound.lips([x for _, x, _ in L], [x for *_, x in L], show.fps); r.detail = f"{name}: {r.detail}"; r.level = r.level if show.audio("voice") else "review"; out.append(r)          # a guide voice was separated from a finished mix: music is left in it, so a person decides
    return out


def frame_report(job, log=print, every=1):
    """Check the rendered frames of a job."""
    from . import images
    out, sheet = [], []
    for s in job.show.shots:
        if s["id"] not in job.keys:
            continue
        a, n = job.show.frames(s); d = job.folder(s["id"]); W = job.wanted(s["id"]); have = [i for i in W if (d / f"f_{i:05d}.png").exists()]; miss = sorted(set(W) - set(have)); out.append(found("frames complete", miss, f"{len(miss)} of {len(W)} not rendered" if miss else f"{len(W)} frames", s["id"], miss))
        if not have:
            continue
        have = have[::every]; sparse = len(have) < 2 or have[1] - have[0] > 1; night = "night" in str(s.get("light") or "") or s.get("light") == "dream"; allow = [i for i in range(n) for e in s.get("fx", []) if abs(a + i - float(job.show.clock.time(e["beat"])) * job.show.fps) < 6]; L, M = images.all_checks([d / f"f_{i:05d}.png" for i in have], s["id"], job.size, night, sparse, allow)
        for f in L:
            f.frames = [have[i] for i in f.frames if i < len(have)]
        out += L; bad = {i for f in L if not f.ok for i in f.frames}; pick = sorted(set(have[:: max(1, len(have) // 5)][:6]) | set(sorted(bad)[:4])); sheet += [(f"{s['id']} / {i}", d / f"f_{i:05d}.png", i in bad) for i in pick]; log(f"shot {s['id']}: " + ("clean" if not bad and not miss else f"{len(bad)} frame(s) flagged, {len(miss)} missing"))
    p = images.contact_sheet([(a, b) for a, b, _ in sheet], job.dir / "contact_sheet.png", marks=[a for a, _, c in sheet if c]); return out, p


def sound_report(show):
    from ..audio.io import load
    from . import sound
    a = show.audio()
    if not a or not a.exists():
        return [found("loudness", True, "no sound file")]
    return sound.all_checks(load(a, mono=False), show.total / show.fps, show.clock)


def write(findings, folder, title="", sheet=None, name="qc"):
    """JSON for tools, Markdown for people. Returns a summary with the shots to redo."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); bad = [f for f in findings if not f.ok and f.level == "error"]; look = [f for f in findings if not f.ok and f.level == "review"]; redo = {}
    for f in bad:
        if f.shot and CHECKS[f.check][0] == "render":
            redo.setdefault(f.shot, set()).update(f.frames)
    r = dict(title=title, passed=sum(f.ok for f in findings), failed=len(bad), review=len(look), redo={k: sorted(v) for k, v in redo.items()}, findings=[f.dict() for f in findings]); (folder / f"{name}.json").write_text(json.dumps(r, indent=1)); L = [f"# Quality report: {title}", "", f"{r['passed']} checks passed, {len(bad)} failed, {len(look)} for a person to look at.", ""] + ([f"![contact sheet]({Path(sheet).name})", ""] if sheet else [])
    for t, X in (("Must be fixed", bad), ("Please look at", look)):
        if X:
            L += [f"## {t}", "", "| Shot | Check | What was found | Frames |", "|---|---|---|---|"] + [f"| {f.shot or 'all'} | {f.check} | {f.detail} | {spans(f.frames)} |" for f in X] + [""]
    L += ["## All checks", "", "| Check | Catches | Passed | Failed |", "|---|---|---|---|"]
    for n, (g, w) in CHECKS.items():
        X = [f for f in findings if f.check == n]
        if X:
            L.append(f"| {n} | {w} | {sum(f.ok for f in X)} | {sum(not f.ok for f in X)} |")
    (folder / f"{name}.md").write_text("\n".join(L) + "\n"); return r


def spans(F):
    out = []; F = sorted(set(F))
    for f in F:
        if out and f - out[-1][1] <= 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out[:6]) + (" ..." if len(out) > 6 else "")
