"""Studio materials. Colour comes from the 'Col' attribute so one material serves many objects."""
import bpy
from .mathx import SWAP, hex_rgb

CACHE = {}


class Nodes:
    """Tiny helper to write shader graphs as expressions."""

    def __init__(self, name):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); self.mat = bpy.data.materials.new(name); self.mat.use_nodes = True
        self.nt = self.mat.node_tree; self.bsdf = self.nt.nodes["Principled BSDF"]; self.i = self.bsdf.inputs

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = (*hex_rgb(v), 1)
        else:
            sock.default_value = v

    def set(self, **k):
        for n, v in k.items():
            self.put(self.i[n.replace("_", " ")], v)
        return self

    def node(self, kind, out=0, props=None, **k):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for a, v in (props or {}).items():
            setattr(n, a, v)
        for a, v in k.items():
            self.put(n.inputs[int(a[1:])] if a[0] == "_" else n.inputs[a.replace("_", " ")], v)
        return n if out is None else n.outputs[out]

    def math(self, op, a, b=0., c=0., clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self.nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; self.put(n.inputs[0], f); self.put(n.inputs[6], a); self.put(n.inputs[7], b); return n.outputs[2]

    def ramp(self, f, stops, interp="LINEAR"):
        n = self.nt.nodes.new("ShaderNodeValToRGB"); r = n.color_ramp; r.interpolation = interp
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p; e.color = (*hex_rgb(c), 1)
        self.put(n.inputs[0], f); return n.outputs[0]

    def attr(self, name, out="Color"):
        n = self.nt.nodes.new("ShaderNodeAttribute"); n.attribute_name = name; return n.outputs[out]

    def rest(self):
        """Rest-pose coordinates, so surface detail sticks to deforming characters."""
        return self.attr("rest", "Vector")

    def bump(self, h, strength=.2, dist=.01, normal=None):
        return self.node("Bump", Strength=strength, Distance=dist, Height=h, **({"Normal": normal} if normal is not None else {}))

    def folds(self, strength=1., dist=.013, dark=.20):
        """Soft wrinkles around elbows, knees and waist, where a garment has the attribute 'fold' (characters/folds.py); smooth everywhere else. Returns (normal, brightness)."""
        s, _, d = self.node("SeparateXYZ", None, _0=self.attr("fold", "Vector")).outputs; x, y, z = self.node("SeparateXYZ", None, _0=self.rest()).outputs
        co = self.node("CombineXYZ", _0=self.math("MULTIPLY", s, 40.), _1=self.math("MULTIPLY", x, 9.), _2=self.math("MULTIPLY_ADD", y, 9., self.math("MULTIPLY", z, 2.))); n = self.node("TexNoise", Vector=co, Scale=1., Detail=.4, Roughness=.35)
        crease = self.math("POWER", self.math("SUBTRACT", 1., self.math("MULTIPLY", self.math("ABSOLUTE", self.math("SUBTRACT", n, .5)), 5.), clamp=True), 1.7); h = self.math("MULTIPLY", crease, d)
        return self.bump(self.math("SUBTRACT", 1., h), strength, dist), self.math("MULTIPLY_ADD", h, -dark, 1.)


def material(kind="cloth", **opt):
    key = (kind, tuple(sorted((k, str(v)) for k, v in opt.items())), tuple(sorted(SWAP.items())))
    if key in CACHE:
        try:
            CACHE[key].name; return CACHE[key]
        except ReferenceError:
            CACHE.clear()
    m = Nodes("M_" + kind); col = m.attr("Col"); BUILD.get(kind, simple)(m, col, kind, **opt); CACHE[key] = m.mat; return m.mat


SIMPLE = dict(plastic=(.32, .5, .25), matte=(.92, .1, 0), gloss=(.14, .5, .7), metal=(.24, .5, 0), wood=(.62, .3, 0), leather=(.42, .4, .15), rubber=(.30, .5, .35), paint=(.40, .45, .15))


def simple(m, col, kind):
    r, s, c = SIMPLE[kind]; m.set(Base_Color=col, Roughness=r, Specular_IOR_Level=s, Coat_Weight=c, Coat_Roughness=.08, Metallic=1. if kind == "metal" else 0.)
    if kind == "rubber":
        m.set(Normal=m.folds(.6)[0])


def skin(m, col, kind, sss=.22, rough=.46, spots=(), spot_color="#c9774a", spot_size=.0062):
    co = m.rest(); near = None
    for k, p in enumerate(spots):                # freckles: soft dots at fixed places on the skin
        d = m.node("VectorMath", 1, props={"operation": "DISTANCE"}, _0=co, _1=tuple(float(q) for q in p)); d = m.math("DIVIDE", d, 1 + .28 * ((k * 7) % 5 - 2) / 2); near = d if near is None else m.math("MINIMUM", near, d)
    if near is not None:
        col = m.mix(m.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=near, _1=spot_size, _2=spot_size * .45, _4=.55), col, spot_color)
    n = m.node("TexNoise", Vector=co, Scale=9., Detail=2.); mott = m.math("MULTIPLY_ADD", n, .16, .92)
    c = m.mix(1., col, m.node("CombineColor", _0=mott, _1=m.math("MULTIPLY_ADD", n, .22, .89), _2=m.math("MULTIPLY_ADD", n, .22, .89)), "MULTIPLY")
    m.set(Base_Color=c, Roughness=rough, Specular_IOR_Level=.38, Sheen_Weight=.10, Sheen_Roughness=.45, Subsurface_Weight=sss, Subsurface_Scale=.022)
    m.i["Subsurface Radius"].default_value = (1., .36, .20)
    pores = m.node("TexNoise", Vector=co, Scale=210., Detail=1.); m.set(Normal=m.bump(pores, .055, .004))


