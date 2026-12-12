"""Windows emoji input must survive saving, sizing, chunking and both renderers."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from clock import emoji
from clock.config import FONTS,default_config,validate,widget
from clock.render import render,ticker_layout,ticker_strip
from clock.service import Clock
from test_clock import FakeFPP


class Emoji(unittest.TestCase):
    def config(self,kind='text',font='pixel',text='☃️ 🎄'):
        return validate(dict(default_config(),brightness=100,background='#000000',
            widgets=[widget(kind,0,0,128,32,text=text,font=font,color='#0000ff')]))

    def test_bundled_holiday_emoji_and_offline_sheets_are_present(self):
        self.assertGreaterEqual(emoji.META['count'],3900)
        for token in ('☃','⛄','🎄','🌲','❄','🎅','🎁','🔔','🐢'):
            self.assertIn(token,emoji.GLYPHS)
            self.assertEqual(emoji.sprite(token).size,(32,32))
        for sheet in emoji.META['sheets']:
            data=(emoji.ROOT/sheet['file']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),sheet['sha256'])

    def test_selectors_flags_skin_tones_and_joined_emoji_stay_whole(self):
        self.assertEqual(emoji.tokens('☃️⛄🎄🌲'),('☃','⛄','🎄','🌲'))
        self.assertEqual(emoji.tokens('👍🏽👩🏽‍💻🇺🇸1️⃣'),('👍🏽','👩🏽\u200d💻','🇺🇸','1\u20e3'))
        self.assertNotIn('\ufe0f',emoji.tokens('☃️'))
        self.assertEqual(emoji.tokens('12:31 FM'),tuple('12:31 FM'))

    def test_every_font_displays_colored_snowman_and_tree_instead_of_question_marks(self):
        for font in FONTS:
            actual=render(self.config(font=font))
            missing=render(self.config(font=font,text='? ?'))
            self.assertNotEqual(actual.tobytes(),missing.tobytes(),font)
            data=actual.tobytes()
            pixels=list(zip(data[0::3],data[1::3],data[2::3]))
            self.assertTrue(any(g>r*1.5 and g>b*1.5 and g>40 for r,g,b in pixels),'Green tree missing: '+font)
            self.assertTrue(any(min(r,g,b)>120 for r,g,b in pixels),'White snowman missing: '+font)

    def test_mixed_emoji_and_letters_scroll_at_normal_ticker_speeds(self):
        c=self.config('ticker',text='TUNE TO 89.3 FM ⛄ SHOW STARTS 🎄')
        self.assertNotEqual(render(c,animation_time=0).tobytes(),render(c,animation_time=1).tobytes())
        for elapsed in (0,2,4,8,16,32,64):
            self.assertEqual(render(c,animation_time=elapsed).size,(128,64))

    def test_large_font_chunks_keep_complete_emoji_sequences_and_all_text(self):
        text=('TUNE ⛄ 🎄 👩🏽‍💻 🇺🇸 '*80)+'LAST 🎁'
        for font in FONTS:
            chunks,total,height=ticker_layout(text,font,128,128)
            self.assertEqual(''.join(c[0] for c in chunks),emoji.normalize(text),font)
            for value,_,width in chunks:
                self.assertLessEqual(width*height,262144,font)
                # A sequence never starts with a split surrogate/modifier/joiner.
                self.assertFalse(value.startswith('\u200d'),font)
            self.assertGreater(total,128)

    def test_emoji_rasters_and_source_caches_are_bounded(self):
        for font in FONTS:
            strip=ticker_strip('🎄☃️'*500,font,512,512,'#ffffff','#111111')
            self.assertLessEqual(strip.width*strip.height,262144,font)
        self.assertLessEqual(emoji.sheet.cache_info().currsize,4)
        self.assertLessEqual(emoji.sprite.cache_info().currsize,512)
        self.assertTrue(all(emoji.sprite(token).size==(32,32) for token in ('☃','🎄')))

    def test_single_pixel_widget_and_static_fit_do_not_allocate_oversized_images(self):
        for font in FONTS:
            c=self.config(font=font,text='TUNE TO 🎄 ⛄ '*30)
            c['widgets'][0].update(w=1,h=1)
            self.assertEqual(render(c).size,(128,64))

    def test_emoji_text_is_preserved_in_layout_json_and_after_restart(self):
        text='TUNE TO 89.3 FM ⛄ ☃️ 🎄 🌲 👩🏽‍💻 🇺🇸'
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            clock=Clock(root/'data',root/'run',FakeFPP())
            clock.configure(self.config('ticker',text=text))
            stored=json.loads((root/'data/layout.json').read_text())
            self.assertEqual(stored['widgets'][0]['text'],text)
            restarted=Clock(root/'data',root/'run',FakeFPP())
            self.assertEqual(restarted.snapshot()['config']['widgets'][0]['text'],text)


if __name__=='__main__': unittest.main()
