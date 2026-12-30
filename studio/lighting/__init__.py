"""Light presets and colour management. Characters get their own soft key and rim, so they stand out from any set."""
import bpy
import numpy as np
from mathutils import Matrix
from ..core.geo import link
from ..core.mathx import frame, hex_rgb, pi, unit

# sky: top, horizon, below, strength; sun: elevation, azimuth (0 = from behind the camera, + = from the right), energy, colour, softness; key/rim/fill: watts on the characters
PRESETS = dict(
    morning=dict(sky=("#2f93f5", "#c4e8ff", "#e6d3b8", .80), sun=(42, -36, 3.3, "#fff0d6", 5.), key=58, rim=70, fill=40, exposure=.12, key_col="#fff1e2", fill_col="#fff4ea"),
    noon=dict(sky=("#1f84f2", "#b8e4ff", "#e6d3b8", .90), sun=(56, -25, 3.5, "#fff6e6", 5.), key=60, rim=60, fill=44, exposure=.12, key_col="#fff4e8", fill_col="#fff6ee"),
    golden=dict(lawn=0.34, sky=("#5fa8f0", "#ffdcae", "#e2c49a", .95), sun=(30, -48, 4.0, "#ffd6a0", 4.), key=56, rim=95, fill=38, exposure=.24, rim_col="#ffc98a"),
    sunset=dict(lawn=0.34, sky=("#8a86e0", "#ffc59c", "#d9b3a8", 1.15), sun=(17, 128, 4.2, "#ffb37a", 4.), key=74, rim=95, fill=40, exposure=.46, rim_col="#ffb98a", clouds=(.5, "#ffc4b0"), windows=1.6),
    overcast=dict(lawn=0.4, sky=("#b7cbdb", "#e3edf3", "#cfc6b8", 1.05), sun=(55, -30, 1.1, "#f2f6ff", 25.), key=24, rim=34, fill=8, exposure=.1),
    night=dict(lawn=0.05, sky=("#101c4a", "#34519a", "#1c2c3c", .55), sun=(42, 40, 1.05, "#a9c4ff", 4.), key=36, rim=64, fill=11, exposure=.35, rim_col="#a9c8ff", key_col="#dfe9ff", lamps=60, stars=True, clouds=(.05, "#8fa6e6"), windows=2.4),
    dream=dict(lawn=0.34, sky=("#7a6fe0", "#ffc4e8", "#b7e8d0", .85), sun=(40, -45, 2.6, "#ffe2f0", 6.), key=30, rim=85, fill=12, exposure=.05, rim_col="#d9c4ff"),
    indoor_day=dict(sky=("#5aaef5", "#e3f3fd", "#cfe0c0", .95), sun=(34, 158, 3.4, "#fff0d2", 2.5), key=60, rim=42, fill=26, exposure=.12, ceiling=130),
    indoor_night=dict(lawn=0.04, sky=("#0d1740", "#2c4488", "#1c2c3c", .35), sun=(36, 160, .7, "#a9c4ff", 3.), key=46, rim=38, fill=15, exposure=.25, ceiling=18, ceiling_col="#8fa8e8", lamps=26, stars=True, clouds=(.05, "#8fa6e6"), windows=2.4),
    lantern=dict(lawn=.34, sky=("#4456c8", "#b9a4f4", "#a08fd0", .95), sun=(20, 160, 2.2, "#ffb48c", 3.), key=76, rim=92, fill=46, exposure=.42, key_col="#f8f6ff", fill_col="#f4f2ff", rim_col="#ffd9a8", lamps=24, ceiling=95, ceiling_col="#fff0de", clouds=(.5, "#e8c4f0")),
    studio=dict(sky=("#cfe6f5", "#ffffff", "#ffffff", .55), sun=(50, -35, 1.6, "#fff4e4", 12.), key=70, rim=90, fill=22, exposure=.0, ceiling=120))


