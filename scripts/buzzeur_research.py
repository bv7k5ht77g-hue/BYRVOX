"""Discover published BUZZEUR leads from fixed first-party RSS/Atom feeds.

Feed metadata is a discovery aid. open_source() must succeed on each original
source used as evidence by the editor. Region describes the feed's coverage.
No personal settings are appended to an outbound URL or header.
"""
import datetime as dt
import email.utils
import html
import re
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

from buzzeur_approval import ApprovalError, edition_time, https_parts, read_public

# Region, publisher, feed address, area or subjects used only for local matching.
FEEDS = (
    ('États-Unis', 'Billboard', 'https://www.billboard.com/c/music/feed/', 'USA États-Unis musique hits charts latino kompa k-pop tournées'),
    ('États-Unis', 'NASA Jet Propulsion Laboratory', 'https://www.jpl.nasa.gov/feeds/news/', 'USA États-Unis science astronomie Californie espace UAP'),
    ('Floride', 'WPTV', 'https://www.wptv.com/news.rss', 'USA États-Unis Florida Miami Broward Fort Lauderdale Floride'),
    ('Texas', 'KUT/KUTX', 'https://kutkutx.studio/category/atxplained/feed', 'USA États-Unis Austin Texas curiosités culture'),
    ('Massachusetts', 'WBUR', 'https://rss.wbur.org/news/podcast', 'USA États-Unis Boston Massachusetts'),
    ('New York', 'The New York Times – New York', 'https://rss.nytimes.com/services/xml/rss/nyt/NYRegion.xml', 'USA États-Unis New York Long Island'),
    ('Ohio', 'Cleveland.com', 'https://www.cleveland.com/arc/outboundfeeds/rss/?outputType=xml', 'USA États-Unis Cleveland Ohio'),
    ('Canada', 'Patrimoine canadien', 'https://api.io.canada.ca/io-server/gc/news/fr/v2?dept=canadianheritage&sort=publishedDate&orderBy=desc&pick=50&format=atom&atomtitle=Patrimoine%20canadien', 'Canada Québec Montreal Montréal Ottawa patrimoine culture'),
    ('Ontario', 'Gouvernement de l’Ontario', 'https://news.ontario.ca/newsroom/en/rss/allnews.rss', 'Canada Ontario Ottawa Toronto'),
    ('Europe', 'Euronews Culture', 'https://www.euronews.com/rss?level=vertical&name=culture', 'Europe Paris Espagne Madrid Pays-Bas Suède Pologne Slovaquie Bratislava'),
    ('Europe', 'Agence spatiale européenne', 'https://www.esa.int/rssfeed/Our_Activities/Space_News', 'Europe Paris France science astronomie espace'),
    ('France', 'Les Inrockuptibles', 'https://www.lesinrocks.com/musique/feed/', 'Europe France Paris musique pop culture francophone'),
    ('Royaume-Uni', 'NME', 'https://www.nme.com/news/music/feed', 'Europe Londres United Kingdom Angleterre Royaume-Uni musique pop UK'),
    ('Allemagne', 'Deutsche Welle', 'https://rss.dw.com/xml/rss-de-all', 'Europe Allemagne Berlin Germany musique culture'),
    ('Russie', 'The Moscow Times – Arts & Life', 'https://www.themoscowtimes.com/rss/arts-and-life', 'Europe Russie Russia Moscow Moscou culture'),
    ('Corée du Sud', 'Yonhap – Culture', 'https://en.yna.co.kr/RSS/culture.xml', 'Asie Corée du Sud K-pop Kpop Séoul Korea'),
    ('Corée du Nord', 'Yonhap – North Korea', 'https://en.yna.co.kr/RSS/nk.xml', 'Asie Corée du Nord North Korea Pyongyang'),
    ('Pakistan', 'Dawn', 'https://www.dawn.com/feeds/home', 'Asie Pakistan Karachi Islamabad'),
    ('Asie centrale', 'The Times of Central Asia', 'https://timesca.com/feed/', 'Asie centrale Ouzbékistan Uzbekistan Tachkent'),
    ('Australie', 'The Music', 'https://themusic.com.au/feed.rss', 'Océanie Australie Australia Sydney Melbourne artistes tournées'),
    ('Nouvelle-Zélande', 'Beehive – Arts, Culture and Heritage', 'https://www.beehive.govt.nz/taxonomy/term/6731/feed', 'Pacifique Océanie Nouvelle-Zélande New Zealand arts musique'),
    ('Haïti et diaspora', 'The Haitian Times', 'https://haitiantimes.com/feed/', 'Caraïbes Haïti diaspora kompa compas Miami New York Kreyol'),
    ('Jamaïque', 'Jamaica Gleaner – Entertainment', 'https://jamaica-gleaner.com/feed/ent.xml', 'Caraïbes Jamaïque Jamaica Kingston dancehall reggae'),
    ('République dominicaine', 'Dominican Today', 'https://dominicantoday.com/feed/', 'Caraïbes République dominicaine Santo Domingo dembow merengue bachata'),
    ('Martinique', 'Martinique La 1ère', 'https://la1ere.franceinfo.fr/martinique/actu/rss', 'Caraïbes Martinique Fort-de-France zouk'),
    ('Guadeloupe', 'Guadeloupe La 1ère', 'https://la1ere.franceinfo.fr/guadeloupe/actu/rss', 'Caraïbes Guadeloupe Pointe-à-Pitre zouk'),
    ('Belize', 'Breaking Belize News', 'https://www.breakingbelizenews.com/feed/', 'Caraïbes Belize Belmopan culture'),
    ('Slovaquie', 'Radio Slovakia International', 'https://api.stvr.sk/xml/podcast_archive.xml?series=1487', 'Europe Slovaquie Bratislava Slovakia'),
    ('Québec', 'Gouvernement du Québec', 'https://www.quebec.ca/fil-de-presse.rss', 'Canada Québec Montréal culture Outaouais'),
    ('Moyen-Orient', 'Arab News', 'https://www.arabnews.com/rss.xml', 'monde arabe Arabie saoudite Riyad musique culture arabe MENA'),
    ('Brésil', 'Radioagência Nacional – Cultura', 'https://agenciabrasil.ebc.com.br/radioagencia-nacional/rss/cultura/feed.xml', 'Brésil Brazil Amérique latine Rio de Janeiro música cultura'),
)


