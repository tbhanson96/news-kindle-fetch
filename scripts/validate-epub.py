#!/usr/bin/env python3
"""Validate EPUB packaging, XML and local manifest/spine references (no network)."""
import posixpath
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

with ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None, 'Corrupt ZIP member'
    first = z.infolist()[0]
    assert first.filename == 'mimetype' and first.compress_type == ZIP_STORED
    assert z.read('mimetype') == b'application/epub+zip'
    container = ET.fromstring(z.read('META-INF/container.xml'))
    opf_path = container.find('.//{*}rootfile').attrib['full-path']
    opf = ET.fromstring(z.read(opf_path))
    assert 'The Atlantic' in ''.join(opf.find('{*}metadata').itertext())
    manifest = {i.attrib['id']: i for i in opf.findall('{*}manifest/{*}item')}
    html_files = []
    for item in manifest.values():
        href = urlsplit(item.attrib['href'])
        if href.scheme:
            continue
        member = posixpath.normpath(posixpath.join(posixpath.dirname(opf_path), unquote(href.path)))
        data = z.read(member)
        if item.attrib['media-type'] in ('application/xhtml+xml', 'application/x-dtbncx+xml', 'image/svg+xml'):
            root = ET.fromstring(data)
            if item.attrib['media-type'] == 'application/xhtml+xml':
                html_files.append((member, root))
    spine = opf.findall('{*}spine/{*}itemref')
    assert spine and all(i.attrib['idref'] in manifest for i in spine)
    articles = [(p, len(' '.join(root.itertext()).split())) for p, root in html_files if '/article_' in p]
    substantive = [(p, n) for p, n in articles if n >= 200]
    assert substantive, 'No substantive article bodies (at least 200 words)'
    print(f'Valid EPUB structure: {len(manifest)} manifest entries, {len(spine)} spine entries, {len(articles)} article pages, {len(substantive)} with >=200 words')
    print('Article word counts:', [n for _, n in articles])
