import json
import shutil
import subprocess
import unittest
from clock.config import default_config,validate,widget,scene_widgets
from clock.render import render


class Resolution(unittest.TestCase):
    def resize(self,c,x,y):
        code="""global.window={};require('./assets/resolution.js');
        const config=JSON.parse(require('fs').readFileSync(0)),width=Number(process.argv[1]),height=Number(process.argv[2]);
        for(const scene of config.scenes)window.TurtleResolution.scale(scene.widgets,config.width,config.height,width,height);
        delete config.widgets; console.log(JSON.stringify({...config,width,height}));"""
        out=subprocess.check_output(['node','-e',code,str(x),str(y)],input=json.dumps(c),text=True)
        result=validate(json.loads(out))
        self.assertEqual(render(result).size,(x,y))
        return result

    @unittest.skipUnless(shutil.which('node'),'Use Node to exercise the browser scale function')
    def test_round_trip_through_native_saves(self):
        widgets=[widget('scoreboard',7,5,121,59,fontSize=17,celebrationFontSize=13,scoreboardText={'meta':{'fontSize':9}}),
                 widget('clock',3,3,91,33,textStyles={'hour':{'fontSize':9,'textPadding':3}},shadowX=-3,textDepth=3,outlineSize=2),
                 widget('marquee',0,0,128,64,bulbGap=3,bulbSize=5),
                 widget('image',125,61,3,3,artWidth=23,artX=-15,artEndY=3,pictureMotion='left')]
        original=validate(dict(default_config(),widgets=widgets))
        c=self.resize(original,256,128)
        self.assertEqual(c['widgets'][0]['scoreboardText']['meta']['fontSize'],18)
        self.assertEqual(c['widgets'][1]['textStyles']['hour']['textPadding'],6)
        self.assertEqual(c['widgets'][3]['artX'],-30)
        for x,y in [(32,16),(64,32),(96,48),(256,64),(384,192),(512,128),(128,64)]:
            c=self.resize(c,x,y)
        self.assertEqual(scene_widgets(c),scene_widgets(original))
        c=self.resize(c,64,32)
        c['widgets'][1]['x']=7
        self.assertEqual(self.resize(c,128,64)['widgets'][1]['x'],14)

    def test_reject_corrupt_basis(self):
        for record in [{'x':[2,4,0]},{'__proto__':[0,0,1]},{'x':[1,None,128]}]:
            with self.assertRaises(ValueError):validate(dict(default_config(),widgets=[widget('text',0,0,20,20,pixelOrigins=record)]))
