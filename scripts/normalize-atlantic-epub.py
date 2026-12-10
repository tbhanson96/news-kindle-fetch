"""Repair Calibre's empty final article navigation link in EPUB 3 output."""
import os
import sys
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ET.register_namespace('', 'http://www.w3.org/1999/xhtml')
ET.register_namespace('epub', 'http://www.idpf.org/2007/ops')


def normalize(path):
    fd, temporary = tempfile.mkstemp(suffix='.epub', dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    count = 0
    try:
        with ZipFile(path) as source, ZipFile(temporary, 'w') as target:
            for info in source.infolist():
                data = source.read(info.filename)
                if info.filename.endswith(('.html', '.xhtml')):
                    root = ET.fromstring(data)
                    changed = False
                    for a in root.iter('{http://www.w3.org/1999/xhtml}a'):
                        if a.get('rel') == 'articlenextlink' and not a.get('href'):
                            a.tag = '{http://www.w3.org/1999/xhtml}span'
                            del a.attrib['rel']
                            changed = True
                            count += 1
                    if changed:
                        data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
                target.writestr(info, data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return count


if __name__ == '__main__':
    print('Normalized empty article navigation links:', normalize(sys.argv[-1]))
