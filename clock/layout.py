"""Raster conventions shared with the editor. Sizes are positive panel pixels."""
import json
import math
from pathlib import Path

RULES=json.loads((Path(__file__).resolve().parents[1]/'assets/layout.json').read_text())
EPSILON=RULES['epsilon']


def image_box(sw,sh,width,height,fit):
    dw,dh=width,height
    if fit!='stretch':
        scale=(max if fit=='cover' else min)(width/sw,height/sh)
        dw=max(1,math.floor(sw*scale+.5));dh=max(1,math.floor(sh*scale+.5))
    return dw,dh,(width-dw)//2,(height-dh)//2,min(width,dw),min(height,dh)
