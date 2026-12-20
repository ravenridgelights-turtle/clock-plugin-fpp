"""One field contract for both sides of the plugin."""
import unittest
from clock.config import TYPES, WIDGET_SCHEMA, field_number, default_config, validate, widget


class WidgetSchema(unittest.TestCase):
    def test_every_default_validates(self):
        self.assertEqual(set(WIDGET_SCHEMA['widgets']), set(TYPES))
        for kind, settings in WIDGET_SCHEMA['widgets'].items():
            layer=widget(kind,0,0,128,64,**WIDGET_SCHEMA['shared'],**settings)
            c=validate(dict(default_config(),widgets=[layer]))
            self.assertEqual(validate(c),c,kind)

    def test_edges(self):
        for name,(low,high) in WIDGET_SCHEMA['limits'].items():
            for edge in (low,high):
                self.assertEqual(field_number(name,edge),edge)
            for value in (low-1,high+1,True,None):
                with self.assertRaises(ValueError):field_number(name,value)

    def test_forward_metadata_is_inert(self):
        legacy=default_config()
        legacy['extensions']={'next':{'scoreboardActions':True}}
        legacy['widgets'][0]['extensions']={'demo':[1,2,3]}
        upgraded=validate(legacy)
        self.assertEqual(upgraded['version'],2)
        upgraded['scenes'][0]['extensions']={'optional':True}
        self.assertEqual(validate(upgraded),upgraded)
        self.assertNotIn('scoreboardActions',upgraded['widgets'][0])
        for bad in (dict(version=3),dict(extensions={'__proto__':{}}),dict(extensions={'data':'x'*16385})):
            with self.assertRaises(ValueError):validate({**legacy,**bad})
