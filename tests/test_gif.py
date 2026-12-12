"""GIF disposal, timing, layering, bounded uploads and show priority."""
import base64
import math
import copy
import io
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw

from clock.config import default_config,validate,widget
from clock.images import Images,MAX_SHEET_PIXELS,MAX_UPLOAD,animation_info
from clock.render import prepare,compose
from clock.service import Clock
from test_clock import FakeFPP


def gif_bytes(size=(16,8),durations=(200,400,200,600),transparent=False):
    frames=[]
    for i in range(len(durations)):
        if transparent:
            im=Image.new('P',size,0);im.putpalette([0,0,0,255,0,0,0,255,0,0,0,255]+[0]*756)
            ImageDraw.Draw(im).rectangle((i*2,1,i*2+2,4),fill=i%3+1)
        else:im=Image.new('RGB',size,((255,0,0),(0,255,0),(0,0,255),(255,255,0))[i%4])
        frames.append(im)
    out=io.BytesIO();options=dict(save_all=True,append_images=frames[1:],duration=list(durations),loop=0,optimize=False,disposal=[1,2,3,2][:len(durations)] if transparent else 2)
    if transparent:options['transparency']=0
    frames[0].save(out,'GIF',**options);return out.getvalue()


class GifImages(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.images=Images(Path(self.tmp.name)/'images',Path(self.tmp.name)/'run')

    def upload(self,data=None):return self.images.upload(base64.b64encode(data or gif_bytes()).decode(),'Fireworks.gif')

    def wait(self,token):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            state=self.images.upload_status(token)
            if state['state'] in ('done','error'):return state
            time.sleep(.01)
        self.fail('GIF preparation did not finish')

    def test_panel_mode_retains_full_matrix_resolution_and_filtered_colors(self):
        first=Image.new('RGB',(540,540),'black');draw=ImageDraw.Draw(first)
        for angle in range(0,360,5):
            radians=math.radians(angle)
            draw.line((270,250,270+230*math.cos(radians),250+230*math.sin(radians)),fill=((190,0,255),(0,210,130),(255,120,0))[(angle//5)%3])
        second=first.copy();ImageDraw.Draw(second).rectangle((0,0,12,12),fill='green')
        stream=io.BytesIO();first.save(stream,'GIF',save_all=True,append_images=[second],duration=200,loop=0)
        with Image.open(io.BytesIO(stream.getvalue())) as gif:
            expected=gif.convert('RGBA').resize((128,64),Image.Resampling.BILINEAR)
        png,info=self.images._normalize(stream.getvalue(),128,64,rendering='panel')
        self.assertEqual((info['width'],info['height']),(128,64))
        with Image.open(io.BytesIO(png)) as sheet:
            self.assertEqual(sheet.mode,'RGB')
            self.assertGreater(len(sheet.getcolors(1000000)),256,'Filtered edge colors must survive GIF preparation')
        asset=self.images._store(png,info,'Thin trails.gif')
        actual=self.images.fitted(asset['id'],128,64,'stretch')
        self.assertEqual(actual.tobytes(),expected.tobytes())

    def test_identical_early_and_late_frames_have_identical_detail(self):
        first=Image.new('RGB',(256,256),'black');d=ImageDraw.Draw(first)
        for x in range(0,256,7):d.line((x,0,255-x,255),fill='white')
        second=first.copy();ImageDraw.Draw(second).rectangle((0,0,12,12),fill='red')
        frames=[first,second]*50;stream=io.BytesIO()
        frames[0].save(stream,'GIF',save_all=True,append_images=frames[1:],duration=200,loop=0)
        png,info=self.images._normalize(stream.getvalue(),256,256,rendering='panel')
        asset=self.images._store(png,info,'Consistent.gif')
        self.assertEqual(info['animation']['frames'],100)
        a=self.images.fitted(asset['id'],128,128,'stretch',elapsed=0,fps=5)
        b=self.images.fitted(asset['id'],128,128,'stretch',elapsed=19.6,fps=5)
        self.assertEqual(a.tobytes(),b.tobytes(),'Earlier frames must not be blurred by repeated reductions')

    def test_palette_is_only_a_fallback_for_the_encoded_byte_limit(self):
        first=Image.new('RGB',(96,96));first.putdata([(x*3%256,y*3%256,(x*y)%256) for y in range(96) for x in range(96)])
        second=first.transpose(Image.Transpose.FLIP_TOP_BOTTOM);stream=io.BytesIO()
        first.save(stream,'GIF',save_all=True,append_images=[second],duration=200,loop=0)
        png,_=self.images._normalize(stream.getvalue(),64,32,rendering='panel')
        with patch('clock.images.MAX_SHEET_BYTES',len(png)-1):
            smaller,info=self.images._normalize(stream.getvalue(),64,32,rendering='panel')
        self.assertLess(len(smaller),len(png))
        with Image.open(io.BytesIO(smaller)) as sheet:self.assertEqual(sheet.mode,'P')
        self.assertEqual(info['animation']['durations'],[200,200])

    def test_optional_bright_trails_does_not_leak_hidden_transparent_colors(self):
        from clock.image_resize import gif_resize
        source=Image.new('RGBA',(32,32),(255,0,255,0))
        ImageDraw.Draw(source).line((2,0,29,31),fill=(255,255,255,255))
        result=gif_resize(source,(8,8),'led')
        for r,g,b,a in result.getdata():
            if a:self.assertEqual((r,g,b),(r,r,r))
        self.assertIsNotNone(result.getchannel('A').getbbox())

    def test_keeps_frames_loop_timing_and_caps_fast_playback(self):
        asset=self.upload();ident=asset['id']
        self.assertEqual(asset['animation']['durations'],[200,400,200,600])
        for elapsed,index in ((0,0),(.2,1),(.59,1),(.6,2),(.8,3),(1.4,0)):
            self.assertEqual(self.images.frame_index(ident,elapsed,5),index)
        self.assertEqual(self.images.frame_index(ident,.2,2),0)
        self.assertEqual(self.images.frame_index(ident,.5,2),1)
        self.assertEqual(self.images.frame_index(ident,2.1,2),0)
        self.assertEqual(self.images.fitted(ident,16,8,elapsed=.2).getpixel((1,1)),(0,255,0,255))
        self.assertTrue(self.images.moving(dict(widgets=[],backgroundImage=ident)))

    def test_local_palettes_transparency_and_disposal_match_decoded_gif(self):
        data=gif_bytes(durations=(500,500,500,500),transparent=True);asset=self.upload(data)
        with Image.open(io.BytesIO(data)) as source:
            for index in range(4):
                source.seek(index)
                actual=self.images.fitted(asset['id'],16,8,elapsed=index*.5)
                self.assertEqual(actual.tobytes(),source.convert('RGBA').tobytes(),index)

    def test_very_short_gif_still_animates_and_single_frame_gif_is_supported(self):
        asset=self.upload(gif_bytes(durations=(20,20)))
        self.assertEqual(asset['animation']['frames'],2)
        self.assertNotEqual(self.images.fitted(asset['id'],16,8,elapsed=0).tobytes(),self.images.fitted(asset['id'],16,8,elapsed=.2).tobytes())
        still=self.upload(gif_bytes(durations=(200,)))
        self.assertFalse(self.images.is_animated(still['id']))
        self.assertEqual(self.images.fitted(still['id'],32,16).size,(32,16))

    def test_prepared_frames_and_dimensions_stay_within_memory_budget(self):
        data=gif_bytes((256,256),(200,)*100)
        # This test image is valid but larger than the small synchronous bridge.
        png,info=self.images._normalize(data,256,256)
        self.assertEqual(info['animation']['frames'],100)
        with Image.open(io.BytesIO(png)) as sheet:self.assertLessEqual(sheet.width*sheet.height,MAX_SHEET_PIXELS)
        self.assertLessEqual(len(png),1300000)
        with patch('clock.images.MAX_DECODE_PIXELS',16*8*3):
            limited=self.upload(gif_bytes(durations=(100,100,100,100)))
            self.assertTrue(limited['trimmed'])

    def test_export_reimport_and_service_reload_preserve_animation(self):
        asset=self.upload();exported=self.images.export(asset['id'])
        imported=self.images.upload(exported['data'],'Copy',exported['animation'])
        self.assertEqual(imported['id'],asset['id'])
        restored=Images(self.images.root)
        self.assertEqual(restored.frame_index(asset['id'],.6),2)
        self.assertEqual(restored.fitted(asset['id'],16,8,elapsed=.6).getpixel((1,1)),(0,0,255,255))
        bad=dict(exported['animation'],frames=100)
        with self.assertRaises(ValueError):self.images.upload(exported['data'],'Bad',bad)

    def test_chunked_upload_works_beyond_single_request_limit_and_cleans_temp(self):
        raw=gif_bytes()+b'\0'*600000
        job=self.images.begin('Large Fireworks.gif',len(raw),128,64);token=job['token']
        with self.assertRaises(ValueError):self.images.part(token,1,base64.b64encode(raw[:20]).decode())
        self.assertEqual(self.images.upload_status(token)['received'],0)
        for at in range(0,len(raw),job['chunkBytes']):self.images.part(token,at,base64.b64encode(raw[at:at+job['chunkBytes']]).decode())
        self.images.finish(token);state=self.wait(token)
        self.assertEqual(state['state'],'done',state)
        self.assertTrue(state['result']['animation'])
        self.assertEqual(list(self.images.pending.glob('*.part')),[])

    def test_upload_errors_cancel_and_limits_leave_saved_images_intact(self):
        keep=self.upload()
        with self.assertRaises(ValueError):self.images.begin('Huge',MAX_UPLOAD+1)
        job=self.images.begin('Incomplete',10)
        with self.assertRaises(ValueError):self.images.begin('Another',10)
        with self.assertRaises(ValueError):self.images.finish(job['token'])
        self.images.cancel(job['token'])
        self.assertEqual(self.images.upload_status(job['token'])['state'],'error')
        bad=self.images.begin('Bad GIF',4)
        self.images.part(bad['token'],0,base64.b64encode(b'nope').decode());self.images.finish(bad['token'])
        self.assertEqual(self.wait(bad['token'])['state'],'error')
        self.assertEqual(self.images.list()[0]['id'],keep['id'])
        self.assertEqual(list(self.images.pending.glob('*.part')),[])

    def test_gif_limit_and_saved_references_in_other_scenes_are_protected(self):
        asset=self.upload();c=validate(default_config())
        c['scenes'].append(dict(c['scenes'][0],id='other',widgets=[],backgroundImage=asset['id']))
        with self.assertRaisesRegex(ValueError,'saved layout'):self.images.remove(asset['id'],c)
        c['scenes'].pop();c['backgroundImage']=asset['id']
        c['widgets']=[widget('ticker',0,0,100,8,id='t'+str(i)) for i in range(4)];c=validate(c)
        with self.assertRaisesRegex(ValueError,'four moving'):self.images.validate_layout(c)
        self.assertEqual(self.images._sheet.cache_info().maxsize,4)
        self.assertEqual(self.images._fitted.cache_info().maxsize,16)

    def test_gif_background_and_image_widgets_preserve_later_static_layers(self):
        asset=self.upload();c=validate(dict(default_config(),brightness=100,animationFPS=5,background='#123456',backgroundImage=asset['id'],widgets=[widget('line',2,2,3,2,color='#ffffff')]))
        plan=prepare(c,images=self.images)
        first=compose(plan,0);next_frame=compose(plan,.2)
        self.assertEqual(first.getpixel((0,0)),(255,0,0))
        self.assertEqual(next_frame.getpixel((0,0)),(0,255,0))
        self.assertEqual(first.getpixel((2,2)),next_frame.getpixel((2,2)))
        c=validate(dict(default_config(),brightness=100,animationFPS=5,widgets=[widget('image',1,1,32,16,image=asset['id'],opacity=100),widget('line',2,2,3,2,color='#ffffff')]))
        plan=prepare(c,images=self.images)
        self.assertNotEqual(compose(plan,0).tobytes(),compose(plan,.2).tobytes())
        self.assertEqual(compose(plan,.2).getpixel((2,2)),(255,255,255))


class GifService(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.at=1797080400.;self.mono=0;self.fpp=FakeFPP();self.fpp.status=Mock(wraps=self.fpp.status)
        self.clock=Clock(Path(tmp.name)/'data',Path(tmp.name)/'run',self.fpp,lambda:self.at,monotonic=lambda:self.mono)
        self.asset=self.clock.images.upload(base64.b64encode(gif_bytes()).decode(),'Fireworks.gif')
        self.clock.configure(dict(default_config(),enabled=True,model='LED Panels',brightness=100,animationFPS=5,backgroundImage=self.asset['id'],widgets=[]))

    def test_gif_only_scene_animates_at_cap_and_stops_for_remote_sequences(self):
        self.clock.tick()
        self.mono=.1;self.clock.animate();self.assertEqual(len(self.fpp.frames),1)
        self.mono=.2;self.clock.animate();self.assertEqual(len(self.fpp.frames),2)
        self.assertNotEqual(self.fpp.frames[0],self.fpp.frames[1]);self.assertEqual(self.fpp.status.call_count,1)
        self.fpp.current=dict(status=0,mode=8,current_sequence='Show.fseq')
        self.clock.tick();self.mono=1;self.clock.animate()
        self.assertEqual(self.clock.state['state'],'paused');self.assertEqual(len(self.fpp.frames),2)
        self.assertEqual(self.fpp.releases,['LED Panels'])

    def test_gif_restart_on_scene_change_does_not_rearm_countdowns(self):
        c=copy.deepcopy(self.clock.config);c['playMode']='cycle';c['scenes'][0]['duration']=1
        c['scenes'].append(dict(c['scenes'][0],id='two',name='Other',duration=1,backgroundImage=''))
        self.clock.configure(c);self.clock.tick()
        self.at+=1;self.mono+=1;self.clock.tick();self.assertFalse(self.clock.images.moving(self.clock.active_config))
        self.at+=1;self.mono+=1;self.clock.tick()
        self.assertEqual(self.clock.animation_start,2)
        self.assertEqual(self.fpp.frames[-1][1][:3],bytes((255,0,0)))
        self.assertEqual(self.fpp.plays,[])


if __name__=='__main__':unittest.main()
