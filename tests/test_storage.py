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
