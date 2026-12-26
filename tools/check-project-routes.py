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
CHECK = ('/', '/work-with-me/', '/about/', '/technology/', '/playbook/', '/destination/',
         '/projects/', '/projects/june/', '/projects/evidence/', '/projects/briefing/',
         '/projects/polar-orca/', '/projects/account-brief/', '/404.html')
RETIRED = {
    '/projects/account-brief/': ('/projects/', '/projects/#project-account-brief'),
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.links = []
        self.canonicals = []
        self.refresh = []
        self.robots = []
        self.lang = None
        self.h1 = 0
        self.mains = 0
        self.titles = 0
        self.missing_alt = 0
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'html':
            self.lang = attrs.get('lang')
        if tag == 'h1':
            self.h1 += 1
        if tag == 'main':
            self.mains += 1
        if tag == 'title':
            self.titles += 1
        if tag == 'img' and 'alt' not in attrs:
            self.missing_alt += 1
        if tag == 'meta':
            if attrs.get('name', '').lower() == 'robots':
                self.robots.append(attrs.get('content', '').lower())
            if attrs.get('http-equiv', '').lower() == 'refresh':
                self.refresh.append(attrs.get('content', ''))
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
        if not page.lang or page.h1 != 1 or page.mains != 1 or page.titles != 1 or page.missing_alt:
            failures.append(f'{route}: require language, one h1/main/title and image alt attributes')
        if route in RETIRED:
            canonical, redirect = RETIRED[route]
            if page.canonicals != [ORIGIN + canonical]:
                failures.append(f'{route}: retired canonical URL mismatch')
            if ORIGIN + route in sitemap:
                failures.append(f'{route}: retired noindex page must not appear in sitemap')
            if not any('noindex' in value.split(',') for value in page.robots):
                failures.append(f'{route}: retired page must remain noindex')
            if page.refresh != ['0;url=' + redirect]:
                failures.append(f'{route}: retired bookmark must redirect to archived entry')
            if redirect not in page.links:
                failures.append(f'{route}: missing accessible fallback link')
        elif route != '/404.html':
            if page.canonicals != [ORIGIN + route]:
                failures.append(f'{route}: canonical URL mismatch')
            if sitemap.count(ORIGIN + route) != 1:
                failures.append(f'{route}: sitemap entry missing or duplicated')
            if page.refresh:
                failures.append(f'{route}: active page must not silently redirect')
        for raw in page.links:
            link = urlsplit(urljoin(ORIGIN + route, raw))
            # A known private implementation repo is not a public source.
            # Keep the public case study and evidence available without login.
            if link.netloc == 'github.com' and link.path.lower().startswith('/maxrajiv-buda/juniper-agent/'):
                failures.append(f'{route}: public link points to a private implementation repository')
            if (link.scheme, link.netloc) != ('https', 'rajivbuda.com'):
                continue
            if route not in RETIRED and link.path in RETIRED:
                failures.append(f'{route}: directs visitors to retired page {raw}')
            target = resolve(link.path)
            if target is None:
                failures.append(f'{route}: missing target {raw}')
            elif link.fragment and target.suffix == '.html':
                if target not in targets:
                    targets[target] = Page(target).ids
                if targets[target][unquote(link.fragment)] != 1:
                    failures.append(f'{route}: missing or ambiguous anchor {raw}')
    # Keep the customer-facing evidence reachable in both directions.
    directory = resolve('/projects/')
    evidence = resolve('/projects/evidence/')
    if directory and evidence:
        directory_page, evidence_page = Page(directory), Page(evidence)
        for card, project in (('quaytrail-evidence', 'project-quaytrail'),
                              ('hireon-evidence', 'project-hireonai')):
            if '/projects/evidence/#' + card not in directory_page.links:
                failures.append(f'project directory: missing evidence link {card}')
            if evidence_page.ids[card] != 1 or '/projects/#' + project not in evidence_page.links:
                failures.append(f'evidence: missing card or return link {card}')
    return failures


if __name__ == '__main__':
    problems = verify()
    if problems:
        print('\n'.join(problems), file=sys.stderr)
        sys.exit(1)
    print(f'Checked {len(CHECK)} project discovery routes for links, anchors, canonicals, accessible landmarks, and retired routes.')
