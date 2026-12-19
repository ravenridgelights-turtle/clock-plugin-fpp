"""Layer group membership only affects editor selection."""
import unittest
from clock.config import default_config,validate,widget
from clock.render import render


class Groups(unittest.TestCase):
    def test_blending_and_order_survive_roundtrip(self):
        def design(group):
            return validate(dict(default_config(),widgets=[
                widget('line',2,1,32,6,id='a',groupId=group,color='#ff4444'),
                widget('line',4,1,32,6,id='b',color='#3333ff',blendMode='add'),
                widget('line',2,2,6,4,id='c',groupId=group,color='#44ff44')]))
        plain,grouped=design(''),validate(design('pair'))
        self.assertEqual([w.get('groupId') for w in grouped['widgets']],['pair',None,'pair'])
        self.assertEqual(render(plain,0).tobytes(),render(grouped,0).tobytes())
        for group in ['bad id','x'*81,['abc']]:
            with self.assertRaises(ValueError):design(group)
