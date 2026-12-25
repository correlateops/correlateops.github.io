"""Build the static CorrelateOps site from pinned public releases."""
import argparse
import html
import json
from pathlib import Path
import posixpath
import re
from string import Template
import subprocess
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'src'
OUT = ROOT / 'docs'
EDITIONS = {
    'php': ('Laravel PHP', 'v0.1.2', '97fa6931ad22693a4dd90df65cd93c673f2d9c2d368113a8d780916714dfc916'),
    'go': ('Laravel Go', 'v0.1.1', 'aea41fe4d4dc8114dc6e3cfae84e375cefeeaae263b2158630653b96367c2adf'),
    'rust': ('Laravel Rust', 'v0.1.0', '1f099284aed18f8bd769a6bca39106a1a38104bdf359031f0fbb583bc1140b1c'),
}
# Keys that also occur in other editions link to the corresponding chapter.
# Each part after the first starts at an exact heading in the public document.
CHAPTERS = {
    'php': [
        ('README.md', [('', 'Quick start')]),
        ('INSTALL.md', [
            ('setup', 'Installation options'),
            ('storage', 'Database and schema', 'Install all local features on a new host'),
            ('settings', 'Settings and workers', 'Configure monitoring in the dashboard'),
            ('retention', 'Retention', 'Retention and failure behavior'),
            ('dashboard', 'Dashboard access', 'Enable the dashboard'),
            ('investigation', 'Investigate events', 'Reading the dashboard'),
            ('signals', 'Scheduled detection', 'Detect recurring exceptions'),
            ('rules', 'Alerts and rules', 'Manage local Alerts'),
            ('notifications', 'Notifications', 'Send Alert notifications'),
            ('incidents', 'Incident management', 'Manage local Incidents'),
            ('remote', 'Remote reporting', 'Connect to a remote Event Source'),
        ]),
        ('docs/reporting.md', [
            ('capture','Capture and sampling'),
            ('collectors','Collectors','Automatic Laravel logs'),
            ('delivery','Delivery and retries','Optional encrypted database queue'),
        ]),
        ('docs/data-inventory.md', [('privacy','Data inventory')]),
        ('docs/upgrade.md', [('upgrade','Upgrades')]),
        ('docs/uninstall.md', [('removal','Removal')]),
        ('CONTRIBUTING.md', [('feedback','Give feedback')]),
    ],
    'go': [
        ('README.md', [('', 'Quick start'), ('notifications','Notifications', 'Choose notification channels')]),
        ('docs/database-compatibility.md', [('storage','Database support')]),
        ('docs/capture.md', [('capture','Capture and investigation')]),
        ('docs/rules.md', [('rules','Alerts and incidents')]),
        ('docs/queued-delivery.md', [('delivery','Queue workers')]),
        ('docs/webhook-delivery.md', [('webhooks','Webhooks')]),
        ('docs/upgrade.md', [('upgrade','Upgrades')]),
        ('docs/removal.md', [('removal','Removal')]),
    ],
    'rust': [
        ('README.md', [
            ('', 'Quick start'),
            ('incidents', 'Incident management', 'Resolve an incident'),
            ('capture', 'Capture and investigation', 'Trace a slow operation'),
        ]),
        ('INSTALL.md', [('setup', 'Installation steps'), ('upgrade', 'Upgrades', 'Update a populated trial')]),
        ('docs/compatibility.md', [('storage', 'Compatibility and databases')]),
        ('docs/rules.md', [('rules', 'Alerts and rules'), ('notifications', 'Notifications', 'Choose a destination')]),
        ('docs/operations.md', [
            ('settings', 'Settings and access'),
            ('signals', 'Scheduled detection', 'Scheduler'),
            ('retention', 'Retention', 'Retention and archives'),
            ('delivery', 'Queued capture', 'Optional queued capture'),
            ('diagnostics', 'Health and troubleshooting', 'Diagnose a problem'),
        ]),
    ],
}
ORDER = {
    'php': [('Get started', ['', 'setup', 'storage', 'settings', 'dashboard']),
            ('Monitor', ['investigation', 'capture','collectors','signals','rules','notifications','incidents']),
            ('Operate', ['retention','privacy','delivery','remote','upgrade','removal'])],
    'go': [('Get started', ['', 'storage']), ('Monitor', ['capture','rules','notifications']),
           ('Operate', ['delivery','webhooks','upgrade','removal'])],
    'rust': [('Get started', ['', 'setup', 'storage', 'settings']),
             ('Monitor', ['capture', 'rules', 'signals', 'notifications', 'incidents']),
             ('Operate', ['delivery', 'retention', 'diagnostics', 'upgrade'])],
}
COMMON = [('faq','Common questions'),('releases','Release notes'),('security','Security'),('license','License')]
MATCH = {
    'setup':'', 'settings':'capture', 'dashboard':'', 'investigation':'capture',
    'signals':'rules', 'incidents':'rules', 'webhooks':'notifications',
    'collectors':'capture', 'privacy':'capture','retention':'capture',
}
# Release image, intrinsic dimensions, position in the quick start and accessible description.
PREVIEWS = {
    'php': ('overview.png', 2700, 2020, 'investigate-a-slow-checkout',
            'Two checkout incidents and a day of monitoring activity in the PHP dashboard.'),
    'go': ('alert-rules.png', 1360, 960, 'investigate-a-slow-checkout',
           'The Go dashboard with distinct alert rules for exceptions, database queries and response times.'),
    'rust': ('slow-requests.png', 1280, 920, 'first-alert',
             'The Rust dashboard compares 235 slow requests across four routes. Checkout has the highest P95.'),
}
MD = MarkdownIt('commonmark', {'html':False}).enable('table')
escape = html.escape


