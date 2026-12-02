"""BUZZEUR-only deduplication, validation and atomic approval on main."""
import base64
import datetime as dt
import hashlib
import http.client
import io
import ipaddress
import json
import os
import re
import socket
import ssl
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache
from zoneinfo import ZoneInfo

REPO = 'bv7k5ht77g-hue/BYRVOX'
GITHUB = f'https://api.github.com/repos/{REPO}/'
ORIGINS = {'https://byrvox.today', 'https://byrvox.noventra.ca', 'https://byrvox.h2y4xnnm6g.chatgpt.site'}
from buzzeur_languages import LANGUAGES
CATEGORIES = set('buzz stars insolite pop-culture petits-bonheurs videos internet-memes mode-looks musique cine-series tele-realite animaux love-relations'.split())
SIZE = 8 * 1024 * 1024
TIMEZONE = ZoneInfo('America/Toronto')
UTC = dt.timezone.utc


class ApprovalError(RuntimeError):
    """Public failure code, without private notes or credentials."""


class GithubError(ApprovalError):
    def __init__(self, code):
        self.status = code
        super().__init__(f'github_http_{code}')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def github(path, method='GET', payload=None):
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        raise ApprovalError('github_credentials_unavailable')
    headers = {'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + token,
               'User-Agent': 'BUZZEUR-hourly', 'Content-Type': 'application/json'}
    request = urllib.request.Request(GITHUB + path, headers=headers, method=method,
                                     data=json.dumps(payload).encode() if payload is not None else None)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise GithubError(error.code) from None
    except (OSError, ValueError):
        raise ApprovalError('github_response_unavailable') from None


def edition_time(hour):
    if not isinstance(hour, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}', hour):
        raise ApprovalError('invalid_edition_hour')
    return dt.datetime.strptime(hour, '%Y-%m-%dT%H').replace(tzinfo=UTC)


def current_head():
    return github('git/ref/heads/main')['object']['sha']


@lru_cache(maxsize=96)
def tree(sha):
    result = github('git/trees/' + sha)
    if result.get('truncated') or not isinstance(result.get('tree'), list):
        raise ApprovalError('repository_tree_incomplete')
    return {item['path']: item for item in result['tree']}


@lru_cache(maxsize=96)
def blob_json(sha):
    document = github('git/blobs/' + sha)
    if document.get('encoding') != 'base64':
        raise ApprovalError('repository_blob_invalid')
    return json.loads(base64.b64decode(document['content']))


def directory_at(head):
    root = github('git/commits/' + head)['tree']['sha']
    wire = tree(root).get('buzzeur-newswire')
    if not wire or wire['type'] != 'tree':
        raise ApprovalError('buzzeur_directory_unavailable')
    return root, tree(wire['sha'])


def get_manifest(directory, hour):
    folder = directory.get(hour)
    if not folder:
        return None
    if folder.get('type') != 'tree':
        raise ApprovalError('invalid_edition_directory')
    entry = tree(folder['sha']).get('edition.json')
    if not entry:
        return None
    data = blob_json(entry['sha'])
    if not isinstance(data, dict) or data.get('hour') != hour or not isinstance(data.get('articles'), list):
        raise ApprovalError('existing_manifest_invalid')
    return data