def eye(m, col, kind, iris="#7a4216", iris2="#c98232", size=.60, pupil=.27, pivot=None):
    """Painted on a unit sphere looking along -Y: pupil, fibres, light catching the lower iris, dark rim, soft white."""
    tc = m.node("TexCoord", 3); xyz = m.node("SeparateXYZ", None, _0=tc); x, y, z = xyz.outputs
    rho = m.math("ARCCOSINE", m.math("MULTIPLY", y, -1.)); q = m.math("DIVIDE", rho, size)
    rad = m.math("SQRT", m.math("ADD", m.math("MULTIPLY", x, x), m.math("MULTIPLY_ADD", z, z, 1e-5))); cx = m.math("DIVIDE", x, rad); cz = m.math("DIVIDE", z, rad)
    fib = m.node("TexNoise", Vector=m.node("CombineXYZ", _0=m.math("MULTIPLY", cx, 9.), _1=m.math("MULTIPLY", cz, 9.), _2=m.math("MULTIPLY", q, 1.2)), Scale=1.6, Detail=2.)
    down = m.math("MULTIPLY_ADD", cz, -.5, .5, True); glow = m.math("MULTIPLY", m.math("POWER", down, 1.6), m.math("MULTIPLY_ADD", fib, .9, .45, True), clamp=True)
    body = m.mix(glow, iris, iris2); body = m.mix(m.math("MULTIPLY", m.math("SUBTRACT", fib, .55), 1.3, clamp=True), body, iris2)
    p = pupil / size; edge = lambda a, b: m.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=q, _1=a, _2=b)
    c = m.mix(edge(.76, .98), body, "#1a0c07"); c = m.mix(edge(p + .05, p - .03), c, "#050303")
    white = m.mix(edge(1.0, 2.1), "#fdfbf8", "#f3dcd2"); c = m.mix(edge(.965, 1.045), c, white); inside = edge(1.03, .96)
    m.set(Base_Color=c, Roughness=m.math("MULTIPLY_ADD", inside, .25, .30), Specular_IOR_Level=.30, Coat_Weight=1., Coat_Roughness=.015, Coat_IOR=1.45, Emission_Color=c, Emission_Strength=m.math("MULTIPLY_ADD", inside, .10, .08))
    dish = m.math("MULTIPLY", m.math("MULTIPLY", q, q), inside); m.set(Normal=m.bump(m.math("ADD", m.math("MULTIPLY", m.math("MULTIPLY", fib, inside), .10), dish), .35, .10))
    if pivot is not None:                       # catchlights stay fixed to the light side while the eye looks around
        n = m.nt.nodes.new("ShaderNodeTexCoord"); n.object = pivot; pos = n.outputs["Object"]; lit = 0.
        for d, r in (((-.30, -.84, .40), .200), ((.30, -.90, -.36), .100)):
            L = sum(q * q for q in d) ** .5; dist = m.node("VectorMath", 1, props={"operation": "DISTANCE"}, _0=pos, _1=tuple(q / L for q in d)); s = m.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=dist, _1=r, _2=r * .72); lit = m.math("MAXIMUM", s, lit)
        z = m.node("SeparateXYZ", None, _0=pos).outputs[2]; shade = m.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=z, _1=.42, _2=.86, _3=1., _4=.62); c = m.mix(1., c, m.node("CombineColor", _0=shade, _1=shade, _2=shade), "MULTIPLY")
        c = m.mix(lit, c, "#ffffff"); m.set(Base_Color=c, Emission_Color=c, Emission_Strength=m.math("ADD", m.math("MULTIPLY_ADD", inside, .10, .08), m.math("MULTIPLY", lit, .85)))


