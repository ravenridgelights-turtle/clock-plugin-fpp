"""Installed family/style choices, safe serving and portable saved layouts."""
import unittest
from pathlib import Path
from clock.fonts import catalog,file_for,normalize,FONT_FILES
from clock.config import default_config,validate,widget
from clock.render import render

class FontCatalogTests(unittest.TestCase):
 def test_families_have_unique_labels_and_no_duplicate_faces(self):
  families=catalog();self.assertEqual(len(families),len({f['name'] for f in families}))
  for family in families:
   self.assertTrue(family['styles']);self.assertEqual(len(family['styles']),len(set(family['styles'].values())))
 def test_regular_bold_italic_and_bold_italic_have_safe_local_paths(self):
  for prefix in ('sans','mono','serif'):
   for suffix in ('','Bold','Italic','BoldItalic'):
    key=prefix+suffix;path=Path(file_for(key));self.assertTrue(path.is_file());self.assertTrue(str(path).startswith(('/usr/share/fonts/','/usr/local/share/fonts/')))
  for key in ('../../etc/passwd','sansCrisp','no-font',''):
   with self.assertRaises(ValueError):file_for(key)
 def test_unknown_exported_os_face_falls_back_to_installed_family(self):
  self.assertEqual(normalize('os_000000000000','DejaVu Sans','italic'),'sansItalic')
  self.assertEqual(normalize('os_000000000000','Unknown family'),'sans')
  with self.assertRaises(ValueError):normalize('/tmp/font.ttf')
 def test_every_catalog_face_renders_at_panel_and_large_panel_sizes(self):
  for family in catalog():
   for key in family['styles'].values():
    for width,height in ((128,16),(512,96)):
     c=validate(dict(default_config(),width=width,height=height,widgets=[widget('text',0,0,width,height,font=key,text='Happy Birthday 08:21',fontSize=height)]))
     self.assertIsNotNone(render(c).getbbox(),key)
