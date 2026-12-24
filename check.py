"""Check the exact static tree that GitHub Pages serves. No network access."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent / 'docs'


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids = set()
        self.references = []
        self.h1 = 0
        self.feed(path.read_text())
        self.close()
        assert self.h1 == 1, (path, self.h1)

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if 'id' in info:
            name = info['id']
            assert name and name not in self.ids, (self.path, name)
            self.ids.add(name)
        if tag == 'img' and info.get('src'):
            assert all(i in info for i in ('width', 'height', 'alt')), self.path
        if tag == 'h1':
            self.h1 += 1
        for key in ('href', 'src'):
            if info.get(key):
                self.references.append((tag, info[key]))

    def check(self, pages, search):
        for tag, ref in self.references + [('a', entry['href']) for entry in search]:
            url = urlsplit(ref)
            if url.scheme:
                assert tag == 'a' and url.scheme in ('https', 'mailto'), (self.path, ref)
                continue
            assert not url.netloc and '/' not in url.path, (self.path, ref)
            dest = unquote(url.path) or self.path.name
            assert (ROOT / dest).is_file(), (self.path, ref)
            if url.fragment:
                assert dest in pages and unquote(url.fragment) in pages[dest].ids, (self.path, ref)


def main():
    pages = {file.name: Page(file) for file in ROOT.glob('*.html')}
    required = {'index.html', 'php.html', 'go.html'}
    for edition in ('php', 'go'):
        required.update(f'{edition}-{part}.html' for part in ('faq','rules','security','license','releases'))
    assert required <= pages.keys(), sorted(required - pages.keys())
    allowed = {'app.js', 'guide.js', 'style.css', 'guide.css', 'mark.svg', '.nojekyll',
               'overview.png', 'alert-rules.png', 'php-index.js', 'go-index.js'}
    total = 0
    for p in ROOT.iterdir():
        assert p.is_file() and not p.is_symlink() and (p.name in pages or p.name in allowed), p
        if p.suffix != '.png':
            t = p.read_text()
            for pattern in [r"/home/", r"private-candidate-", r"github\.com/[^/\s]+/[a-zA-Z0-9_-]+-dev\b", r"file://"]:
                assert not re.search(pattern, t), (p, pattern)
    for name, page in pages.items():
        page.check(pages, [])
        total += len(page.references)
    for edition in ('php','go'):
        intro = (ROOT / f'{edition}.html').read_text()
        assert ('composer require correlateops/laravel-php' if edition == 'php' else 'go get github.com/correlateops/laravel-go@v') in intro
        index = (ROOT / f'{edition}-index.js').read_text()
        entries = json.loads(index.split(' = ',1)[1].strip().removesuffix(';'))
        assert {urlsplit(i['href']).path for i in entries} == {n for n in pages if n.startswith(edition)}
        assert all(i['text'] and i['title'] for i in entries)
        pages[f'{edition}.html'].check(pages, entries)
        print(f'{edition}: {len(entries)} search destinations verified')
    print(f'{len(pages)} pages, {total} link and asset references verified')


if __name__ == '__main__':
    main()
