# Salt (Syn Cole Remix) — two-person acro routine

Choreography previs in Blender for a base and a flyer, synced to Ava Max, "Salt (Syn Cole Remix)" (3:11, 129.2 BPM).

- `routine.py` — poses, choreography and timing; `routine.build()` rebuilds the scene and keyframes
- `rig.py` — dancer rigs (skinned bodies on a simple armature)
- `salt_acro_routine.blend` — the built scene
- `count_sheet.md` — moves by 8-count and timestamp
- `render_eevee.py` / `render_preview.py` — headless renders (`blender -b salt_acro_routine.blend -P render_eevee.py [-- start end outprefix]`)

The track itself is not in the repo. Put it at `audio/salt_syn_cole_remix.mp3` before building or rendering.
