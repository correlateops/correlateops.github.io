"""Check the exact static tree that GitHub Pages serves. No network access."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent / 'docs'


INSTALL = {
    'php': 'composer require correlateops/laravel-php',
    'go': 'go get github.com/correlateops/laravel-go@v0.1.1',
    'rust': 'cargo add correlateops-laravel-rust@0.1.0',
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids = set()
        self.references = []
        self.h1 = 0
        self.switcher = {}
        self.in_switcher = False
        self.options = []
        self.feed(path.read_text())
        self.close()
        assert self.h1 == 1, (path, self.h1)

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if tag == 'nav' and 'selector' in info.get('class', '').split():
            self.in_switcher = True
        if tag == 'a' and self.in_switcher:
            edition = info['href'].split('.')[0].split('-')[0]
            assert edition not in self.switcher, (self.path, edition)
            self.switcher[edition] = info.get('aria-current')
        if tag == 'input' and info.get('name') == 'framework':
            self.options.append(info['value'])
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

    def handle_endtag(self, tag):
        if tag == 'nav':
            self.in_switcher = False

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
    required = {'index.html', 'rust-capture.html', 'rust-incidents.html', 'rust-notifications.html',
                'rust-diagnostics.html', 'rust-upgrade.html'}
    for edition in INSTALL:
        required.add(f'{edition}.html')
        required.update(f'{edition}-{part}.html' for part in ('faq','rules','security','license','releases'))
    assert required <= pages.keys(), sorted(required - pages.keys())
    allowed = {'app.js', 'guide.js', 'style.css', 'guide.css', 'mark.svg', '.nojekyll',
               'overview.png', 'alert-rules.png', 'slow-requests.png'}
    allowed.update(f'{edition}-index.js' for edition in INSTALL)
    assert pages['index.html'].options == list(INSTALL)
    total = 0
    for p in ROOT.iterdir():
        assert p.is_file() and not p.is_symlink() and (p.name in pages or p.name in allowed), p
        if p.suffix != '.png':
            t = p.read_text()
            for pattern in [r"/home/", r"private-candidate-", r"github\.com/[^/\s]+/[a-zA-Z0-9_-]+-dev\b", r"file://"]:
                assert not re.search(pattern, t), (p, pattern)
    for name, page in pages.items():
        if name != 'index.html':
            current = name.split('.')[0].split('-')[0]
            expected = {key: 'page' if key == current else None for key in INSTALL}
            assert current in INSTALL and page.switcher == expected, (name, page.switcher)
        page.check(pages, [])
        total += len(page.references)
    for edition, command in INSTALL.items():
        intro = (ROOT / f'{edition}.html').read_text()
        assert command in intro and 'id="installation"' in intro
        if edition == 'rust':
            for value in ('slow-requests.png', 'id="first-alert"', 'CorrelateOpsServiceProvider',
                          'https://crates.io/crates/correlateops-laravel-rust',
                          'https://docs.rs/correlateops-laravel-rust/0.1.0/'):
                assert value in intro, value
        index = (ROOT / f'{edition}-index.js').read_text()
        entries = json.loads(index.split(' = ',1)[1].strip().removesuffix(';'))
        assert {urlsplit(i['href']).path for i in entries} == {n for n in pages if n.startswith(edition)}
        assert all(i['text'] and i['title'] for i in entries)
        pages[f'{edition}.html'].check(pages, entries)
        print(f'{edition}: {len(entries)} search destinations verified')
    print(f'{len(pages)} pages, {total} link and asset references verified')


if __name__ == '__main__':
    main()