def read_public(repo, revision, path):
    return subprocess.check_output(['git', '-C', str(repo), 'show', f'{revision}:{path}'])


def filename(edition, key):
    return edition + (('-'+key) if key else '') + '.html'


def blocks(t):
    return re.sub(r'\s+', ' ', re.sub('[*_]' + r'(?=\s|$)', '', t.replace('~','').replace(chr(96),''))).strip()


def slug(title):
    return re.sub(r'[^\w -]', '', title.lower()).replace(' ', '-')


def split_document(edition, doc, text, parts):
    text = re.sub(r'^# .*\n', '', text.lstrip(), count=1).strip()
    if doc == 'README.md':
        intro, rest = text.split('## Installation\n',1)
        overview = next(line for line in intro.splitlines() if line.startswith('**'))
        if edition == 'rust':
            version = EDITIONS[edition][1].removeprefix('v')
            overview += ('\n\n[View on crates.io](https://crates.io/crates/correlateops-laravel-rust)'
                         f' · [Rust API reference](https://docs.rs/correlateops-laravel-rust/{version}/)')
        text = overview+'\n\n## Installation\n'+rest
    positions = [0]
    for key, title, first in parts[1:]:
        found = re.search('^#{2,3} '+re.escape(first)+'$', text, flags=re.MULTILINE)
        if not found or found.start() <= positions[-1]:
            raise ValueError(f'Check the {doc} chapter boundary for {title}')
        positions.append(found.start())
    for i, part in enumerate(parts):
        section = text[positions[i]:positions[i+1] if i+1 < len(parts) else None].strip()
        section = re.sub(r'^#### ', '### ', section, flags=re.MULTILINE)
        if section.startswith('### '):
            section = re.sub(r'^### ', '## ',section,flags=re.MULTILINE)
        yield part[0], part[1], section


def collect(edition, repo):
    product, version, revision = EDITIONS[edition]
    pages, urls = {}, {}
    image = PREVIEWS[edition][0]
    (OUT/image).write_bytes(read_public(repo, revision, 'docs/images/'+image))
    other_docs = [('faq.md',[COMMON[0]]), ('CHANGELOG.md',[COMMON[1]]),
                  ('SECURITY.md',[COMMON[2]]), ('LICENSE',[COMMON[3]])]
    for doc, parts in CHAPTERS[edition]+other_docs:
        if doc == 'faq.md':
            text = (SRC/(edition+'-faq.md')).read_text()
        else:
            text = read_public(repo, revision, doc).decode().replace('\r\n','\n')
        if doc == 'CHANGELOG.md':
            first = re.search(r'^## (\S+)', text, re.M)
            if not first or first[1].removeprefix('v') != version.removeprefix('v'):
                raise ValueError(f'Check {product} changelog against {version}')
        urls[doc] = filename(edition,parts[0][0])
        if doc == 'LICENSE':
            pages['license'] = {'doc':doc, 'title':'License', 'sections':[], 'tokens':[], 'raw':text}
            continue
        seen = set()
        for key, name, section in split_document(edition,doc,text,parts):
            tokens = MD.parse(section)
            sections = []
            for i, token in enumerate(tokens):
                if token.type != 'heading_open':
                    continue
                title = blocks(tokens[i+1].content)
                target = slug(title)
                number = 0
                while target in seen:
                    number += 1
                    target = slug(title)+'-'+str(number)
                seen.add(target)
                token.attrSet('id',target)
                urls[doc+'#'+target] = filename(edition,key)+'#'+target
                sections.append((title,target))
            pages[key] = dict(doc=doc,title=name,sections=sections,tokens=tokens)
    return pages, urls


def remap(edition, doc, href, urls):
    u = urlsplit(href)
    if u.scheme in ('https','mailto'):
        return href
    if u.scheme or u.netloc:
        raise ValueError(href)
    path = posixpath.normpath(posixpath.join(posixpath.dirname(doc),u.path)) if u.path else doc
    if path.startswith('database/migrations/'):
        return 'https://github.com/correlateops/laravel-'+edition+'/blob/'+EDITIONS[edition][1]+'/'+path
    url = path+('#'+unquote(u.fragment) if u.fragment else '')
    if url not in urls:
        raise ValueError(f'Unresolved link from {doc} to {url}')
    return urls[url]


