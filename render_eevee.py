import bpy, sys
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sc = bpy.context.scene
try:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE"
ee = sc.eevee
for attr, val in (("taa_render_samples", 16), ("use_shadows", True), ("use_raytracing", False)):
    if hasattr(ee, attr):
        setattr(ee, attr, val)
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
if hasattr(sc.render.image_settings, "media_type"):
    sc.render.image_settings.media_type = "VIDEO"
sc.render.image_settings.file_format = "FFMPEG"
sc.render.ffmpeg.format = "MPEG4"
sc.render.ffmpeg.codec = "H264"
sc.render.ffmpeg.audio_codec = "AAC"
sc.render.ffmpeg.audio_bitrate = 192
if argv:
    sc.frame_start, sc.frame_end = int(argv[0]), int(argv[1])
    sc.render.filepath = argv[2]
else:
    sc.render.filepath = "/home/chris/playground/amy_acro/salt_acro_realistic_"
bpy.ops.render.render(animation=True)
