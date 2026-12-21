#!/usr/bin/env python3
"""Offline release check for the static project discovery pages."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree
import sys

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://rajivbuda.com'
CHECK = ('/', '/work-with-me/', '/about/', '/projects/', '/projects/june/', '/projects/evidence/', '/projects/briefing/', '/404.html')


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.links = []
        self.canonicals = []
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get('id'):
            self.ids[attrs['id']] += 1
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonicals.append(attrs.get('href'))
        attr = {'a': 'href', 'script': 'src', 'img': 'src', 'form': 'action'}.get(tag)
        if attr and attrs.get(attr):
            self.links.append(attrs[attr])
        if tag == 'link' and attrs.get('rel') in ('icon', 'stylesheet', 'preload') and attrs.get('href'):
            self.links.append(attrs['href'])


def resolve(path):
    dest = (ROOT / unquote(path).lstrip('/')).resolve()
    if not dest.is_relative_to(ROOT):
        return None
    if dest.is_dir():
        dest = dest / 'index.html'
    return dest if dest.is_file() else None


def verify():
    failures = []
    targets = {}
    sitemap = [node.text for node in ElementTree.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
    for loc, count in Counter(sitemap).items():
        url = urlsplit(loc or '')
        if (url.scheme, url.netloc) != ('https', 'rajivbuda.com') or url.query or url.fragment or not resolve(url.path):
            failures.append(f'sitemap: invalid or missing page {loc!r}')
        if count > 1:
            failures.append(f'sitemap: duplicate entry {loc!r}')
    for route in CHECK:
        path = resolve(route)
        if path is None:
            failures.append(f'{route}: missing entry page')
            continue
        page = Page(path)
        for value, count in page.ids.items():
            if count != 1:
                failures.append(f'{route}: duplicate id {value}')
        if route != '/404.html':
            if page.canonicals != [ORIGIN + route]:
                failures.append(f'{route}: canonical URL mismatch')
            if sitemap.count(ORIGIN + route) != 1:
                failures.append(f'{route}: sitemap entry missing or duplicated')
        for raw in page.links:
            link = urlsplit(urljoin(ORIGIN + route, raw))
            if (link.scheme, link.netloc) != ('https', 'rajivbuda.com'):
                continue
            target = resolve(link.path)
            if target is None:
                failures.append(f'{route}: missing target {raw}')
            elif link.fragment and target.suffix == '.html':
                if target not in targets:
                    targets[target] = Page(target).ids
                if targets[target][unquote(link.fragment)] != 1:
                    failures.append(f'{route}: missing or ambiguous anchor {raw}')
    return failures


if __name__ == '__main__':
    problems = verify()
    if problems:
        print('\n'.join(problems), file=sys.stderr)
        sys.exit(1)
    print(f'Checked {len(CHECK)} project discovery routes for links, anchors, and canonicals.')