def normalize(text):
    return ' '.join(re.findall(r'\w+', ''.join(c for c in unicodedata.normalize('NFKD', str(text).casefold()) if not unicodedata.combining(c))))


def feed_selection(hour, settings):
    epoch_hour = int(edition_time(hour).timestamp() // 3600)
    cut = epoch_hour % len(FEEDS)
    rotation = FEEDS[cut:] + FEEDS[:cut]
    region = normalize(settings.get('regionPriority', ''))
    topics = normalize(settings.get('topics', ''))
    def score(feed):
        terms = set(normalize(feed[0] + ' ' + feed[3]).split()) - {'du','de','of','and','la','le','the'}
        return 3 * len(terms.intersection(region.split())) + len(terms.intersection(topics.split()))
    priority = sorted(rotation, key=score, reverse=True)
    # Reserve independent rotating slots even if priorities stay fixed for months.
    fixed = [entry for entry in priority if score(entry)][:5]
    return tuple(dict.fromkeys(fixed + list(rotation)))[:12]


def tag(node):
    return node.tag.rsplit('}', 1)[-1].lower() if isinstance(node.tag, str) else ''


def plain(text, limit):
    value = html.unescape(re.sub(r'<[^>]{1,2000}>', ' ', text or ''))
    return ' '.join(value.split())[:limit]


def item_fields(node):
    result = {}
    for child in node:
        name = tag(child)
        if name == 'link' and child.attrib.get('rel', 'alternate') != 'alternate':
            continue
        value = child.attrib.get('href') if name == 'link' else None
        value = value or ''.join(child.itertext())
        if value.strip():
            result.setdefault(name, value.strip())
    return result


def date_utc(value):
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        try:
            parsed = email.utils.parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed is None or parsed.tzinfo is None:
        return None
    return parsed.astimezone(dt.timezone.utc)


def collect_feed(feed, since, until):
    region, publisher, url, _ = feed
    try:
        _, data = read_public(url, 3_000_000)
        if re.search(br'<!\s*(?:DOCTYPE|ENTITY)\b', data, re.I):
            raise ApprovalError('unsupported_xml_declaration')
        root = ET.fromstring(data)
        if tag(root) not in {'rss', 'feed', 'rdf'}:
            raise ApprovalError('not_rss_or_atom')
        leads = []
        for node in root.iter():
            if tag(node) not in ('entry', 'item'):
                continue
            fields = item_fields(node)
            when = date_utc(fields.get('published') or fields.get('pubdate') or fields.get('date') or fields.get('updated'))
            title = plain(fields.get('title'), 350)
            link = urllib.parse.urljoin(url, fields.get('link', ''))
            if not (when and since <= when <= until and title and fields.get('link')):
                continue
            try:
                https_parts(link)
            except ApprovalError:
                continue
            leads.append({'region':region, 'publisher':publisher, 'feed':url, 'url':link,
                          'title':title, 'publishedAt':when.isoformat(),
                          'summary':plain(fields.get('summary') or fields.get('description'), 550)})
        leads.sort(key=lambda lead: lead['publishedAt'], reverse=True)
        return leads[:12], None
    except (ApprovalError, ET.ParseError, UnicodeError, ValueError) as error:
        return [], str(error) if isinstance(error, ApprovalError) else 'invalid_feed'


def gather(hour, settings):
    """Discover dated public leads covering the 48h ending at this edition."""
    start = edition_time(hour)
    end = min(start + dt.timedelta(hours=1), dt.datetime.now(dt.timezone.utc))
    selected = feed_selection(hour, settings)
    with ThreadPoolExecutor(max_workers=4) as pool:
        reads = [pool.submit(collect_feed, feed, end - dt.timedelta(hours=48), end) for feed in selected]
        outcomes = [future.result() for future in reads]
    checked, unavailable, regions, groups = [], [], [], []
    for feed, (leads, failure) in zip(selected, outcomes):
        region, publisher, url, _ = feed
        if failure:
            unavailable.append({'publisher':publisher, 'error':failure})
            continue
        checked.append({'publisher':publisher, 'url':url, 'recentCount':len(leads)})
        if region not in regions:
            regions.append(region)
        groups.append(leads)
    combined, seen = [], set()
    for rank in range(max((len(group) for group in groups), default=0)):
        for group in groups:
            if len(group) > rank and group[rank]['url'] not in seen:
                lead = group[rank]
                combined.append(lead)
                seen.add(lead['url'])
    return {'leads':combined, 'regionsSearched':regions, 'feedsChecked':checked, 'unavailable':unavailable}


class ArticleText(HTMLParser):
    hidden = {'script','style','iframe','noscript','svg','header','footer','nav','aside','form','template'}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.current = None
        self.scope = 0
        self.paragraphs = []

    def handle_starttag(self, name, attrs):
        if name == 'p':
            self.finish()
            self.current = []
            self.scope = 2 if 'article' in self.stack else (1 if 'main' in self.stack else 0)
        if name not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:
            self.stack.append(name)

    def handle_endtag(self, name):
        if name == 'p':
            self.finish()
        if name in self.stack:
            del self.stack[len(self.stack) - 1 - self.stack[::-1].index(name):]

    def handle_data(self, value):
        if self.current is not None and not self.hidden.intersection(self.stack):
            self.current.append(value)

    def finish(self):
        if self.current:
            paragraph = ' '.join(''.join(self.current).split())
            if len(paragraph) >= 55:
                self.paragraphs.append((self.scope, paragraph))
        self.current = None


def open_source(lead):
    """Read the public story itself without credentials. Raise on access restrictions."""
    mime, body = read_public(lead['url'], 2_500_000, prefix=True)
    if mime not in ('text/html','application/xhtml+xml'):
        raise ApprovalError('not_an_html_story')
    charset = re.search(br'<meta[^>]*charset=["\x27]?\s*([a-z0-9._-]+)', body[:8192], re.I)
    try:
        decoded = body.decode(charset.group(1).decode() if charset else 'utf-8', errors='replace')
    except LookupError:
        raise ApprovalError('article_charset_unknown') from None
    # Do not extract a hidden subscription body from structured or rendered markup.
    if re.search(r'["\x27]isAccessibleForFree["\x27]\s*:\s*["\x27]?false|<meta[^>]*(?:content_tier|article:content_tier)[^>]*premium', decoded, re.I):
        raise ApprovalError('article_restricted')
    parser = ArticleText()
    parser.feed(decoded)
    parser.finish()
    if not parser.paragraphs:
        raise ApprovalError('article_body_unavailable')
    scope = max(level for level, _ in parser.paragraphs)
    parts = [p for level,p in parser.paragraphs if level == scope]
    text = '\n\n'.join(dict.fromkeys(parts))[:6500]
    if len(parts) < 2 or len(text) < 280:
        raise ApprovalError('article_body_unavailable')
    return dict(lead, text=text)
