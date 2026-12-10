import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
from offices import match_offices


class BuildTest(unittest.TestCase):
    def test_offices_use_classroom_building_codes(self):
        for original, expected in [
            ('EF211', 'EF 211'),
            ('TB - 360', 'TB 360'),
            ('Natuk Birkan 205 A', 'NB 205A'),
            ('KB 400 C7', 'KB 400 C7'),
            ('Kuzey Kampüs, ETA-B 605', 'ET B605'),
            ('ETB 507', 'ET B507'),
            ('PSB 209', 'SH 209'),
            ('218, Second Floor, Sloan Hall', 'SH 218 (2. kat)'),
            ('Office: Room 217, Second Floor, Sloane Hall', 'SH 217 (2. kat)'),
            ('Güney Kampüs - İİBF 202', 'İB 202'),
            ('Güney Kampüs Natuk Birkan Binası (106 A) / Hisar Kampüsü B Blok (HKB 314)', 'NB 106A / HB 314'),
            ('CHEM 11, KB 313B', 'CHEM 11, KB 313B'),
            ('4215', '4215'),
        ]:
            with self.subTest(original=original):
                self.assertEqual(build.office_label(original), expected)

    def test_cached_build_works_without_network(self):
        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as scratch:
            try:
                os.chdir(scratch)
                Path('template.html').write_text('__DATA__', encoding='utf-8')
                cached = {'2026/2027-1': {'rooms': {'BM A2': ['M1']},
                                        'teach': {'SEVİL AKAYGÜN': [], 'CEM ERSOY': [],
                                                  'PUBLIC TEACHER': [], 'UNLISTED': []}}}
                offices = match_offices([{'name': 'Professor Sevil Akaygün', 'office': 'ETA-B 516'},
                                        {'name': 'Professor Public Teacher', 'office': 'HKC-319'},
                                        {'name': 'Someone Else', 'office': 'BM 100'}],
                                        cached['2026/2027-1']['teach'])
                Path('offices.json').write_text(json.dumps(offices), encoding='utf-8')
                Path('burehber_offices.json').write_text(
                    json.dumps({'SEVİL AKAYGÜN': 'ETA-B 156', 'CEM ERSOY': 'BM 44'}), encoding='utf-8')
                Path('data.json').write_text(json.dumps(cached), encoding='utf-8')
                with patch('urllib.request.urlopen', side_effect=AssertionError('unexpected fetch')):
                    build.main([])
                data = json.loads(Path('index.html').read_text(encoding='utf-8'))
                self.assertEqual(data['2026/2027-1']['offices'],
                                 {'SEVİL AKAYGÜN': 'ET B156', 'CEM ERSOY': 'BM 44', 'PUBLIC TEACHER': 'HC 319'})
                self.assertEqual(json.loads(Path('data.json').read_text(encoding='utf-8')), cached)
            finally:
                os.chdir(cwd)
