"""Invents new, original characters for a song and writes them to library/characters, where every film can use them again.

Hair, clothes and body shapes come from recipes that already work on this rig; colours, combination, proportions and name are
new. A character that would look like somebody who exists is thrown away and drawn again.

    sheet = invent(seed=3, theme="ocean")          # a dictionary, nothing is written
    name = enroll(sheet)                            # library/characters/<name>.json"""
import colorsys
import json
import numpy as np
from ..core.config import ROOT

NAMES = dict(girl="Nela Tami Runa Isla Mina Yara Dara Liv Suri Pia Noor Alma Wren Zoya Cleo Hana Ines Kiki Lumi Maya".split(), boy="Milo Taro Nilo Emre Jona Omar Finn Dev Luca Kofi Arlo Remy Zane Pavel Idris Koa Beni Rafi Theo Juno".split(),
             woman="Vera Leila Marta Ada Priya Joan Thandi Mei".split(), man="Hugo Tariq Bruno Kwame Anil Pablo Emil Jin".split())
# skin, blush, lips
SKINS = [("#ffd3b4", "#ff8070", "#dd7468"), ("#fcc8a0", "#f97d68", "#d96f62"), ("#efbd92", "#ef7a5e", "#cf6a5a"), ("#e3a473", "#ea6c58", "#c9604f"), ("#d1935f", "#e06a50", "#bd5a4a"), ("#b87a4c", "#d2583f", "#b9544a"), ("#9a6238", "#cf553f", "#b04c40"), ("#7d4c2f", "#bd4d3b", "#a8443c"), ("#64391f", "#aa4434", "#98403a")]
# hair, tips, scalp, brows, lashes; which skins (first and last number) it is natural on
HAIRS = [("#1c1412", "#4e3a32", "#130d0b", "#17100d", "#0f0a08", 0, 8), ("#2e1b12", "#6e4a34", "#20130c", "#20140e", "#160d09", 0, 8), ("#4f2d1a", "#a56f42", "#3a2012", "#3f2516", "#23140c", 0, 6), ("#7a4526", "#c98a52", "#5a321a", "#6a3d22", "#3a2012", 0, 4), ("#a8602c", "#eaa860", "#7f4720", "#8f5226", "#4a2a14", 0, 3), ("#d9a24a", "#fbdc98", "#b98436", "#b07c36", "#6a4520", 0, 2), ("#c2491a", "#ffa04c", "#9a3710", "#b04a18", "#4a1c0a", 0, 2)]
EYES = [("#3a2010", "#8a5626", 0, 8), ("#5a3214", "#c07f3a", 0, 6), ("#1f4d3a", "#6fbf8f", 0, 5), ("#1b5b86", "#7cc6ee", 0, 3), ("#3a5f2a", "#9ccf62", 0, 4), ("#4a3a78", "#a99ae0", 0, 3), ("#6a4a12", "#dcae4a", 0, 6)]
# main colour, second colour, accent: bright, friendly, never two alike
PALETTES = [("#ff6f91", "#3b5ba8", "#ffd23f"), ("#18b3a4", "#ff7a4d", "#fff3b0"), ("#ffb52e", "#3f6fd8", "#ffffff"), ("#7d6be0", "#ffcf5a", "#ffffff"), ("#58b947", "#8a4fd0", "#fff3b0"), ("#ff8a5c", "#2f7f8f", "#fff1d6"), ("#4fa8f0", "#ff5a6a", "#ffe066"), ("#e8503a", "#2f5a8a", "#ffe9a8"), ("#ff9ecb", "#5a6fd0", "#ffffff"), ("#9bd14a", "#e2562c", "#ffffff"), ("#37c0d8", "#f2588a", "#fff3b0"), ("#c77dba", "#2fa08a", "#ffe066")]
HAIRSTYLES = dict(girl=[dict(style="puffs"), dict(style="bob"), dict(style="bob", length=-.60, wave=.02, back=.10), dict(style="bun"), dict(style="braids", fringe=True), dict(style="curls")], boy=[dict(style="curls"), dict(style="bowl"), dict(style="side_part"), dict(style="curls", volume=.8)],
                  woman=[dict(style="bob", length=-.60, wave=.02, back=.10, part=.35, fringe=False, line="high"), dict(style="bun", fringe=False, size=.110), dict(style="curls")], man=[dict(style="side_part"), dict(style="curls", volume=.7)])
