#!/usr/bin/env python3
"""Bounded render benchmark; run on the target player for hardware-specific costs."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from clock.config import default_config,validate,widget
from clock.render import prepare,compose


def run():
 result=[]
 for name,widgets in [('static clock',[widget('clock',0,0,128,64,font='seven')]),('clock and ticker',[widget('ticker',0,0,128,10,text='WELCOME TO FINCH LANDING - TUNE TO 89.3 FM',speed=40),widget('clock',0,12,128,52,font='seven')]),('fading italic clock',[widget('clock',0,0,128,64,font='sansItalic',inTransition='fade',inSeconds=4)]),('perspective text',[widget('text',0,0,128,64,text='MERRY CHRISTMAS',textMotion='trainToward',textDepth=2,motionAmount=6)]),('shape and palette',[widget('shape',0,0,128,64,shape='star',layerAnimate=True,layerRotateEnd=90,colorPalette=['#ff0033','#42a5ff'],paletteMode='horizontal')])]:
  c=validate(dict(default_config(),widgets=widgets,brightness=100,animationFPS=20));start=time.perf_counter();plan=prepare(c,1797292800);prep=time.perf_counter()-start;start=time.perf_counter();cpu=time.process_time()
  for i in range(60):compose(plan,i/20,i/20,15)
  result.append(dict(case=name,canvas='128x64',frames=60,prepareMs=round(prep*1000,3),composeMs=round((time.perf_counter()-start)*1000/60,3),cpuMs=round((time.process_time()-cpu)*1000/60,3)))
 return result

if __name__=='__main__':print(json.dumps(run(),indent=2))
