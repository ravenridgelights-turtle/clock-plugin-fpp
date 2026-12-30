import json
import shutil
import subprocess
import unittest
from clock.config import default_config,validate,widget,scene_widgets
from clock.render import render


class Resolution(unittest.TestCase):
    def resize(self,c,x,y,mode='stretch'):
        code="""global.window={};require('./assets/resolution.js');
        const config=JSON.parse(require('fs').readFileSync(0)),width=Number(process.argv[1]),height=Number(process.argv[2]);
        for(const scene of config.scenes)window.TurtleResolution.scale(scene.widgets,config.width,config.height,width,height,process.argv[3]);
        delete config.widgets; console.log(JSON.stringify({...config,width,height}));"""
        out=subprocess.check_output(['node','-e',code,str(x),str(y),mode],input=json.dumps(c),text=True)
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

    @unittest.skipUnless(shutil.which('node'),'Use Node to exercise the browser scale function')
    def test_fit_and_fixed_orientation(self):
        original=validate(dict(default_config(),widgets=[
            widget('clock',0,0,128,64,fontSize=12),
            widget('text',27,5,99,57,textStyles={},fontSize=9),
            widget('image',125,63,3,1)]))
        fit=self.resize(original,64,128,'fit')
        self.assertEqual([fit['widgets'][0][k] for k in ['x','y','w','h','fontSize']],[0,48,64,32,6])
        for size in [(99,31),(32,32),(128,64)]:
            fit=self.resize(fit,*size,'fit')
        self.assertEqual(scene_widgets(fit),scene_widgets(original))
        fixed=self.resize(original,64,128,'fixed')
        self.assertEqual([fixed['widgets'][1][k] for k in ['x','y','w','h','fontSize']],[27,5,37,57,9])
        self.assertEqual(scene_widgets(self.resize(fixed,128,64,'fixed')),scene_widgets(original))

    @unittest.skipUnless(shutil.which('node'),'Use Node to exercise the browser scale function')
    def test_free_period_tracks_resize_and_recovers_after_save(self):
        original=validate(dict(default_config(),widgets=[
            widget('clock',4,14,124,31,clockShowAmPm=True,clockAmPmPosition='free',
                   clockAmPmX=103,clockAmPmY=51,textStyles={'ampm':dict(partWidth=23,partHeight=10,fontSize=7)}),
            widget('weekdays',87,3,35,10,fontSize=8)]))
        for mode,target in [('stretch',(52,26)),('fit',(52,26))]:
            small=self.resize(original,64,32,mode)
            face,day=small['widgets']
            self.assertEqual((face['clockAmPmX'],face['clockAmPmY']),target)
            self.assertEqual(face['textStyles']['ampm']['fontSize'],5)
            self.assertEqual(day['fontSize'],5)
            self.assertEqual(scene_widgets(self.resize(small,128,64,mode)),scene_widgets(original))
        tall=self.resize(original,64,128,'fit')
        self.assertEqual(tall['widgets'][0]['clockAmPmY'],74)
        self.assertEqual(scene_widgets(self.resize(tall,128,64,'fit')),scene_widgets(original))

    @unittest.skipUnless(shutil.which('node'),'Use Node to exercise the browser scale function')
    def test_tiny_captions_above_a_rule_restore_their_exact_rows(self):
        original=validate(dict(default_config(),widgets=[
            widget('weekdays',87,3,35,10,fontSize=8),widget('line',2,12,124,1),
            widget('temperature',16,3,29,9),widget('text',1,13,20,9)]))
        small=self.resize(original,64,32)
        for i in (0,2):
            label=small['widgets'][i]
            self.assertEqual(label['y']+label['h'],small['widgets'][1]['y'])
        self.assertEqual(small['widgets'][3]['y'],7)
        self.assertEqual(scene_widgets(self.resize(small,128,64)),scene_widgets(original))

    def test_reject_corrupt_basis(self):
        for record in [{'x':[2,4,0]},{'__proto__':[0,0,1]},{'x':[1,None,128]}]:
            with self.assertRaises(ValueError):validate(dict(default_config(),widgets=[widget('text',0,0,20,20,pixelOrigins=record)]))