def validate_delivery_manifest(manifest, hour):
    """Check the CMS envelope before approving or reusing a delivery."""
    if set(manifest) - {'hour', 'articles', 'settingsVersion'} or manifest.get('hour') != hour:
        raise ApprovalError('manifest_envelope_invalid')
    if 'settingsVersion' in manifest:
        version = manifest['settingsVersion']
        if type(version) is not int or not 0 <= version <= 2147483646:
            raise ApprovalError('manifest_settings_version_invalid')
    articles = manifest.get('articles')
    if not isinstance(articles, list) or not 1 <= len(articles) <= 15:
        raise ApprovalError('manifest_article_count_invalid')
    seen = set()
    for article in articles:
        event_key = article.get('eventKey') if isinstance(article, dict) else None
        if not isinstance(event_key, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', event_key) or not 3 <= len(event_key) <= 130 or event_key in seen:
            raise ApprovalError('manifest_article_id_invalid')
        seen.add(event_key)
        translations = article.get('translations')
        if not isinstance(translations, dict) or set(translations) - {'sw'} != LANGUAGES:
            raise ApprovalError('manifest_active_languages_invalid')
    return manifest


def existing_edition(hour):
    edition_time(hour)
    manifest = get_manifest(directory_at(current_head())[1], hour)
    return validate_delivery_manifest(manifest, hour) if manifest is not None else None


def https_parts(value):
    if not isinstance(value, str) or len(value) > 4096 or re.search(r'[\x00-\x20\\\x7f]', value):
        raise ApprovalError('invalid_https_url')
    try:
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None or parsed.password is not None or parsed.port not in (None, 443):
            raise ValueError()
        host = parsed.hostname.encode('idna').decode('ascii').rstrip('.')
        if ':' in host or not re.fullmatch(r'[A-Za-z0-9.-]+', host):
            raise ValueError()
    except (ValueError, UnicodeError):
        raise ApprovalError('invalid_https_url') from None
    return parsed, host


def read_public(url, limit, *, prefix=False):
    """Bind each TLS connection to a validated public address, including redirects."""
    context = ssl.create_default_context()
    for _ in range(6):
        parts, host = https_parts(url)
        try:
            records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            if not records or any(not ipaddress.ip_address(rec[4][0]).is_global for rec in records):
                raise ApprovalError('source_address_not_public')
            records.sort(key=lambda rec: rec[0] != socket.AF_INET)
            connection = http.client.HTTPSConnection(host, timeout=18, context=context)
            raw = socket.create_connection((records[0][4][0], 443), timeout=18)
            try:
                connection.sock = context.wrap_socket(raw, server_hostname=host)
            except BaseException:
                raw.close()
                raise
            try:
                path = urllib.parse.urlunsplit(('', '', urllib.parse.quote(parts.path or '/', safe="/!$&'()*+,;=:@-._~%"),
                                                 urllib.parse.quote(parts.query, safe="/?!$&'()*+,;=:@-._~%"), ''))
                connection.request('GET', path, headers={'User-Agent': 'BUZZEUR-Editorial/1.0 (https://buzzeur.byrvox.today/)', 'Accept-Encoding': 'identity'})
                response = connection.getresponse()
                if response.status in (301, 302, 303, 307, 308):
                    location = response.getheader('Location')
                    if not location:
                        raise ApprovalError('redirect_without_location')
                    url = urllib.parse.urljoin(url, location)
                    continue
                if response.status != 200:
                    raise ApprovalError(f'public_http_{response.status}')
                media_type = response.getheader('Content-Type', '').split(';')[0].strip().lower()
                body = response.read(limit if prefix else limit + 1)
                if not body or len(body) > limit:
                    raise ApprovalError('public_response_invalid_size')
                return media_type, body
            finally:
                connection.close()
        except (OSError, ValueError, http.client.HTTPException):
            raise ApprovalError('public_request_unavailable') from None
    raise ApprovalError('public_redirect_limit')


def read_api(origin, path):
    if origin not in ORIGINS:
        raise ApprovalError('invalid_portal_origin')
    mime, body = read_public(origin + path, 32 * 1024 * 1024)
    try:
        if 'json' not in mime:
            raise ValueError()
        return json.loads(body)
    except (UnicodeError, ValueError):
        raise ApprovalError('public_api_response_invalid') from None


def brief(item):
    french = (item.get('translations') or {}).get('fr') or {}
    sources = item.get('sources') or []
    primary = sources[0] if isinstance(sources, list) and sources else {}
    if not isinstance(primary, dict):
        primary = {}
    event = item.get('eventKey') or item.get('articleId') or item.get('article_id') or item.get('id') or ''
    headline = french.get('title') or item.get('title') or ''
    address = primary.get('url') or item.get('primarySourceUrl') or item.get('sourceUrl') or ''
    return {k: val if isinstance(val, str) else '' for k, val in zip(('eventKey', 'title', 'url'), (event, headline, address))}


def registry_rows(registry):
    if isinstance(registry, list):
        return registry
    if not isinstance(registry, dict):
        raise ApprovalError('registry_schema_unrecognized')
    rows = []
    recognized = False
    for key in ('entries', 'receipts', 'deliveries', 'recent', 'editions', 'items', 'articles', 'operations', 'records', 'published', 'runs', 'history'):
        if isinstance(registry.get(key), list):
            recognized = True
            rows.extend(registry[key])
    if not recognized:
        raise ApprovalError('registry_schema_unrecognized')
    result = []
    for record in rows:
        if not isinstance(record, dict):
            continue
        result.append(record)
        for key in ('entries', 'receipts', 'results', 'articles', 'deliveries'):
            if isinstance(record.get(key), list):
                result.extend(entry for entry in record[key] if isinstance(entry, dict))
    return result


def recent_public(origin):
    rows = [brief(r) for r in registry_rows(read_api(origin, '/api/buzzeur/newswire')) if isinstance(r, dict)]
    offset = 0
    cursor = None
    seen_pages = set()
    while True:
        args = {'lang': 'fr', 'limit': 200, 'offset': offset}
        if cursor:
            args['cursor'] = cursor
        feed = read_api(origin, '/api/buzzeur/feed?' + urllib.parse.urlencode(args))
        page = feed.get('articles') if isinstance(feed, dict) else None
        if not isinstance(page, list) or not all(isinstance(a, dict) for a in page):
            raise ApprovalError('feed_schema_unrecognized')
        signature = tuple(a.get('id') for a in page)
        if page and signature in seen_pages:
            raise ApprovalError('feed_pagination_nonprogress')
        seen_pages.add(signature)
        rows.extend(brief(article) for article in page)
        metadata = feed.get('pagination') if isinstance(feed.get('pagination'), dict) else feed
        if metadata.get('hasMore') is False or (not metadata.get('hasMore') and not metadata.get('nextCursor') and metadata.get('nextOffset') is None and len(page) < 200):
            break
        if not page:
            raise ApprovalError('feed_pagination_inconsistent')
        offset = metadata.get('nextOffset') if type(metadata.get('nextOffset')) is int else offset + len(page)
        cursor = metadata.get('nextCursor')
        if len(seen_pages) > 200:
            raise ApprovalError('feed_pagination_incomplete')
    return rows


def recent_manifests(hour, directory):
    cutoff = edition_time(hour) - dt.timedelta(hours=72)
    rows = []
    for name, entry in directory.items():
        if entry.get('type') != 'tree' or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}(?:-initial-[12]|-lancement)?', name):
            continue
        if edition_time(name[:13]) < cutoff:
            continue
        manifest = get_manifest(directory, name)
        if manifest:
            rows.extend(brief(article) for article in manifest['articles'])
    return rows