BODIES = dict(child=[{}, dict(height=1.40), dict(height=1.52), dict(height=1.34)], toddler=[dict(height=1.14, torso=[.9, 1.34], arm=[.88, 2.0], leg=[.8, 1.9], hand=[1.2, 1.7], foot=[1.05, 1.25])], woman=[dict(height=1.86, torso=[.92, 1.08]), dict(height=1.78, torso=[.96, 1.16])], man=[dict(height=1.95), dict(height=1.88)])
FRECKLES = [[s * a, e] for s in (1, -1) for a, e in ((.46, -.385), (.56, -.360), (.66, -.375), (.51, -.440), (.62, -.445))]


def _outfits(who, p, theme):
    a, b, c = p; tee = lambda **k: dict(style="tee", top=a, bottom=b, trim=c, shoe=c if c != "#ffffff" else a, shoe_trim=b, denim=False, **k)
    if who in ("woman", "man"):
        return [dict(style="cardigan", top=a, under="#ffffff", bottom=b, trim=c)] + ([dict(style="hoodie", top=a, bottom=b, lining="#fff1d6", shoe="#ffffff", shoe_trim=a)] if who == "man" else [])
    L = dict(bedtime=[dict(style="pyjamas", top=a, trim="#ffffff", motif="stars", second="#fff3b0")], rain=[dict(style="raincoat", top=a, trim=c, boot=b, under=b)], winter=[dict(style="hoodie", top=a, bottom=b, lining="#ffffff", shoe=c, shoe_trim="#ffffff")]).get(theme)
    return L or [tee(motif="star", motif_col=c), tee(motif=None, stripes="#ffffff"), tee(motif="heart", motif_col=c, bottoms="trousers"), dict(style="hoodie", top=a, bottom=b, lining="#fff1d6", shoe=c, shoe_trim=b)] + ([dict(style="dress", top=a, motif=m, second="#ffffff", sash=c if c != "#ffffff" else b, shoe=b, shoe_trim="#ffffff") for m in ("dots", "stars")] if who == "girl" else [])


def _rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def _tone(c, k):
    """A little lighter (k > 0) or darker, same hue."""
    h, l, s = colorsys.rgb_to_hls(*_rgb(c)); return "#%02x%02x%02x" % tuple(int(round(255 * q)) for q in colorsys.hls_to_rgb(h, float(np.clip(l + k, .04, .96)), s))


def likeness(a, b):
    """0: nothing in common, 1: the same person. Hairstyle and hair colour count most, then skin, clothes and size."""
    d = lambda x, y: 1 - min(float(np.linalg.norm(_rgb(x) - _rgb(y))) / .55, 1) if all(isinstance(q, str) and q.startswith("#") for q in (x, y)) else 0.
    h, k = (q["hair"] if isinstance(q.get("hair"), dict) else {} for q in (a, b)); o, p = (q["outfit"] if isinstance(q.get("outfit"), dict) else {} for q in (a, b)); same = float(h.get("style") == k.get("style") and bool(h.get("style")))
    return .30 * same + .25 * d(h.get("color"), k.get("color")) + .20 * d(a.get("skin"), b.get("skin")) + .10 * float(o.get("style") == p.get("style") and bool(o.get("style"))) + .15 * d(o.get("top"), p.get("top"))


def everybody():
    """The sheets of all characters written as files, for comparison."""
    from ..core.library import files, read
    return {n: read(p) for n, p in files("characters").items()}


def _mix(key, old, new):
    """A wish on top of what was invented. Another hairstyle keeps the colours, another outfit starts afresh: every style has its own options."""
    if not isinstance(new, dict) or not isinstance(old, dict):
        return new
    if new.get("style", old.get("style")) == old.get("style"):
        return {**old, **new}
    return {**{k: old[k] for k in ("color", "tip", "cap") if k in old}, **new} if key == "hair" else {**({"top": old["top"]} if "top" in old else {}), **new}


