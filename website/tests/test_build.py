import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('build', HERE / 'build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a':
            self.links.append(attrs.get('href', ''))


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.temp.name) / 'public'
        cls.artifacts = Path(cls.temp.name) / 'build'
        cls.inputs = [HERE / 'examples.xlsx', HERE / 'TAM-Tags_v2.xlsx']
        cls.before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.inputs]
        subprocess.run([sys.executable, str(HERE / 'build.py'), '--output', str(cls.out)], check=True, capture_output=True)
        cls.data = json.loads((cls.artifacts / 'data.json').read_text())
        cls.morph = [r for r in cls.data['examples'] if r['kind'] == 'morphology']
    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
    def test_sources_untouched(self):
        self.assertEqual(self.before, [hashlib.sha256(p.read_bytes()).hexdigest() for p in self.inputs])
    def test_ids_and_counts(self):
        records = self.data['examples']
        self.assertEqual(len(records), len({r['id'] for r in records}))
        self.assertEqual(len(records), 947)
        self.assertEqual(len(self.morph), 380)
    def test_all_consolidated_tagsets_are_public(self):
        from collections import Counter
        counts = Counter(r['kind'] for r in self.data['reference_tags'])
        self.assertEqual(counts, {'dependency':65,'morphology':72,
                                 'sentence_meaning':8,'sentence_structure':3,'voice':3,'token':5})
        self.assertEqual(len({r['id'] for r in self.data['reference_tags']}),156)
        morphology = [r for r in self.data['reference_tags'] if r['kind']=='morphology']
        self.assertTrue({'Tense','Aspect','Mood'} <= {r['category'] for r in morphology})
        text = (self.out / 'index.html').read_text()
        self.assertNotIn('value="tam"',text)
        for kind in counts:
            self.assertIn('value="' + kind + '"', text)
            self.assertIn('data-kind="' + kind + '"', text)
    def test_legacy_examples_are_reused(self):
        from collections import Counter
        records = [r for r in self.data['examples'] if r['id'].startswith('legacy-')]
        self.assertEqual(Counter(r['kind'] for r in records),
                         {'sentence_meaning':23,'sentence_structure':6,'voice':6,'token':38})
        self.assertTrue(all(r['sentence'] and r['source']['file'].endswith('.csv') for r in records))
    def test_aligned_split(self):
        rows = [r for r in self.morph if r['source']['row'] == 37]
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[1]['sentence'], 'उसने लिखा_है।')
        self.assertEqual(rows[1]['highlight'], 'लिखा_है')
        self.assertEqual(rows[1]['transliteration'], 'usanē likhā_hai.')
    def test_run_together_split(self):
        rows = [r for r in self.morph if r['source']['row'] == 266]
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2]['gloss'], 'mom -- for us -- dessert -- given')
        self.assertEqual(rows[2]['highlight'], 'ഞങ്ങൾക്ക്')
    def test_shared_highlight(self):
        rows = [r for r in self.morph if r['source']['row'] == 382]
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r['highlight'] == 'ಅಂತೆ' for r in rows))
    def test_contrast_does_not_invent_highlight(self):
        rows = [r for r in self.morph if r['source']['row'] == 408]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['highlights'], [])
        self.assertIn('unassigned_highlight', rows[0]['issues'])
    def test_highlight_notation(self):
        self.assertEqual(build.highlight_parts('अगर.......... तो........'), ['अगर', 'तो'])
        self.assertEqual(build.highlight_parts('की_होती ....... पाता'), ['की_होती', 'पाता'])
        self.assertEqual(build.highlight_parts('পড়তো__করতো'), [build.clean('পড়তো'), 'করতো'])
        for r in self.morph:
            self.assertEqual(r['highlight'], ', '.join(r['highlights']))
            self.assertNotIn('\n', r['sentence'])
    def test_dependency_repair(self):
        r = next(r for r in self.data['examples'] if r['id'] == 'madhyasthakarta_mar_ex1')
        self.assertEqual([n['id'] for n in r['nodes']], ['1','2','3','4','5'])
        self.assertEqual(r['edges'][2]['head'], '5')
    def test_literal_tex(self):
        result = build.tex(r'\input{secret} & 50% foo\_bar')
        self.assertNotIn(r'\input{secret}', result)
        self.assertIn(r'\&', result)
        self.assertIn(r'50\%', result)
        self.assertIn(r'foo\_bar', result)
        self.assertEqual(build.script_tex('सः खादति।'), r'\san{सः} \san{खादति।}')
    def test_misplaced_example_flagged(self):
        record = next(r for r in self.morph if r['source']['row'] == 124)
        self.assertEqual(record['language'], 'mar')
        self.assertIn('language_script_mismatch', record['issues'])
        self.assertIn('non_latin_transliteration', record['issues'])
    def test_html_anchors_downloads_and_coverage(self):
        parser = SiteParser()
        parser.feed((self.out / 'index.html').read_text())
        self.assertEqual(len(parser.ids), len(set(parser.ids)))
        for r in self.data['examples']:
            self.assertIn(r['id'], parser.ids)
        for link in parser.links:
            if link.startswith('#'):
                self.assertIn(link[1:], parser.ids)
            elif not link.startswith(('https://', 'http://')):
                self.assertTrue((self.out / link).is_file() or (self.out / link / 'index.html').is_file(), link)
    def test_public_contains_no_internal_exports(self):
        self.assertFalse(list(self.out.rglob('*.json')))
        self.assertFalse(list(self.out.rglob('*.xlsx')))
        self.assertFalse(list(self.out.rglob('*.tex')))
        text = (self.out / 'index.html').read_text()
        self.assertNotIn('Data review', text)
        self.assertNotIn('Review:', text)
        self.assertNotIn('TAM-Tags_v2.xlsx', text)
    def test_bold_highlight_in_sentence(self):
        self.assertEqual(build.highlighted_tex('वह पढ़ेगा।', ['पढ़ेगा']), r'\san{वह} \textbf{\san{पढ़ेगा}}\san{।}')
    def test_normalized_workbook(self):
        w = build.openpyxl.load_workbook(self.artifacts / 'TAM-Tags_v2.normalized.xlsx', data_only=True)
        self.assertEqual(w['Tag-Example Sentence'].max_row, len(self.morph) + 1)
        self.assertEqual(w['Tag-List v.2'].max_row, 81)
    def test_latex_record_coverage(self):
        text = (self.artifacts / 'morphology-examples.tex').read_text()
        for r in self.morph:
            self.assertEqual((r'\defineexample{' + r['id'] + '}') in text, bool(r['sentence']))
        self.assertEqual(text.count(r'\defineexample{'), 258)
    def test_determinism(self):
        before = {f: ((self.out if f == 'index.html' else self.artifacts) / f).read_bytes() for f in ['data.json','index.html','morphology-examples.tex','examples.tex','issues.json','corrections.json']}
        subprocess.run([sys.executable, str(HERE / 'build.py'), '--output', str(self.out)], check=True, capture_output=True)
        for filename, value in before.items():
            self.assertEqual(value, ((self.out if filename == 'index.html' else self.artifacts) / filename).read_bytes(), filename)


if __name__ == '__main__':
    unittest.main()
