"""Storage, upload failures and paginated catalogs without touching real FPP files."""
import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from clock import storage
from clock.images import Images
from clock.video import Video
from clock.config import default_config,validate


class MediaSpace(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.images=Images(self.root/'images')
        self.video=Video(self.root/'videos',self.root/'fpp')
        self.info=dict(width=1,height=1)
        self.low=patch('clock.storage.shutil.disk_usage',return_value=(1<<30,1<<29,1<<20))

    def test_library_size_independent_of_runtime(self):
        # Use the storage boundary, not the decoder, to generate a large synthetic index.
        for i in range(160):
            meta=dict(self.info)
            if i<12:meta.update(animation=dict(frames=2,columns=2,durations=[100,100]))
            self.images._store(bytes([i]),meta,'sample %03d'%i)
        for i in range(140):
            ident='%032x'%i
            self.video.index[ident]=dict(name='vid %03d'%i,size=1,ext='.mp4')
            (self.video.root/(ident+'.mp4')).write_bytes(b'x')
        self.assertEqual(len(self.images.list()),160)
        c=validate(default_config())
        self.assertEqual(len(self.images.list(c)),96)
        c['scenes'][0]['backgroundImage']=next(iter(self.images.index))
        self.assertEqual(len(self.images.list(c)),97)
        result=storage.page(self.images,self.video,dict(kind='all'))
        self.assertEqual((result['total'],len(result['items'])),(300,18))
        result=storage.page(self.images,self.video,dict(kind='video',query='vId 139'))
        self.assertEqual(result['items'][0]['name'],'vid 139')
        self.assertEqual(storage.page(self.images,self.video,dict(kind='gif'))['total'],12)
        disk=storage.report(self.images,self.video)
        self.assertEqual(disk['counts'],dict(video=140,gif=12,image=148))
        self.assertEqual(disk['reserve'],128*storage.MIB)
        self.assertTrue(disk['pluginBytes']>=sum(disk['sizes'].values()))
        self.assertEqual(disk['available'],max(0,disk['free']-disk['reserve']))

    def test_low_space_rejected_before_and_during_upload(self):
        item=self.images._store(b'keep',self.info,'existing')
        with self.low,self.assertRaisesRegex(ValueError,'Insufficient storage'):
            self.images.begin('a.gif',100)
        for store,name,path in [(self.images,'a.gif',self.images.pending),(self.video,'a.mp4',self.video.root)]:
            job=store.begin(name,2)
            store.part(job['token'],0,'YQ==')
            with self.low,self.assertRaisesRegex(ValueError,'Insufficient storage'):
                store.part(job['token'],1,'Yg==')
            self.assertFalse(list(path.glob('*.part')))
        with self.low,self.assertRaisesRegex(ValueError,'Insufficient storage'):
            self.images._store(b'another',self.info,'new')
        self.assertEqual((self.images.root/(item['id']+'.png')).read_bytes(),b'keep')
        self.assertEqual(self.images.list(),[item])

    def test_atomic_metadata_failure_does_not_replace_an_asset(self):
        item=self.images._store(b'saved',self.info,'existing')
        with patch('clock.images.atomic_json',side_effect=OSError('disk full')):
            for data in (b'saved',b'new'):
                with self.assertRaises(OSError):self.images._store(data,self.info,'replaced')
        self.assertEqual(self.images.list(),[item])
        self.assertEqual(len(list(self.images.root.glob('*.png'))),1)
        with self.assertRaises(ValueError):validate(dict(default_config(),storageReserveMiB=0))

    def test_organize_rename_reuse_and_filter_without_replacing_bytes(self):
        import os
        first=self.images._store(b'one',self.info,'Original')
        other=self.images._store(b'two',self.info,'Second')
        key=first['id'];path=self.images.root/(key+'.png')
        os.utime(path,(100,100))
        self.assertEqual(storage.page(self.images,self.video,{'sort':'date'})['items'][0]['id'],other['id'])
        req=dict(id=key,kind='image',folder='Weekends',name='Logo',favorite=True)
        storage.edit_item(self.images,self.video,req)
        self.assertEqual(path.read_bytes(),b'one')
        self.assertEqual(self.images._store(b'one',self.info,'Oops')['duplicate'],True)
        restored=Images(self.images.root)
        for folder in ['folder:Weekends','favorites','recent']:
            result=storage.page(restored,self.video,dict(folder=folder,recent=[key]))
            self.assertEqual(result['folders'],['Weekends'])
            self.assertEqual([(f['name'],f['id']) for f in result['items']],[('Logo',key)])
        self.assertEqual(storage.page(restored,self.video,dict(folder='unfiled'))['total'],1)
        with patch('clock.config.atomic_json',side_effect=OSError('write failed')),self.assertRaises(OSError):
            storage.edit_item(restored,self.video,dict(req,name='Change'))
        self.assertEqual(restored.index[key]['name'],'Logo')
        for settings in (dict(name='  '),dict(folder='../etc'),dict(id='../'),dict(name='x'*81),dict(favorite='on')):
            with self.assertRaises(ValueError):storage.edit_item(restored,self.video,dict(req,**settings))
        storage.edit_item(restored,self.video,dict(req,folder='',favorite=False))
        self.assertFalse(storage.page(restored,self.video,{})['folders'])

    def test_uploaded_video_metadata_and_read_only_fpp_media(self):
        key='f'*32
        self.video.index[key]=dict(name='old.mp4',ext='.mp4',size=3)
        (self.video.root/(key+'.mp4')).write_bytes(b'abc')
        self.video.media.mkdir()
        external=self.video.media/'show.mp4';external.write_bytes(b'fpp')
        req=dict(kind='video',name='Winter show',folder='Holiday',favorite=True,id=key)
        storage.edit_item(self.images,self.video,req)
        result=storage.page(self.images,self.video,dict(folder='favorites'))
        self.assertEqual(result['items'][0]['name'],'Winter show')
        self.assertEqual(Path(self.video.path(key)).read_bytes(),b'abc')
        with self.assertRaises(ValueError):storage.edit_item(self.images,self.video,dict(req,id='fpp:show.mp4'))
        self.assertEqual(external.read_bytes(),b'fpp')

    def test_thumbnail_is_a_single_frame_and_follows_deletion(self):
        import io
        from PIL import Image
        sheet=Image.new('RGBA',(512,128),'#ff0000')
        sheet.paste('#0000ff',(256,0,512,128))
        data=io.BytesIO();sheet.save(data,'PNG')
        meta=dict(width=256,height=128,animation=dict(width=256,height=128,frames=2,columns=2,durations=[100,100]))
        key=self.images._store(data.getvalue(),meta,'Two.gif')['id']
        preview=self.images.root/(key+'.thumb.png')
        with Image.open(preview) as first:
            self.assertEqual(first.size,(192,96))
            self.assertEqual(first.getpixel((191,95)),(255,0,0,255))
        self.assertTrue(storage.page(self.images,self.video,{})['items'][0]['thumbnail'])
        self.assertEqual(self.images.export(key)['data'],base64.b64encode(data.getvalue()).decode())
        c=validate(dict(default_config(),backgroundImage=key))
        with self.assertRaises(ValueError):self.images.remove(key,c)
        self.assertTrue(preview.exists())
        self.images.remove(key,validate(default_config()))
        self.assertFalse(preview.exists())

    def test_storage_breakdown_missing_media_and_volume(self):
        (self.root/'team-logos').mkdir()
        (self.root/'team-logos'/'icon.png').write_bytes(b'icon')
        (self.root/'weather.json').write_bytes(b'{}')
        (self.root/'type.otf').write_bytes(b'face')
        (self.images.root/'fake.thumb.png').write_bytes(b'thumb')
        self.video.media.mkdir(exist_ok=True)
        self.images.index['0'*32]=dict(name='Missing image')
        report=storage.report(self.images,self.video)
        self.assertEqual((report['cacheBytes'],report['fontBytes'],report['thumbnailBytes']),(6,4,5))
        self.assertEqual((report['mediaCount'],report['missingCount'],report['missing']),(0,1,['Missing image']))
        self.assertTrue(Path(report['mount']).is_mount())
        self.assertEqual(report['fppVideos']['path'],str(self.video.media))

    def test_large_video_is_limited_by_available_space(self):
        size=120*storage.MIB
        with patch('clock.storage.shutil.disk_usage',return_value=(1<<30,1<<29,1<<29)):
            self.video.cancel(self.video.begin('test.mp4',size)['token'])
        with self.low,self.assertRaisesRegex(ValueError,'Insufficient storage'):
            self.video.begin('test.mp4',size)

    def test_portable_only_exports_known_files(self):
        from clock import portable
        from hashlib import sha256
        with self.assertRaises(ValueError):portable.export_face('os_123456abcdef',0)
        face=portable.export_face('sans',0)
        if face:
            self.assertIn('Bitstream',face['notice'])
            data=b''.join(base64.b64decode(portable.export_face('sans',i)['data'])
                          for i in range(0,face['size'],196608))
            self.assertEqual(sha256(data).hexdigest(),portable.APPROVED['sans'])
        path=self.root/'DejaVuSans.ttf'
        path.write_bytes(b'not an approved file')
        with patch.dict(portable.FONT_FILES,{'sans':str(path)}):
            self.assertIsNone(portable.export_face('sans',0))

    def test_export_uploaded_video_in_bounded_chunks(self):
        ident='9'*32
        raw=b'panel'*60000
        self.video.index[ident]=dict(name='Renamed clip',ext='.mp4',size=len(raw))
        (self.video.root/(ident+'.mp4')).write_bytes(raw)
        parts=[self.video.export_part(ident,offset) for offset in (0,262144)]
        self.assertTrue(all(len(p['data'])<=350000 for p in parts))
        self.assertEqual(b''.join(base64.b64decode(p['data']) for p in parts),raw)
        for key,offset in [('fpp:clip.mp4',0),(ident,-1),(ident,False),(ident,len(raw)),('a'*32,0)]:
            with self.assertRaises(ValueError):self.video.export_part(key,offset)
