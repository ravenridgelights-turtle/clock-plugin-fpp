"""Exercise the real browser math against player routines without a canvas."""
import json
import shutil
import subprocess
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

from clock import pictures, render, widget_effects
from clock.layout import image_box
from clock.scoreboard import section_text,geometry
from test_sports import game

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def test_thin_strokes_contribute_before_cropping(self):
        for x in range(7):
            for y in range(9):
                pattern=Image.new('RGBA',(7,9))
                pattern.putpixel((x,y),(255,255,255,255))
                small=render.reduce_ink(pattern,4,5,4)
                self.assertGreaterEqual(small.getchannel('A').getextrema()[1],128)
                self.assertEqual(small.crop((0,0,2,5)).tobytes(),render.reduce_ink(pattern,4,5,2).tobytes())

    @unittest.skipUnless(shutil.which('node'),'node required for both renderers')
    def test_shared_contract(self):
        script="""
global.window=global;
global.document={getElementById:()=>null};
const fs=require('fs');
global.fetch=async path=>({ok:true,json:()=>JSON.parse(fs.readFileSync(path.split('file=')[1]))});
require('./assets/widget-effects.js');
require('./assets/pictures.js');
require('./assets/renderer.js');
const r=TurtleRenderer;
r.load().then(()=>{
  const functions={measure:r.plainMeasure,box:r.imageBox,position:TurtlePictures.position,
    timing:TurtleEffects.timing,section:r.sectionText,footer:(w,x,y,g)=>r.scoreboardGeometry(w,x,y,g).footer,
    spaced:(text,w,h)=>r.runWidth(text,w,r.textFont(w),h),
    template:(w,at,weather,tz)=>r.shownText(w,r.parts(at,tz),weather,at,tz)};
  const data=JSON.parse(fs.readFileSync(0,'utf8'));
  console.log(JSON.stringify(data.map(([key,args])=>functions[key](...args))));
});
"""
        cases=[]
        def add(key,args,result):
            cases.append(([key,args],result))
        for face in ('pixel','compact','bold','sevenSolid','dots','pixel24x32bold','pixel12x20'):
            for height in (3,5,6,7,8,9,12,14,15,18,23,38):
                for text in ('gjpqy!','12:43','WÉ.I'):
                    for prefix in ('','@'):
                        args=(text,prefix+face,height)
                        add('measure',args,render.plain_measure(*args))
                w=dict(font=face,textWidth=135,wordSpacing=2,letterSpacing=-1)
                text='A🔥 go! e\u0301'
                add('spaced',(text,w,height),render.run_width(text,w,face,height))
        for sw,sh in ((1,95),(172,39),(31,30),(16,16)):
            for width,height in ((128,64),(31,23),(63,66),(1,1)):
                for fit in ('contain','cover','stretch'):
                    args=(sw,sh,width,height,fit)
                    add('box',args,image_box(*args))
        for mode in pictures.MODES:
            for at in (0,.37,1.5,7,15.125):
                args=(dict(pictureMotion=mode,artWidth=19,artGap=3),63,32,16,12,at)
                add('position',args,pictures.position(*args))
        for transition in widget_effects.KINDS:
            for at in (0,.5,.75,1.75,2,2.99,3,5):
                args=(dict(startDelay=.5,inTransition=transition,outTransition='fade',inSeconds=2,outSeconds=2),at,3)
                add('timing',args,widget_effects.timing(*args))
        for network in ('','ESPN','ESPN2','SEC NETWORK','NATIONAL SPORTS NETWORK'):
            for x,y in ((64,40),(96,48),(128,64),(192,96),(256,128),(90,256)):
                w=dict(scoreboardLeague='ncaaf',scoreboardLayout='adaptive',scoreboardDetails=True)
                args=(w,x,y,dict(game(state='pre'),info=dict(broadcast=network)))
                add('footer',args,json.loads(json.dumps(geometry(*args)['footer'])))
        for state in ('pre','in','post'):
            args=(dict(scoreboardLeague='nfl'),game(state=state,home=7),'{HOMEteam} {homeScore} {clock} {value}','$&{value}')
            add('section',args,section_text(*args))
        for tz in ('America/New_York','UTC','Asia/Kathmandu'):
            for at in (1772953199,1772953200,1793512799,1793512800):
                for weather in ({},dict(stale=True,temp=-1.5,wind=2.5,humidity=73,code=0,units='celsius')):
                    template='{VALUE}|{weekDay}|{hour24}:{minute}:{second}{AMPM} {date} {weather} {temp} {wind} {humidity} {location} {unknown}'
                    w=dict(type='text',text='Hi',textTemplate=template,locationLabel='$&{time}')
                    add('template',(w,at*1000,weather,tz),render.shown_content(w,datetime.fromtimestamp(at,ZoneInfo(tz)),weather,tz))
        output=subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,
                                       input=json.dumps([row for row,_ in cases]),timeout=20)
        actual=json.loads(output)
        self.assertEqual(len(actual),len(cases))
        for (args,expected),received in zip(cases,actual):
            self.assertEqual(received,list(expected) if isinstance(expected,tuple) else expected,args)
