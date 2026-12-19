"""Synthetic local logo fixtures; no real teams or external image requests."""
import hashlib
import json
import time
from pathlib import Path
from PIL import Image,ImageDraw


def seed_logos(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);index={}
    for league in ('nfl','ncaaf','nba','nhl','mlb'):
        for ident in ('1','5','23','3','4','59'):
            image=Image.new('RGBA',(128,128));draw=ImageDraw.Draw(image)
            draw.rectangle((16,16,111,111),fill=(40*int(ident)%200+40,180,50,255));draw.rectangle((48,0,79,127),fill=(255,80,120,180));draw.rectangle((0,48,127,79),fill=(40,100,255,255))
            key=league+'_'+ident;path=root/(key+'.png');image.save(path,'PNG');index[key]=dict(at=time.time(),hash=hashlib.sha256(path.read_bytes()).hexdigest()[:16])
    (root/'index.json').write_text(json.dumps(index))
