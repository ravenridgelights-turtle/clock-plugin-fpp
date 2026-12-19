"""On-demand font coverage, substitutions and bounded fallback."""
import tempfile
import unittest
from pathlib import Path
from struct import pack
from unittest.mock import patch
from clock import font_coverage as coverage
from clock.fonts import catalog
from clock.render import plain_measure, plain_raster, ttf


class FontCoverage(unittest.TestCase):
    def test_header_round_trip_and_printable_latin(self):
        for face in ('sans','serifBold','sansItalic','mono'):
            wire=coverage.header(face)
            self.assertRegex(wire,r'^[0-9a-f.]{1,3500}$')
            cursor=0;points=[]
            for gap in wire.split('.'):
                cursor+=int(gap,16)
                points.append(cursor)
            self.assertEqual(coverage.boundaries(face),tuple(points))
            self.assertTrue(all(coverage.covers(points,chr(c)) for c in range(32,127)))
            self.assertFalse(coverage.covers(points,chr(0x10ffff)))
        family=next(item for item in catalog() if item['id']=='sans')
        self.assertRegex(family['revisions']['sans'],r'^[0-9a-f]+-[0-9a-f]+$')

    def test_coverage_cmap_ranges_and_zero_glyphs(self):
        # A BMP direct mapping with one zero glyph, then an indirect table.
        fmt4=pack('>14H',4,28,0,2,2,0,0,67,0,65,65536-66,0,0,0)
        self.assertEqual(list(coverage._segments(4,fmt4)),[(65,65),(67,67)])
        indirect=pack('>15H',4,30,0,2,2,0,0,67,0,65,1,2,2,0,4)
        self.assertEqual(list(coverage._segments(4,indirect)),[(65,65),(67,67)])
        fmt12=pack('>HH6I',12,0,28,0,1,65536,65556,0)
        self.assertEqual(list(coverage._segments(12,fmt12)),[(65537,65556)])
        with self.assertRaises(ValueError):
            list(coverage._segments(12,pack('>HH3I',12,0,16,0,100000)))

    def test_reject_truncated_tables_and_use_runtime_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/'not-a-font.ttf'
            bad.write_bytes(b'not a font')
            with patch.dict(coverage.FONT_FILES,{'broken':str(bad)}):
                self.assertEqual(coverage.boundaries('broken'),())
                self.assertEqual(coverage.header('broken'),'')
                self.assertIs(ttf('broken',19),ttf('sans',19))

    def test_known_text_unchanged_and_non_latin_falls_back(self):
        text='Café A9W'
        self.assertEqual(coverage.safe_text(text,'serif'),(text,'serif'))
        for requested,used in (('serif','sans'),('@serifCrisp','@sansCrisp')):
            line='Test ج'
            self.assertEqual(coverage.safe_text(line,requested),(line,used))
            self.assertEqual(plain_measure(line,requested,21),plain_measure(line,used,21))
            def image(text,key):return plain_raster(text,key,21,'#ffffff','#000000',240)
            self.assertEqual(image(line,requested).tobytes(),image(line,used).tobytes())
            self.assertEqual(image('A'+chr(0x10ffff),requested).tobytes(),image('A?',requested).tobytes())
        self.assertEqual(coverage.safe_text('0123456789','@sansItalic'),('0123456789','@sansItalic'))

    def test_no_repeated_reads_during_playback(self):
        coverage.boundaries.cache_clear()
        coverage.safe_text.cache_clear()
        with patch.object(coverage,'_read_table',wraps=coverage._read_table) as read:
            for i in range(50):coverage.safe_text(str(i),'sans')
            self.assertEqual(read.call_count,0)
            for i in range(50):coverage.safe_text('Café '+str(i),'sans')
            self.assertEqual(read.call_count,1)
