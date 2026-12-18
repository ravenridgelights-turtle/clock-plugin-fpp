import unittest
from clock.config import animated, default_config, scene_layout, validate, widget
from clock.render import render


class LayerVisibility(unittest.TestCase):
    def test_saved_order_and_hidden_foreground(self):
        back = widget('line', 0, 0, 16, 8, id='back', color='#00ff00', thickness=5)
        front = dict(back, id='front', color='#ff0000')
        c = validate(dict(default_config(), widgets=[back, front], brightness=100))
        self.assertEqual(render(c).getpixel((5,4)), (255,0,0))
        c['scenes'][0]['widgets'][1]['hidden'] = True
        saved = validate(c)
        self.assertEqual([w['id'] for w in saved['scenes'][0]['widgets']], ['back','front'])
        self.assertEqual([w['id'] for w in scene_layout(saved)['widgets']], ['back'])
        self.assertEqual(render(scene_layout(saved)).getpixel((5,4)), (0,255,0))
        self.assertEqual(render(saved).tobytes(),render(scene_layout(saved)).tobytes())
        self.assertFalse(animated(dict(front, hidden=True, type='ticker')))
