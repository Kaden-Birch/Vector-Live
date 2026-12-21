LOCAL 3D MODEL SLOT
With a ship detected, tap 3D Setup on Vehicle Status. Place your own model
in this folder using the exact .glb filename shown. Vector looks for the
internal class name first and uses the display name if class is unavailable.
Only letters, digits, hyphens and underscores are retained. Other characters
become underscores. Replacing a model triggers a reload. For testing, name
a model DEMO_KESTREL.glb and choose the 3D four-face replay.

Use a self-contained binary glTF 2.0 file, Y up, nose along negative Z.
Use Rotate to correct front direction. Keep models low-poly, under 32 MB,
with fewer than four million total accessor elements. No mandatory extensions,
mesh compression, external buffers, bones or animation tracks. Materials and
textures are replaced with instrument colours. Only use trusted models you
have permission to use. A proxy remains available for missing or invalid files.

Optional part names for authored models
  vector_engine*   Mesh for luminous exhaust.
  vector_vtol*     Node with local X pivot. Rotates +90 degrees on deployment.
  vector_gear*     Node with local Y pivot. Scales from retracted to extended.
Do not nest more than one pivot with the same prefix. Geometry centres and
fits automatically. Only original procedural examples are included.
