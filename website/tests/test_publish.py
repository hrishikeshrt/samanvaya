import importlib.util
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urljoin, urlparse, unquote

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('copy_site', HERE / 'copy_site.py')
copy_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(copy_module)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ['a','script','link','img']:
            value = attrs.get('src') or attrs.get('href')
            if value:
                self.references.append(value)


class PublishTests(unittest.TestCase):
    def test_public_site_portable_under_project_prefix(self):
        root = HERE / 'dist'
        self.assertTrue((root / '.nojekyll').is_file())
        prefix = '/some-project/'
        for path in root.rglob('*.html'):
            parser = Links()
            parser.feed(path.read_text())
            base = 'https://example.test' + prefix + path.relative_to(root).as_posix()
            for reference in parser.references:
                resolved = urlparse(urljoin(base, reference))
                if resolved.netloc != 'example.test':
                    continue
                self.assertTrue(resolved.path.startswith(prefix), reference)
                relative = unquote(resolved.path[len(prefix):])
                target = root / relative
                self.assertTrue(target.is_file() or (target / 'index.html').is_file(), str(target))
    def test_copy_excludes_private_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'dist'
            destination = Path(tmp) / 'docs'
            source.mkdir()
            for name in copy_module.ROOT_ASSETS:
                (source / name).write_text('public')
            (source / 'data.json').write_text('private')
            with self.assertRaises(ValueError):
                copy_module.copy_site(source, destination)
            self.assertFalse(destination.exists())
    def test_copy_preserves_migrated_tutorial(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, destination = Path(tmp) / 'dist', Path(tmp) / 'docs'
            source.mkdir()
            for name in copy_module.ROOT_ASSETS:
                (source / name).write_text('public')
            (source / 'tutorial').mkdir()
            (source / 'tutorial/index.html').write_text(copy_module.BRIDGE_MARKER)
            (destination / 'tutorial').mkdir(parents=True)
            (destination / 'tutorial/index.html').write_text('Migrated tutorial')
            (destination / 'tutorial/chapter.html').write_text('Chapter')
            copy_module.copy_site(source, destination)
            self.assertEqual((destination / 'tutorial/index.html').read_text(), 'Migrated tutorial')
            self.assertTrue((destination / 'tutorial/chapter.html').exists())
            self.assertEqual((destination / 'index.html').read_text(), 'public')


if __name__ == '__main__':
    unittest.main()
