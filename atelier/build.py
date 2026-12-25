#!/usr/bin/env python3
"""Render specimens. Needs Python 3.13 with: pip install bpy==5.3.1 OpenEXR numpy scipy pillow

  build.py butterfly-pea                      both views, final size
  build.py butterfly-pea --draft              quick look (preview png only matters)
  build.py butterfly-pea --view section
Each specimens/<id>.py defines whole() and section(). Both return (meshes, frame)
with the SAME frame, so the two views register when the knife wipes between them.
"""
import argparse, importlib.util, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import atelier
a = argparse.ArgumentParser(); a.add_argument('id'); a.add_argument('--view', choices=['whole', 'section']); a.add_argument('--draft', action='store_true'); a.add_argument('--size', type=int); a.add_argument('--samples', type=int); o = a.parse_args()
s = importlib.util.spec_from_file_location('spec', os.path.join(H, 'specimens', o.id.replace('-', '_') + '.py')); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
for v in [o.view] if o.view else ['whole', 'section']:
    r = getattr(m, v)(); meshes, frame = r[0], r[1]
    atelier.render(meshes, os.path.join(atelier.OUT, f'{o.id}-{v}'), frame, size=o.size or (460 if o.draft else 1000), samples=o.samples or (10 if o.draft else 24), view_tilt=getattr(m, 'TILT', 0))