def load_recent(hour, origin):
    directory = directory_at(current_head())[1]
    return recent_public(origin) + recent_manifests(hour, directory)


def normalized_title(title):
    letters = ''.join(c for c in unicodedata.normalize('NFKD', title.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', letters))


def identities(item):
    result = set()
    if item['eventKey']:
        result.add(('id', item['eventKey'].casefold().strip()))
    if item['title']:
        result.add(('title', normalized_title(item['title'])))
    if item['url']:
        p = urllib.parse.urlsplit(item['url'])
        args = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True)
                if not k.lower().startswith('utm_') and k.lower() not in {'fbclid', 'gclid'}]
        result.add(('url', (p.hostname or '').lower() + p.path.rstrip('/') + '?' + urllib.parse.urlencode(sorted(args))))
    return result


def prose(value, limit=10000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or re.search(r'<\s*/?\s*[a-z][^>]*>', value, re.I):
        raise ApprovalError('invalid_article_text')
    return value.strip()


def valid_date(date, allow_time=False):
    if not isinstance(date, str):
        raise ApprovalError('invalid_evidence_date')
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
            if not allow_time or dt.datetime.fromisoformat(date.replace('Z', '+00:00')).tzinfo is None:
                raise ValueError()
        else:
            dt.date.fromisoformat(date)
    except ValueError:
        raise ApprovalError('invalid_evidence_date') from None
    return date


def photo_extension(content_type, data):
    # The control-only runner never needs an image dependency.
    try:
        from PIL import Image
    except ImportError:
        raise ApprovalError('photo_decoder_unavailable') from None
    try:
        with Image.open(io.BytesIO(data)) as pic:
            valid = {'JPEG':('image/jpeg','jpg'), 'PNG':('image/png','png'), 'WEBP':('image/webp','webp')}
            expected, ext = valid[pic.format]
            if content_type != expected or pic.width * pic.height > 48_000_000 or min(pic.size) < 32:
                raise ValueError()
            pic.verify()
        with Image.open(io.BytesIO(data)) as pic:
            pic.load()
        return ext
    except (OSError, ValueError, KeyError, SyntaxError, Image.DecompressionBombError):
        raise ApprovalError('invalid_photograph') from None


def approve_article(candidate, hour):
    if not isinstance(candidate, dict):
        raise ApprovalError('invalid_candidate')
    key = candidate.get('eventKey')
    if not isinstance(key, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,128}[a-z0-9]', key):
        raise ApprovalError('invalid_event_key')
    if candidate.get('verified') is not True or candidate.get('category') not in CATEGORIES:
        raise ApprovalError('article_unverified')
    if not isinstance(candidate.get('sources'), list) or not 1 <= len(candidate['sources']) <= 20:
        raise ApprovalError('missing_verified_sources')
    article = {'eventKey': key, 'category': candidate['category'], 'verified': True, 'sources': [], 'translations': {}}
    for source in candidate['sources']:
        source = {field: prose(source[field], 4096) for field in ('title','publisher','url','publishedAt')}
        valid_date(source['publishedAt'], True)
        read_public(source['url'], 2048, prefix=True)
        article['sources'].append(source)
    article['publishedAt'] = edition_time(hour).astimezone(TIMEZONE).date().isoformat()
    if candidate.get('eventDate'):
        article['eventDate'] = valid_date(candidate['eventDate'])
    minutes = candidate.get('readMinutes')
    article['readMinutes'] = minutes if type(minutes) is int and 1 <= minutes <= 60 else 2
    tags = candidate.get('tags', [])
    if not isinstance(tags, list) or len(tags) > 20:
        raise ApprovalError('invalid_tags')
    article['tags'] = [prose(tag, 80) for tag in tags]
    translations = candidate.get('translations')
    if not isinstance(translations, dict) or set(translations) != LANGUAGES:
        raise ApprovalError('eight_languages_required')
    seen_bodies = set()
    for lang, translation in translations.items():
        record = {field: prose(translation[field]) for field in ('title', 'excerpt', 'alt', 'imageCredit')}
        paragraphs = translation.get('body')
        if not isinstance(paragraphs, list) or not 4 <= len(paragraphs) <= 50:
            raise ApprovalError('incomplete_body')
        record['body'] = [prose(p) for p in paragraphs]
        signature = ' '.join(record['body']).casefold()
        if signature in seen_bodies:
            raise ApprovalError('untranslated_body')
        seen_bodies.add(signature)
        article['translations'][lang] = record
    photo = candidate.get('photo')
    if not isinstance(photo, dict):
        raise ApprovalError('missing_photo')
    article['photo'] = {field: prose(photo[field], 4096) for field in ('sourceUrl','license','licenseUrl','credit')}
    read_public(photo['sourceUrl'], 2048, prefix=True)
    read_public(photo['licenseUrl'], 2048, prefix=True)
    media, image = read_public(photo['download'], SIZE)
    extension = photo_extension(media, image)
    digest = hashlib.sha256(image).hexdigest()
    article['photo']['download'] = f'media/{key}-{digest[:16]}.{extension}'
    return article, image


def approve_edition(hour, articles, *, origin, max_articles, before_commit=None, settings_version=None):
    edition_time(hour)
    if settings_version is not None and (type(settings_version) is not int or settings_version < 0):
        raise ApprovalError('invalid_owner_version')
    if type(max_articles) is not int or not 1 <= max_articles <= 15:
        raise ApprovalError('invalid_owner_maximum')
    if existing := existing_edition(hour):
        return {'manifest':existing,'commit':None,'reused':True,'discarded':[]}
    candidates, discarded = [], []
    for candidate in articles:
        try:
            candidates.append(approve_article(candidate, hour))
        except ApprovalError as error:
            discarded.append(str(error))
        except (KeyError, TypeError, ValueError, AttributeError):
            discarded.append('candidate_schema_invalid')
    if not candidates:
        return {'manifest':None,'commit':None,'reused':False,'discarded':discarded}
    image_objects = {}
    for _ in range(4):
        head = current_head()
        root, directory = directory_at(head)
        if existing := get_manifest(directory, hour):
            return {'manifest':existing,'commit':None,'reused':True,'discarded':discarded}
        if before_commit:
            before_commit()
        recent = recent_public(origin) + recent_manifests(hour, directory)
        seen = set().union(*(identities(row) for row in recent))
        chosen, files = [], []
        prefix = f'buzzeur-newswire/{hour}/'
        excluded = list(discarded)
        for article, image in candidates:
            keys = identities(brief(article))
            if seen.intersection(keys):
                excluded.append('duplicate')
                continue
            seen.update(keys)
            path = article['photo']['download']
            if path not in image_objects:
                image_objects[path] = github('git/blobs', 'POST', {'encoding':'base64','content':base64.b64encode(image).decode()})['sha']
            folder = directory.get(hour)
            if folder:
                media_dir = tree(folder['sha']).get('media')
                if media_dir:
                    if media_dir['type'] != 'tree':
                        raise ApprovalError('existing_media_conflict')
                    old = tree(media_dir['sha']).get(path.split('/')[1])
                    if old and old['sha'] != image_objects[path]:
                        raise ApprovalError('existing_media_conflict')
            files.append({'path':prefix+path,'mode':'100644','type':'blob','sha':image_objects[path]})
            chosen.append(article)
            if len(chosen) == max_articles:
                break
        if not chosen:
            return {'manifest':None,'commit':None,'reused':False,'discarded':excluded}
        manifest = {'hour':hour,'articles':chosen}
        if settings_version is not None:
            manifest['settingsVersion'] = settings_version
        validate_delivery_manifest(manifest, hour)
        files.append({'path':prefix+'edition.json','mode':'100644','type':'blob',
                      'content':json.dumps(manifest, ensure_ascii=False, indent=2)+'\n'})
        if before_commit:
            before_commit()
        new_tree = github('git/trees','POST',{'base_tree':root,'tree':files})['sha']
        commit = github('git/commits','POST',{'message':'BUZZEUR: approve edition ' + hour,'tree':new_tree,'parents':[head]})['sha']
        if before_commit:
            before_commit()
        try:
            github('git/refs/heads/main','PATCH',{'sha':commit,'force':False})
        except GithubError as error:
            if error.status in (409, 422) and current_head() != head:
                continue
            raise
        if existing_edition(hour) != manifest:
            raise ApprovalError('approved_manifest_readback_changed')
        return {'manifest':manifest,'commit':commit,'reused':False,'discarded':excluded}
    raise ApprovalError('main_concurrently_updated')