def invent(seed=0, theme=None, who=None, age="child", name=None, about=None, limit=.72, **changes):
    """A new character as a dictionary. who: girl, boy, woman or man (left out: chance). age: child or toddler. changes overrule single entries, e.g. skin="#b87a4c", hair={"style": "puffs"}."""
    rg = np.random.RandomState((seed * 7919 + 17) % 2 ** 31); who = who or ("girl", "boy")[rg.randint(2)]; old = everybody(); taken = set(old) | {"mimi", "leo", "joe"}; best = None
    if who not in NAMES:
        raise ValueError(f"unknown kind of person '{who}'. Known: {', '.join(NAMES)}")
    grown = who in ("woman", "man"); one = lambda L: L[rg.randint(len(L))]
    for _ in range(60):
        k = rg.randint(len(SKINS)); skin, blush, lips = SKINS[k]; H = one([h for h in HAIRS if h[5] <= k <= h[6]]); E = one([e for e in EYES if e[2] <= k <= e[3]]); P = one(PALETTES); hair = {**one(HAIRSTYLES[who]), "color": H[0], "tip": H[1], "cap": H[2]}
        hair.update({"puffs": dict(ties=P[2] if P[2] != "#ffffff" else P[0]), "braids": dict(ties=P[1]), "bun": dict(tie=P[0])}.get(hair["style"], {})); body = dict(one(BODIES[who if grown else age])); wear = []
        if not grown and rg.rand() < .30:
            wear = [dict(item="glasses", color=P[1])] if rg.rand() < .5 or who == "boy" or hair["style"] in ("braids", "puffs") else [dict(item="clip", color=P[2], shape="flower")]
        s = dict(based_on="joe" if grown else dict(girl="mimi", boy="leo")[who], skin=skin, blush=blush, lips=lips, eye=dict(iris=E[0], iris2=E[1]), brow=dict(color=H[3]), lash=dict(color=H[4]), hair=hair, outfit=one(_outfits(who, P, theme)), freckles=FRECKLES if not grown and k < 2 and rg.rand() < .5 else [])
        if who == "woman":
            s.update(body_mix={"body/female-young": .72, "body/female-child": .28}, lip_amount=.7, lash=dict(color=H[4], len=.020, wing=.42), brow=dict(color=H[3], th=.0088, arch=.055), face=dict(nose_button=.080, mouth_w=.205))
        elif not grown:
            s["face"] = dict(nose_button=round(float(rg.uniform(.084, .096)), 3))
        if age == "toddler" and not grown:
            s["body_mix"] = {"body/female-baby": .85, "body/male-child": .15}; s["outfit"] = dict(style="sleepsuit", top=P[0], trim="#fff1d6"); wear = []
        body and s.update(body=body); wear and s.update(wear=wear); s.update({q: _mix(q, s.get(q), v) for q, v in changes.items()}); close = max([likeness(s, q) for q in old.values()] + [0.])
        if best is None or close < best[0]:
            best = (close, s)
        if close < limit:
            break
    s = best[1]; free = [n for n in NAMES[who] if n.lower() not in taken] or [f"{n}{i}" for i in range(2, 9) for n in NAMES[who] if f"{n}{i}".lower() not in taken]; s["name"] = name or free[rg.randint(len(free))]; s["age"] = "adult" if grown else age; s["invented"] = True
    s["about"] = about or f"{dict(girl='Girl', boy='Boy', woman='Woman', man='Man')[who]} with {s['hair']['style'].replace('_', ' ')} hair and a {s['outfit']['style']}" + (f", made for a song about {theme}." if theme else "."); return s


def problems(s):
    """What is wrong with a character sheet, in plain words. An empty list: it can be built."""
    from ..characters.outfits import OUTFITS
    from ..characters.styles import STYLES, WEAR
    out = [f"'{k}' is missing" for k in ("name", "based_on") if not s.get(k)]; h, o = s.get("hair"), s.get("outfit"); out += [f"unknown hairstyle '{h.get('style')}'. Known: {', '.join(STYLES)}"] if isinstance(h, dict) and h.get("style") not in STYLES else []; out += [f"unknown outfit '{o.get('style')}'. Known: {', '.join(OUTFITS)}"] if isinstance(o, dict) and o.get("style") not in OUTFITS else []
    out += [f"unknown accessory '{w.get('item') if isinstance(w, dict) else w}'. Known: {', '.join(WEAR)}" for w in s.get("wear", []) if (w.get("item") if isinstance(w, dict) else w) not in WEAR]; return out + [f"the name '{s.get('name')}' may only hold letters and digits" for _ in [0] if not str(s.get("name", "")).isalnum()]


def enroll(sheet, folder=None):
    """Writes a character to the library and makes it known to the running program. Never replaces an existing one. Returns its name."""
    from ..planning import treatment
    from .library import CAST
    bad = problems(sheet); n = str(sheet.get("name", "")).lower(); d = folder or ROOT / "library" / "characters"; p = d / f"{n}.json"
    if bad:
        raise ValueError("; ".join(bad))
    if p.exists() or n in CAST:
        raise ValueError(f"a character called '{n}' exists already")
    p.write_text(json.dumps(sheet, indent=1) + "\n"); CAST[n] = "file"; treatment.meet_new(n, sheet); return n
