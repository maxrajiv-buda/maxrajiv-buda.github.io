#!/usr/bin/env python3
"""Offline release check for the static project discovery pages."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://rajivbuda.com'
CHECK = ('/', '/work-with-me/', '/about/', '/technology/', '/playbook/', '/destination/',
         '/projects/', '/projects/june/', '/projects/evidence/', '/projects/briefing/',
         '/projects/polar-orca/', '/projects/account-brief/', '/404.html',
         '/projects/quaytrail/', '/projects/gatepulse/', '/projects/hireonai/')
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
        self.description = []
        self.social_url = []
        self.social_title = []
        self.social_description = []
        self.social_image = []
        self.videos = []
        self.pilot_fields = []
        self.pilot_actions = []
        self.pilot_checks = 0
        self.pilot_calculators = 0
        self.form_count = 0
        self.jsonld = []
        self._ld_buffer = None
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if 'data-pilot-estimator' in attrs:
            self.pilot_calculators += 1
        if 'data-field' in attrs:
            self.pilot_fields.append(attrs['data-field'])
        if 'data-action' in attrs:
            self.pilot_actions.append((attrs['data-action'], attrs.get('type')))
        if tag == 'input' and attrs.get('type') == 'checkbox' and attrs.get('id', '').startswith('pilot-check-'):
            self.pilot_checks += 1
        if tag == 'form':
            self.form_count += 1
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
            if attrs.get('name', '').lower() == 'description':
                self.description.append(attrs.get('content', ''))
            if attrs.get('property') == 'og:url':
                self.social_url.append(attrs.get('content', ''))
            if attrs.get('property') == 'og:title':
                self.social_title.append(attrs.get('content', ''))
            if attrs.get('property') == 'og:description':
                self.social_description.append(attrs.get('content', ''))
            if attrs.get('property') == 'og:image':
                self.social_image.append(attrs.get('content', ''))
            if attrs.get('name', '').lower() == 'robots':
                self.robots.append(attrs.get('content', '').lower())
            if attrs.get('http-equiv', '').lower() == 'refresh':
                self.refresh.append(attrs.get('content', ''))
        if attrs.get('id'):
            self.ids[attrs['id']] += 1
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonicals.append(attrs.get('href'))
        if tag == 'script' and attrs.get('type') == 'application/ld+json':
            self._ld_buffer = []
        if tag == 'video':
            self.videos.append(attrs)
            if attrs.get('poster'):
                self.links.append(attrs['poster'])
        attr = {'a': 'href', 'script': 'src', 'img': 'src', 'form': 'action', 'video': 'src', 'source': 'src', 'track': 'src'}.get(tag)
        if attr and attrs.get(attr):
            self.links.append(attrs[attr])
        if tag == 'link' and attrs.get('rel') in ('icon', 'stylesheet', 'preload') and attrs.get('href'):
            self.links.append(attrs['href'])


    def handle_data(self, data):
        if self._ld_buffer is not None:
            self._ld_buffer.append(data)

    def handle_endtag(self, tag):
        if tag == 'script' and self._ld_buffer is not None:
            try:
                self.jsonld.append(json.loads(''.join(self._ld_buffer)))
            except ValueError:
                self.jsonld.append(None)
            self._ld_buffer = None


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
    contact = 'rajiv@rajivbuda.com'
    for public in [*ROOT.rglob('*.html'), *(ROOT / 'assets').glob('*.js'), ROOT / 'README.md']:
        source = public.read_text(encoding='utf-8')
        if re.search(r'(?i)maxrajiv2?@gmail\.com', unquote(source)):
            failures.append(f'{public.relative_to(ROOT)}: personal contact address remains')
        for _, recipient in re.findall(r'(?i)(mailto:)([^?\"\s<>()\]\[]+)', source):
            if unquote(recipient).lower() != contact:
                failures.append(f'{public.relative_to(ROOT)}: non-business mailto recipient')
    home_page, quaytrail_page = Page(ROOT / 'index.html'), Page(ROOT / 'projects/quaytrail/index.html')
    if '/projects/quaytrail/' not in home_page.links:
        failures.append('homepage: missing direct Quaytrail discovery link')
    if 'https://solar-operations-crm-pilot.onrender.com' not in quaytrail_page.links or '#demo' not in quaytrail_page.links:
        failures.append('Quaytrail: missing hosted demo or recorded fallback')
    if not any(url.startswith('mailto:' + contact) for url in quaytrail_page.links):
        failures.append('Quaytrail: missing business enquiry link')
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
    # Product discovery pages must remain indexable and connected to the portfolio.
    pilot = ('quaytrail', 'gatepulse', 'hireonai')
    directory = resolve('/projects/')
    home = resolve('/')
    if directory and home:
        directory_page, home_page = Page(directory), Page(home)
        if '/projects/#pilot-products' not in home_page.links or directory_page.ids['pilot-products'] != 1:
            failures.append('missing homepage to product evaluation directory journey')
        for product in pilot:
            route = f'/projects/{product}/'
            target = resolve(route)
            if route not in directory_page.links or not target:
                failures.append(f'{route}: missing directory discovery link or route')
                continue
            page = Page(target)
            if page.description != page.social_description or len(page.description) != 1 or not page.description[0].strip():
                failures.append(f'{route}: missing or inconsistent page description')
            if page.social_url != [ORIGIN + route] or len(page.social_title) != 1 or not page.social_title[0].strip():
                failures.append(f'{route}: missing social metadata')
            if any('noindex' in value.lower() for value in page.robots):
                failures.append(f'{route}: product discovery page must be indexable')
            expected_videos = 2 if product == 'hireonai' else 1
            if page.ids['demo-guide'] != 1 or '#demo-transcript' not in page.links or f'/assets/demos/{product}.mp4' not in page.links:
                failures.append(f'{route}: missing playable demo usage guide or accessible text link')
            if product == 'hireonai' and (page.ids['recruiter-guide'] != 1 or '#recruiter-transcript' not in page.links):
                failures.append(f'{route}: missing recruiter usage guide or text link')
            if len(page.videos) != expected_videos or page.ids['demo-transcript'] != 1:
                failures.append(f'{route}: unexpected number of videos or missing text walkthrough')
            else:
                video = page.videos[0]
                demo = f'/assets/demos/{product}.mp4'
                poster = f'/assets/demos/{product}-poster.jpg'
                if ('controls' not in video or 'autoplay' in video or video.get('preload') != 'metadata'
                        or 'playsinline' not in video or video.get('src') != demo or video.get('poster') != poster
                        or video.get('aria-describedby') != 'demo-transcript'
                        or not resolve(demo) or not resolve(poster)):
                    failures.append(f'{route}: video assets or playback accessibility missing')
                demo_path, poster_path = resolve(demo), resolve(poster)
                if demo_path and poster_path:
                    with demo_path.open('rb') as video_file:
                        header = video_file.read(32)
                    with poster_path.open('rb') as poster_file:
                        image_header = poster_file.read(3)
                    if b'ftyp' not in header or image_header != bytes((255, 216, 255)):
                        failures.append(f'{route}: not a valid MP4/JPEG file signature')
                if page.social_image != [ORIGIN + poster]:
                    failures.append(f'{route}: missing product-specific social image')
                video_meta = [value for value in page.jsonld if isinstance(value, dict) and value.get('@type') == 'VideoObject']
                if len(video_meta) != expected_videos:
                    failures.append(f'{route}: missing unique VideoObject data')
                else:
                    meta = video_meta[0]
                    if (meta.get('contentUrl') != ORIGIN + demo or meta.get('thumbnailUrl') != [ORIGIN + poster]
                            or not meta.get('name') or not meta.get('description')
                            or not re.fullmatch(r'PT[0-9]+S', meta.get('duration', ''))
                            or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', meta.get('uploadDate', ''))):
                        failures.append(f'{route}: inaccurate video discovery metadata')
            if product == 'hireonai':
                demo = '/assets/demos/hireonai-recruiter.mp4'
                poster = '/assets/demos/hireonai-recruiter-poster.jpg'
                if page.ids['recruiter-demo'] != 1 or page.ids['recruiter-transcript'] != 1 or '#recruiter-demo' not in page.links:
                    failures.append(f'{route}: recruiter walkthrough must be directly reachable')
                recruiter = [v for v in page.videos if v.get('src') == demo]
                if (len(recruiter) != 1 or 'controls' not in recruiter[0] or 'autoplay' in recruiter[0]
                        or recruiter[0].get('poster') != poster or recruiter[0].get('aria-describedby') != 'recruiter-transcript'
                        or 'playsinline' not in recruiter[0] or recruiter[0].get('preload') != 'metadata'):
                    failures.append(f'{route}: recruiter video missing accessible controls or text alternative')
                demo_path, poster_path = resolve(demo), resolve(poster)
                if not demo_path or not poster_path or b'ftyp' not in demo_path.read_bytes()[:32] or poster_path.read_bytes()[:3] != bytes((255,216,255)):
                    failures.append(f'{route}: invalid recruiter video/poster')
                metas = [m for m in page.jsonld if isinstance(m, dict) and m.get('contentUrl') == ORIGIN + demo]
                if len(metas) != 1 or metas[0].get('thumbnailUrl') != [ORIGIN + poster] or metas[0].get('duration') != 'PT45S':
                    failures.append(f'{route}: recruiter video metadata mismatch')
                recruiter_mail = [unquote(x) for x in page.links if x.startswith('mailto:') and 'guided%20recruiter%20evaluation' in x]
                if not recruiter_mail or not all('HireOnAI career assistant preview enquiry' in x and 'must-have criterion' in x for x in recruiter_mail):
                    failures.append(f'{route}: missing recruiter-specific enquiry using existing subject')
            # Buyer evaluation is linked, local-only and has an accessible scope brief.
            for anchor in ('buyer-pilot', 'pilot-scope', 'pilot-trust', 'pilot-estimate-title', 'pilot-check-title'):
                if page.ids[anchor] != 1:
                    failures.append(f'{route}: missing or duplicate evaluation anchor {anchor}')
            for link in ('#buyer-pilot', '/assets/pilot-estimator.js', '/assets/pilot-evaluation.css',
                         f'/projects/{product}/pilot-brief.txt'):
                if link not in page.links:
                    failures.append(f'{route}: missing pilot evaluation link {link}')
            if page.pilot_calculators != 1 or page.form_count != 0:
                failures.append(f'{route}: expected local calculator and no submitting forms')
            if set(page.pilot_fields) != {'count', 'current', 'observed', 'hourly', 'currency'} or len(page.pilot_fields) != 5:
                failures.append(f'{route}: expected five distinct local estimator controls')
            if set(page.pilot_actions) != {('calculate', 'button'), ('example', 'button'), ('clear', 'button')}:
                failures.append(f'{route}: estimator controls must be non-submitting buttons')
            if page.pilot_checks != 3:
                failures.append(f'{route}: expected three acceptance checks')
            brief = resolve(f'/projects/{product}/pilot-brief.txt')
            if not brief or 'Nonbinding discussion worksheet' not in brief.read_text(encoding='utf-8'):
                failures.append(f'{route}: missing nonbinding scope worksheet')
            if '/projects/#pilot-products' not in page.links:
                failures.append(f'{route}: no return link to product evaluations')
            enquiry = [link for link in page.links if link.startswith('mailto:') and 'subject=' in link and 'body=' in link]
            if not enquiry:
                failures.append(f'{route}: missing founder enquiry link')
    return failures


if __name__ == '__main__':
    problems = verify()
    if problems:
        print('\n'.join(problems), file=sys.stderr)
        sys.exit(1)
    print(f'Checked {len(CHECK)} project discovery routes for links, anchors, canonicals, accessible landmarks, and retired routes.')
