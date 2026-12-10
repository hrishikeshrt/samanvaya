from collections import Counter
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from consolidated import read_consolidated


class ConsolidatedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tags, cls.examples = read_consolidated(HERE / 'paper/consolidated.tex')
    def test_complete_inventories(self):
        self.assertEqual(Counter(t['category'] for t in self.tags),
                         {'Sentence Meaning':8,'Sentence Structure':3,'Voice':3,'Token Type':5})
        self.assertEqual(len({(t['kind'],t['id']) for t in self.tags}),19)
    def test_sentence_sample_annotations(self):
        records = [r for r in self.examples if r['kind']=='sentence']
        self.assertEqual({r['code'] for r in records}, {'hetumad-vakya','mishra-vakya','kartr-vachya'})
        self.assertTrue(all(r['language']=='hin' and r['level']=='Sentence' for r in records))
    def test_token_sample_highlights(self):
        records = {r['tag']:r for r in self.examples if r['kind']=='token'}
        self.assertEqual(records['नामवत्']['highlights'], ['अच्छे_से','तो','अच्छा','काम'])
        self.assertEqual(records['क्रियापद']['highlights'], ['पढ़ोगे','मिलेगा'])
        self.assertTrue(all(h in r['sentence'] for r in records.values() for h in r['highlights']))
    def test_unsupported_source_changes_fail_explicitly(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'consolidated.tex'
            path.write_text((HERE / 'paper/consolidated.tex').read_text().replace(r'\subsection{Voice}',r'\subsection{Renamed}'))
            with self.assertRaisesRegex(ValueError,'Missing consolidated section: Voice'):
                read_consolidated(path)
    def test_descriptions_remain_literal_data(self):
        record = next(t for t in self.tags if t['tag']=='नामवत्')
        self.assertIn('nominal and indeclinable',record['description'])
        self.assertIn('finite verbal inflection',record['description'])
        self.assertTrue(all(t['source']['line']>0 for t in self.tags))


if __name__ == '__main__':
    unittest.main()
