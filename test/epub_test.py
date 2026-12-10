import importlib.util
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from xml.etree import ElementTree as ET

spec = importlib.util.spec_from_file_location('normalizer', Path(__file__).resolve().parents[1] / 'scripts/normalize-atlantic-epub.py')
normalizer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(normalizer)


class NormalizeTest(unittest.TestCase):
    def test_repairs_only_empty_next_links_and_preserves_epub_packaging(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'book.epub'
            html = b'<html xmlns="http://www.w3.org/1999/xhtml"><body><a rel="articlenextlink"/> | <a href="next.html" rel="articlenextlink">Next</a><a id="target"/>Text</body></html>'
            with ZipFile(path, 'w') as z:
                z.writestr('mimetype', 'application/epub+zip', compress_type=ZIP_STORED)
                z.writestr('article.html', html)
                z.writestr('image.png', b'unchanged')
            self.assertEqual(normalizer.normalize(path), 1)
            with ZipFile(path) as z:
                self.assertEqual(z.infolist()[0].filename, 'mimetype')
                self.assertEqual(z.infolist()[0].compress_type, ZIP_STORED)
                self.assertEqual(z.read('image.png'), b'unchanged')
                root = ET.fromstring(z.read('article.html'))
                self.assertEqual(root.find('.//{*}span').tail, ' | ')
                self.assertIsNotNone(root.find('.//{*}a[@href="next.html"]'))
                self.assertIsNotNone(root.find('.//{*}a[@id="target"]'))
            self.assertEqual(normalizer.normalize(path), 0)
