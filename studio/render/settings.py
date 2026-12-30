"""Quality presets and device choice. One place decides how a frame is rendered."""
import bpy

# samples, bounces (total, diffuse, glossy, transmission), adaptive threshold, motion blur, strand density, set detail
# final was chosen by measurement: at 1080p, 4 samples plus denoising differ from a 48-sample reference by 2.6 levels of 255 on average
# (8 samples: 2.1), with no more frame-to-frame unrest, at half the time. premium adds samples and motion blur for a graphics card.
PRESETS = dict(
    preview=dict(spp=6, bounces=(3, 1, 1, 2), adaptive=.10, blur=False, detail=.35, scale=.334),
    draft=dict(spp=6, bounces=(4, 2, 2, 3), adaptive=.05, blur=False, detail=.7, scale=.5),
    final=dict(spp=4, bounces=(6, 3, 2, 4), adaptive=.02, blur=False, detail=1., scale=1.),
    premium=dict(spp=24, bounces=(8, 4, 3, 6), adaptive=.015, blur=True, detail=1.2, scale=1.))


def devices():
    """GPU back-ends available on this computer, best first. Empty list means processor rendering."""
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return []
    out = []
    for k in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            p.compute_device_type = k; p.get_devices(); d = [x.name for x in p.devices if x.type == k]
        except (TypeError, AttributeError, RuntimeError):
            continue
        if d:
            out.append((k, d))
    return out


def use_device(kind="auto"):
    """'auto' takes a graphics card if there is one; 'cpu' forces the processor. Returns what is used."""
    sc = bpy.context.scene; found = [] if kind == "cpu" else devices(); found = [f for f in found if kind == "auto" or f[0] == kind.upper()]
    if not found:
        sc.cycles.device = "CPU"
        if kind not in ("auto", "cpu"):
            raise RuntimeError(f"no {kind} graphics card found")
        return "CPU"
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = found[0][0]; p.get_devices()
    for d in p.devices:
        d.use = d.type == found[0][0]
    sc.cycles.device = "GPU"; return found[0][0]


def setup(preset="final", width=1920, height=1080, fps=30, threads=0, device="auto", seed=1, **over):
    """Configure the current scene. over: any key of the preset."""
    q = {**PRESETS[preset], **over}; sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; dev = use_device(device); r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = int(round(width * q["scale"] / 2) * 2), int(round(height * q["scale"] / 2) * 2), 100; r.fps = fps
    r.threads_mode = "FIXED" if threads else "AUTO"; r.threads = threads or r.threads; c.samples = q["spp"]; c.use_adaptive_sampling = True; c.adaptive_threshold = q["adaptive"]; c.adaptive_min_samples = min(8, q["spp"]); b = q["bounces"]; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = b; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.; c.sample_clamp_direct = 0.; c.blur_glossy = 1.; c.seed = seed; c.use_animated_seed = False
    c.use_light_tree = True; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST" if preset in ("preview", "draft") else "ACCURATE"; r.use_persistent_data = True; r.use_motion_blur = bool(q["blur"]); r.motion_blur_shutter = .45; r.film_transparent = False; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 20
    return dict(device=dev, width=r.resolution_x, height=r.resolution_y, spp=q["spp"], detail=q["detail"], blur=q["blur"], preset=preset, fps=fps)
