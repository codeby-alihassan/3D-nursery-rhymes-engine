"""Solid letters for titles, classrooms and thumbnails, using Blender's built-in open font."""
import bpy
from ..core.geo import link
from ..core.materials import Nodes, material
from ..core.mathx import hex_rgb


def letters(text, size=.4, depth=.03, col="#ffffff", bevel=.006, kind="plastic", align="CENTER"):
    c = bpy.data.curves.new("text", "FONT"); c.body = text; c.size = size; c.extrude = depth / 2; c.bevel_depth = min(bevel, depth / 3); c.bevel_resolution = 2; c.align_x = align; o = link(bpy.data.objects.new("text", c)); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); import numpy as np; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)[:, [0, 2, 1]] * (1, -1, 1); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile(np.r_[hex_rgb(col), 1], n).astype(np.float32)); me.materials.clear(); me.materials.append(material(kind)); me.update(); return link(bpy.data.objects.new("letters", me))