def world(sky, sun_dir=None, stars=False):
    top, hor, low, k = sky; w = bpy.data.worlds.new("Sky"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); tc = N("ShaderNodeTexCoord"); sx = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sx.inputs[0]); mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; L(sx.outputs[2], mr.inputs[0]); r = N("ShaderNodeValToRGB"); L(mr.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = .485; e[0].color = (*hex_rgb(low), 1); e[1].position = .92; e[1].color = (*hex_rgb(top), 1); q = r.color_ramp.elements.new(.505); q.color = (*hex_rgb(hor), 1); m = r.color_ramp.elements.new(.66); m.color = (*(hex_rgb(hor) * .45 + hex_rgb(top) * .55), 1); out = r.outputs[0]
    if stars:
        v = N("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 130.; L(tc.outputs["Generated"], v.inputs["Vector"]); s = N("ShaderNodeMapRange"); s.inputs[1].default_value = .045; s.inputs[2].default_value = .015; L(v.outputs[0], s.inputs[0]); up = N("ShaderNodeMath"); up.operation = "MULTIPLY"; L(s.outputs[0], up.inputs[0]); g = N("ShaderNodeMapRange"); g.inputs[1].default_value = .02; g.inputs[2].default_value = .25; L(sx.outputs[2], g.inputs[0]); L(g.outputs[0], up.inputs[1]); mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(up.outputs[0], mx.inputs[0]); L(out, mx.inputs[6]); mx.inputs[7].default_value = (4, 4, 3.4, 1); out = mx.outputs[2]
    lp = N("ShaderNodeLightPath"); st = N("ShaderNodeMapRange"); st.inputs[3].default_value = k; st.inputs[4].default_value = max(k, 1.) if k > .6 else k * 1.15; L(lp.outputs["Is Camera Ray"], st.inputs[0]); L(st.outputs[0], bg.inputs[1]); L(out, bg.inputs[0]); return w   # the visible sky may be a little brighter than the light it gives


def area(name, at, target, watts, size, col, link_to=None, shadow=True):
    d = bpy.data.lights.new(name, "AREA"); d.energy, d.size, d.color, d.use_shadow = watts, size, hex_rgb(col), shadow; o = link(bpy.data.objects.new(name, d)); aim(o, at, target)
    if link_to is not None:
        o.light_linking.receiver_collection = link_to
    o.visible_camera = False; o.visible_glossy = name != "Fill"; return o


def aim(o, at, target): at = np.asarray(at, float); o.matrix_world = Matrix(frame(at, at - np.asarray(target, float), (1, 0, 0)).tolist())


class Rig:
    """Lights for one shot. follow() keeps the character lights on the people while they move."""

    def __init__(self, preset="morning", set_=None, cast=None, focus=(0, 0, .9), cam_yaw=0., **over):
        if preset not in PRESETS:
            raise KeyError(f"unknown light '{preset}'. Known: {', '.join(PRESETS)}")
        p = self.p = {**PRESETS[preset], **over}; el, az, e, col, soft = p["sun"]; a, b = np.radians(az), np.radians(el); d = np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)]); world(p["sky"], d, p.get("stars", False)); l = bpy.data.lights.new("Sun", "SUN"); l.energy, l.color, l.angle = e, hex_rgb(col), np.radians(soft); s = self.sun = link(bpy.data.objects.new("Sun", l)); aim(s, d * 20, (0, 0, 0)); self.cam_yaw = np.radians(cam_yaw); self.lights = []; coll = None
        if cast:                                      # only the characters receive the extra light
            coll = bpy.data.collections.new("CastLight")
            for o in cast:
                coll.objects.link(o)
        for n, w, off, size, c in (("Key", p["key"], (-1.7, -2.6, 1.5), 1.6, p.get("key_col", "#ffe8d2")), ("Rim", p["rim"], (1.6, 2.3, 1.7), 1.1, p.get("rim_col", "#fff6e6")), ("Rim2", p["rim"] * .45, (-1.9, 2.1, 1.3), 1., p.get("rim_col", "#fff6e6")), ("Fill", p["fill"], (2.4, -2.2, .4), 2.2, p.get("fill_col", "#fff1e2"))):
            if w:
                self.lights.append((area(n, (0, 0, 3), (0, 0, 0), w, size, c, coll, n != "Fill"), np.array(off)))
        self.follow(focus)
        for m in bpy.data.materials:                  # clouds take the colour of the sky, windows light up in the evening
            k = m.name.removeprefix("M_").split(".")[0]; q = p.get("clouds") if k == "cloud" else (p["windows"], None) if k == "window" and p.get("windows") else None; n = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if q and m.node_tree else None
            if n:
                n.inputs["Emission Strength"].default_value = q[0]
                if q[1]:
                    for l in list(n.inputs["Emission Color"].links):
                        m.node_tree.links.remove(l)
                    n.inputs["Emission Color"].default_value = (*hex_rgb(q[1]), 1.)
        for m in bpy.data.materials:                  # a soft bright lawn: grass and leaves carry a little light of their own, less in the evening
            k = m.name.removeprefix("M_").split(".")[0]; n = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if k in ("grass", "leaf") and m.node_tree else None
            if n:
                n.inputs["Emission Strength"].default_value = p.get("lawn", .48) * (1. if k == "grass" else .36)
        if p.get("ceiling") and set_ is not None and set_.indoor:
            area("Ceiling", (0, .4, 3.0), (0, 1.2, 0), p["ceiling"], 4.2, p.get("ceiling_col", "#fff6e8"))
        for q in (set_.lamps if set_ is not None and p.get("lamps") else []):
            k = bpy.data.lights.new("Lamp", "POINT"); k.energy, k.color, k.shadow_soft_size = p["lamps"], hex_rgb("#ffd08a"), .16; o = link(bpy.data.objects.new("Lamp", k)); o.location = q
        v = bpy.context.scene.view_settings; v.view_transform = "Khronos PBR Neutral"; v.exposure = p["exposure"]; v.gamma = 1.

    def follow(self, focus, width=1.):
        f = np.asarray(focus, float); c, s = np.cos(self.cam_yaw), np.sin(self.cam_yaw)
        for o, off in self.lights:
            w = 1 + .35 * max(width - 1, 0); k = off * w; aim(o, f + np.array([c * k[0] - s * k[1], s * k[0] + c * k[1], k[2]]), f)
            o.data["base"] = o.data.get("base", o.data.energy); o.data.energy = o.data["base"] * w * w        # further away for a wider group, equally bright

