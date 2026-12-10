import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('paper_inventory', HERE / 'paper/inventory.py')
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


class PaperInventoryTests(unittest.TestCase):
    def test_counts_follow_consolidated_classification(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'inventory.tex'
            counts = inventory.generate_inventory(output_path=path)
            self.assertEqual(counts, dict(dependencyTagCount=64,morphologyTagCount=72,
                sentenceTagCount=14,tokenTypeCount=5,sentenceMeaningCount=8,
                sentenceStructureCount=3,voiceTagCount=3,tamValueCount=26,morphValueCount=46))
            self.assertIn('Source SHA-256:',path.read_text())
    def test_paper_counts_update_when_inventory_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'consolidated.tex'
            original = (HERE / 'paper/consolidated.tex').read_text()
            source.write_text(original.replace(r'\dv{उक्ति} & Quoted Utterance\\',
                r'\dv{उक्ति} & Quoted Utterance\\' + '\n' + r'\dv{नवसम्बन्ध} & Test relation\\'))
            counts = inventory.generate_inventory(source,Path(folder)/'inventory.tex')
            self.assertEqual(counts['dependencyTagCount'],65)
            self.assertEqual(counts['morphologyTagCount'],72)


if __name__ == '__main__':
    unittest.main()