def hair(m, col, kind, tip="#6a3826", rough=.44):
    """For strand curves: darker roots, warmer tips, a little random variation per strand."""
    h = m.node("HairInfo", None); r = h.outputs["Random"]; t = h.outputs["Intercept"]; c = m.mix(m.math("MULTIPLY", m.math("POWER", t, 1.5), .75), col, tip)
    v = m.math("MULTIPLY_ADD", r, .55, .72); c = m.mix(1., c, m.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY")
    m.set(Base_Color=c, Roughness=rough + .06, Specular_IOR_Level=.34, Specular_Tint=m.mix(.30, c, "#ffe9d2"), Sheen_Weight=.04)   # the shine takes the colour of the hair, otherwise dark hair looks grey


def hairmesh(m, col, kind, rough=.42):
    """For the solid forms under the strands, eyebrows and lashes: fine streaks along the 'uv' attribute."""
    uv = m.attr("uv", "Vector"); s = m.node("TexNoise", Vector=m.node("VectorMath", props={"operation": "MULTIPLY"}, _0=uv, _1=(70., 3., 1.)), Scale=1., Detail=2.)
    v = m.math("MULTIPLY_ADD", s, .8, .55); c = m.mix(1., col, m.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY"); m.set(Base_Color=c, Roughness=rough + .06, Specular_IOR_Level=.36, Specular_Tint=m.mix(.30, c, "#ffe9d2"), Normal=m.bump(s, .5, .006))


def cloth(m, col, kind, weave=520., strength=.16, bands=None, axis="uv", sheen=.35):
    """Woven fabric with soft sheen. bands=[(position, colour)...] draws crisp trims along the 'uv' second coordinate."""
    co = m.rest(); x, y, z = m.node("SeparateXYZ", None, _0=co).outputs; w = lambda a: m.math("SINE", m.math("MULTIPLY", a, weave * 1.0))
    h = m.math("ADD", m.math("MULTIPLY", w(m.math("ADD", x, y)), w(z)), m.math("MULTIPLY", m.node("TexNoise", Vector=co, Scale=60., Detail=2.), 1.5))
    if bands:
        t = m.node("SeparateXYZ", None, _0=m.attr("uv", "Vector")).outputs[1]; col = m.ramp(t, bands, "CONSTANT")
    fade = m.node("TexNoise", Vector=co, Scale=5., Detail=1.); normal, light = m.folds(); v = m.math("MULTIPLY", m.math("MULTIPLY_ADD", fade, .14, .93), light)
    m.set(Base_Color=m.mix(1., col, m.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY"), Roughness=.82, Specular_IOR_Level=.22, Sheen_Weight=sheen, Sheen_Roughness=.4, Normal=m.bump(h, strength, .0016, normal))


def denim(m, col, kind):
    cloth(m, col, kind, weave=430., strength=.34, sheen=.2)


def mouth(m, col, kind):
    m.set(Base_Color=col, Roughness=.32, Specular_IOR_Level=.5, Coat_Weight=.35, Coat_Roughness=.12, Subsurface_Weight=.12, Subsurface_Scale=.02)


def teeth(m, col, kind):
    m.set(Base_Color=col, Roughness=.20, Specular_IOR_Level=.5, Coat_Weight=.5, Coat_Roughness=.06, Emission_Color=col, Emission_Strength=.16)


def glow(m, col, kind, power=1.6):
    m.set(Base_Color=col, Emission_Color=col, Emission_Strength=power, Roughness=.4)


def fur(m, col, kind):
    m.set(Base_Color=col, Roughness=.9, Specular_IOR_Level=.15, Sheen_Weight=.5, Sheen_Roughness=.35)


BUILD = dict(skin=skin, eye=eye, hair=hair, hairmesh=hairmesh, cloth=cloth, denim=denim, mouth=mouth, teeth=teeth, glow=glow, fur=fur)


# ---- environment
def _vary(m, col, amount=.28):
    """A little random brightness per instance."""
    v = m.math("MULTIPLY_ADD", m.node("ObjectInfo", 5), amount, 1 - amount / 2); return m.mix(1., col, m.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY")


def _thin(m, col, k=.5):
    """Let sunlight shine through thin things such as leaves and grass."""
    t = m.node("BsdfTranslucent", Color=col); x = m.nt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = k; m.nt.links.new(m.bsdf.outputs[0], x.inputs[1]); m.nt.links.new(t, x.inputs[2]); m.nt.links.new(x.outputs[0], next(n for n in m.nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])



def _bounce(m, col, k=.72):
    """Grass and leaves look green but throw nearly neutral light on their surroundings, as a film crew would arrange it. Otherwise chins turn olive."""
    return m.mix(m.math("MULTIPLY", m.node("LightPath", 2), k), col, "#b3a184")


def leaf(m, col, kind):
    c = _bounce(m, _vary(m, col)); m.set(Base_Color=c, Roughness=.55, Specular_IOR_Level=.28, Sheen_Weight=.15, Emission_Color=c, Emission_Strength=0.); _thin(m, c, .38)



def paper(m, col, kind):
    """Coloured paper that stays bright against the sky, because light shines through."""
    m.set(Base_Color=col, Roughness=.6, Specular_IOR_Level=.3, Emission_Color=col, Emission_Strength=.45); _thin(m, col, .45)


def grass(m, col, kind): c = _bounce(m, _vary(m, col, .18)); m.set(Base_Color=c, Roughness=.70, Specular_IOR_Level=.12, Emission_Color=c, Emission_Strength=0.); _thin(m, c, .5)   # the light preset sets how much the lawn glows


def ground(m, col, kind, scale=.7, amount=.35, dark="#4f8f2c"):
    co = m.node("TexCoord", 3); n = m.node("TexNoise", Vector=co, Scale=scale, Detail=3.); f = m.node("TexNoise", Vector=co, Scale=38., Detail=2.); k = m.math("MULTIPLY", m.math("SUBTRACT", n, .45), 2.2 * amount, clamp=True)
    m.set(Base_Color=_bounce(m, m.mix(k, col, m.mix(1., col, dark, "MULTIPLY"))), Roughness=.9, Specular_IOR_Level=.12, Normal=m.bump(f, .35, .02))


def cloud(m, col, kind): m.set(Base_Color=m.mix(1., col, "#b4b8c0", "MULTIPLY"), Roughness=1., Specular_IOR_Level=0., Emission_Color=m.mix(1., col, "#f4f8ff", "MULTIPLY"), Emission_Strength=.50)



def window(m, col, kind):
    """Window glass seen from outside. The light presets switch it on in the evening."""
    m.set(Base_Color=col, Roughness=.12, Specular_IOR_Level=.6, Emission_Color="#ffcf7a", Emission_Strength=0.)



def bubble(m, col, kind):
    """Soap bubble: clear in the middle, coloured and shiny at the rim."""
    m.set(Base_Color=col, Roughness=.05, Specular_IOR_Level=1., Coat_Weight=1., Emission_Color=col, Emission_Strength=.35); w = m.node("LayerWeight", 1, Blend=.35); k = m.math("MULTIPLY_ADD", w, .85, .12, True)
    t = m.node("BsdfTransparent"); x = m.nt.nodes.new("ShaderNodeMixShader"); L = m.nt.links.new; L(k, x.inputs[0]); L(t, x.inputs[1]); L(m.bsdf.outputs[0], x.inputs[2]); L(x.outputs[0], next(n for n in m.nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])


def water(m, col, kind):
    co = m.node("TexCoord", 3); n = m.node("TexNoise", Vector=co, Scale=2.6, Detail=2.); m.set(Base_Color=col, Roughness=.06, Specular_IOR_Level=.6, Coat_Weight=.6, Coat_Roughness=.03, Normal=m.bump(n, .22, .05))


def drop(m, col, kind):
    """Water drops: clear, bright and rounded, without the coloured skin of a soap bubble."""
    m.set(Base_Color=col, Roughness=.04, IOR=1.33, Transmission_Weight=.30, Specular_IOR_Level=.8, Coat_Weight=.6, Coat_Roughness=.03, Emission_Color=col, Emission_Strength=.34)


def wet(m, col, kind):
    """Ground after rain: darker, with shining patches between dull ones."""
    n = m.node("TexNoise", Vector=m.node("TexCoord", 3), Scale=.9, Detail=3.); k = m.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=n, _1=.42, _2=.62); m.set(Base_Color=m.mix(m.math("MULTIPLY_ADD", k, .22, .08), col, "#3d4a5a"), Roughness=m.math("MULTIPLY_ADD", k, -.50, .62), Specular_IOR_Level=.5, Coat_Weight=.35, Coat_Roughness=.12)


def planks(m, col, kind, width=.18, axis=0, gap=.05):
    """Wooden boards painted or natural, with grain and dark joints."""
    co = m.node("TexCoord", 3); xyz = m.node("SeparateXYZ", None, _0=co).outputs; u = m.math("DIVIDE", xyz[axis], width); i = m.math("FLOOR", u); fr = m.math("SUBTRACT", u, i); e = m.math("MINIMUM", fr, m.math("SUBTRACT", 1., fr)); line = m.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=e, _1=gap * .3, _2=gap)
    rnd = m.node("TexWhiteNoise", 0, props={"noise_dimensions": "1D"}, W=i); st = [2., 2., 2.]; st[axis] = 22.; g = m.node("TexNoise", Vector=m.node("VectorMath", props={"operation": "MULTIPLY"}, _0=co, _1=tuple(st)), Scale=2.2, Detail=3.)
    v = m.math("MULTIPLY", m.math("MULTIPLY_ADD", rnd, .22, .80), m.math("MULTIPLY_ADD", g, .35, .84)); v = m.math("MULTIPLY", v, m.math("MULTIPLY_ADD", line, .55, .45)); m.set(Base_Color=m.mix(1., col, m.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY"), Roughness=.55, Specular_IOR_Level=.35, Normal=m.bump(m.math("ADD", line, m.math("MULTIPLY", g, .15)), .5, .012))


def pattern(m, col, kind, motif="stars", second="#ffffff", size=.5, dot=.16):
    """Wallpaper: dots, stripes, checks or stars on the 'uv' attribute (metres)."""
    uv = m.node("VectorMath", props={"operation": "SCALE"}, _0=m.attr("uv", "Vector"), Scale=1 / size); xyz = m.node("SeparateXYZ", None, _0=uv).outputs; fx, fy = m.math("SUBTRACT", m.math("FRACT", m.math("MULTIPLY_ADD", m.math("FLOOR", xyz[1]), .5, xyz[0])), .5), m.math("SUBTRACT", m.math("FRACT", xyz[1]), .5)
    if motif == "stripes":
        k = m.math("GREATER_THAN", m.math("FRACT", xyz[0]), .5)
    elif motif == "checks":
        k = m.math("ABSOLUTE", m.math("SUBTRACT", m.math("GREATER_THAN", m.math("FRACT", xyz[0]), .5), m.math("GREATER_THAN", m.math("FRACT", xyz[1]), .5)))
    else:
        r = m.math("SQRT", m.math("ADD", m.math("MULTIPLY", fx, fx), m.math("MULTIPLY", fy, fy)))
        if motif == "stars":
            a = m.math("ARCTAN2", fx, fy); r = m.math("MULTIPLY", r, m.math("MULTIPLY_ADD", m.math("COSINE", m.math("MULTIPLY", a, 5.)), -.32, 1.1))
        k = m.node("MapRange", _0=r, _1=dot * 1.04, _2=dot * .96)
    normal, light = m.folds(); m.set(Base_Color=m.mix(1., m.mix(m.math("MULTIPLY", k, .85), col, second), m.node("CombineColor", _0=light, _1=light, _2=light), "MULTIPLY"), Roughness=.75, Specular_IOR_Level=.2, Normal=normal)


def rug(m, col, kind):
    n = m.node("TexNoise", Vector=m.node("TexCoord", 3), Scale=160., Detail=1.); m.set(Base_Color=col, Roughness=.95, Specular_IOR_Level=.05, Sheen_Weight=.5, Normal=m.bump(n, .6, .02))


BUILD.update(leaf=leaf, grass=grass, ground=ground, cloud=cloud, window=window, bubble=bubble, paper=paper, water=water, wet=wet, drop=drop, planks=planks, pattern=pattern, rug=rug)