def article(edition, key, page, urls, index):
    name, file = page['title'], filename(edition,key)
    if 'raw' in page:
        index.append(dict(title=name,chapter=name,href=file,text='CorrelateOps Community License and usage terms'))
        return '<div class="license">'+escape(page['raw'])+'</div>'
    active = dict(title=name,chapter=name,href=file,text=name)
    index.append(active)
    tokens = page['tokens']
    for i, token in enumerate(tokens):
        if token.type == 'heading_open':
            label = blocks(tokens[i+1].content)
            active = dict(title=label,chapter=name,href=file+'#'+token.attrGet('id'),text='')
            index.append(active)
        if token.type in ('inline', 'fence'):
            active['text'] = (active['text']+' '+blocks(token.content)).strip()
        for item in token.children or []:
            if item.type == 'link_open':
                item.attrSet('href', remap(edition,page['doc'],item.attrGet('href'),urls))
    rendered = MD.renderer.render(tokens, MD.options, {})
    rendered = rendered.replace('<table>', '<div class="table" tabindex="0" role="region" aria-label="Reference table"><table>').replace('</table>', '</table></div>')
    rendered = rendered.replace('<pre>', '<pre tabindex="0">')
    if not key:
        img, width, height, before, alt = PREVIEWS[edition]
        alt = escape(alt)
        figure = (f'<figure><a href="{img}" aria-label="View full size. {alt}">'
                  f'<img src="{img}" alt="{alt}" loading="lazy" width="{width}" height="{height}"></a>'
                  '<figcaption>Sample data. Select the image to see the full dashboard.</figcaption></figure>')
        heading = f'<h2 id="{before}">'
        if rendered.count(heading) != 1:
            raise ValueError(f'Check {edition} screenshot position before {before}')
        rendered = rendered.replace(heading, figure + heading)
    return rendered


def navlink(href, title, current=False):
    selected = ' aria-current="page"' if current else ''
    return f'<a href="{escape(href)}"{selected}>{escape(title)}</a>'


def menu(edition, key, pages, groups):
    return ''.join(
        '<section><h2>'+label+'</h2>'+''.join(
            navlink(filename(edition,section),pages[section]['title'],section==key) for section in members
        )+'</section>' for label,members in groups
    )


def alternate(edition,key,other):
    if edition == other or key in {part[0] for _,parts in CHAPTERS[other] for part in parts} | {k for k,_ in COMMON}:
        return filename(other,key)
    return filename(other,MATCH.get(key,''))


def build(edition, repo):
    product, version, revision = EDITIONS[edition]
    pages, urls = collect(edition, repo)
    groups = ORDER[edition] + [('Reference', ['faq','releases','security','license']+(['feedback'] if edition=='php' else []))]
    order = [k for label,group in groups for k in group]
    assert set(order)==set(pages)
    template = Template((SRC/'guide.html').read_text())
    index = []
    for pos,key in enumerate(order):
        page = pages[key]
        title = page['title']
        document = article(edition, key, page, urls, index)
        products = ''.join(navlink(alternate(edition, key, e), label.removeprefix('Laravel '), e == edition)
                           for e, (label, *_) in EDITIONS.items())
        sections = ''
        if page['sections']:
            sections = '<h2>On this page</h2>'+''.join(navlink('#'+anchor,label) for label,anchor in page['sections'])
        pager = ''
        for neighbor,action in ((pos-1,'Previous'),(pos+1,'Next')):
            if 0 <= neighbor < len(order):
                other = order[neighbor]
                pager += (f'<a href="{filename(edition,other)}"><span>{action}</span>'
                          f'{escape(pages[other]["title"])}</a>')
        summary = f'{title} for CorrelateOps on {product} {version}.'
        lead = re.search('<p>(.*?)</p>',document,re.S)
        if lead:
            excerpt = html.unescape(re.sub(r'<[^>]+>', '', lead[1])).split('. ')[0]
            if len(excerpt) <= 165 and not excerpt.endswith('…'):
                summary += ' '+excerpt.rstrip('.')+'.'
        result = template.substitute(
            summary=escape(summary),edition=edition,version=version,product=product,title=escape(title),
            repository='https://github.com/correlateops/laravel-'+edition,
            navigation=menu(edition,key,pages,groups),products=products,body=document,
            pager=pager,sections=sections,
        )
        (OUT / filename(edition,key)).write_text(result)
    data = json.dumps(index, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    (OUT / (edition+'-index.js')).write_text('const entries = '+data+';\n')
    print(product,version,len(pages),'pages')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for edition in EDITIONS:
        parser.add_argument('--'+edition,required=True,type=Path,help='Path to a public release Git checkout')
    repos = vars(parser.parse_args())
    OUT.mkdir(exist_ok=True)
    (OUT/'.nojekyll').touch()
    for path in ('index.html','app.js','style.css','guide.css','guide.js','mark.svg'):
        (OUT/path).write_bytes((SRC/path).read_bytes())
    for edition,repo in repos.items():
        build(edition,repo)


if __name__ == '__main__':
    main()
