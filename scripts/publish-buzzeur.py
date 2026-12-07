#!/usr/bin/env python3
"""Import historical public BUZZEUR manifests into the human review queue."""
import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ORIGIN = 'https://byrvox.noventra.ca'
PUBLIC = 'https://buzzeur.byrvox.today'
ORIGINS = (ORIGIN, 'https://byrvox.today', 'https://byrvox.h2y4xnnm6g.chatgpt.site')
REPOSITORY = 'https://raw.githubusercontent.com/bv7k5ht77g-hue/BYRVOX/main/buzzeur-newswire/'
from buzzeur_languages import LANGUAGE_CODES as LANGUAGES
ARTICLE_ID = re.compile(r'[a-z0-9-]{3,130}')
HOUR = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}(?:-initial-[12]|-lancement)?')


class RequestFailure(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class RankExcluded(Exception):
    """A private settings check excluded the rank before a POST attempt."""


class FixedOriginRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        src = urllib.parse.urlsplit(req.full_url)
        dest = urllib.parse.urlsplit(newurl)
        if req.get_method() != 'GET' or dest.scheme != 'https' or src.netloc != dest.netloc:
            raise RequestFailure('Unexpected redirect from the requested resource', code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, accept, *, body=None, limit, prefix=False, before_attempt=None):
    headers = {'User-Agent': 'BUZZEUR-Publisher/2.0', 'Accept': accept}
    if body is not None:
        headers['Content-Type'] = 'application/json'
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers)
    opener = urllib.request.build_opener(FixedOriginRedirect())
    for attempt in range(3):
        if before_attempt is not None and before_attempt() is False:
            raise RankExcluded()
        try:
            with opener.open(request, timeout=35) as response:
                sample = response.read(limit if prefix else limit + 1)
                if not 200 <= response.status < 300 or len(sample) > limit:
                    raise RequestFailure('Unexpected response status or size', response.status)
                return response.geturl(), response.headers.get_content_type(), sample
        except urllib.error.HTTPError as exc:
            if exc.code != 503 or attempt == 2:
                # The CMS can return a concise machine-readable validation code.
                # Never put arbitrary response text into a public report or logs.
                detail = ''
                if exc.code in (400, 409, 422):
                    try:
                        raw = exc.read(4096)
                        payload = json.loads(raw)
                        if isinstance(payload, dict):
                            value = payload.get('code') or payload.get('error') or payload.get('message')
                            if isinstance(value, str):
                                canonical = value.strip().lower()
                                if re.fullmatch(r'[a-z][a-z0-9_-]{0,60}', canonical):
                                    detail = ':' + canonical
                                elif exc.code == 422:
                                    # Public diagnostics only: mask URLs, secrets and long identifiers.
                                    redacted = re.sub(r'https?://[^ ]+', '[url]', value)
                                    redacted = re.sub(r'[A-Za-z0-9_=-]{20,}', '[redacted]', redacted)
                                    safe = re.sub(r'[^A-Za-z0-9 _.,:;()/-]', ' ', redacted)
                                    print('BUZZEUR CMS 422 validation:', safe[:160], flush=True)
                            if exc.code == 422:
                                keys = [key for key in payload if re.fullmatch(r'[a-z][a-zA-Z0-9_-]{0,35}', key)]
                                print('BUZZEUR CMS 422 fields:', ','.join(keys[:15]), flush=True)
                    except (ValueError, OSError, TypeError):
                        pass
                raise RequestFailure(f'HTTP {exc.code}{detail}', exc.code) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt == 2:
                reason = getattr(exc, 'reason', exc)
                raise RequestFailure(f'Network request failed ({type(reason).__name__})') from None
        time.sleep(3 * (attempt + 1))


def request_json(url, body=None, *, before_attempt=None):
    _, content_type, payload = fetch(url, 'application/json', body=body, limit=4_000_000,
                                    before_attempt=before_attempt)
    if content_type not in ('application/json', 'text/plain', 'application/octet-stream'):
        raise RequestFailure('Expected a JSON response')
    try:
        result = json.loads(payload)
    except (UnicodeError, ValueError):
        raise RequestFailure('Invalid JSON response') from None
    if not isinstance(result, (dict, list)):
        raise RequestFailure('Unexpected JSON response schema')
    return result


def public_url(article_id, language='fr'):
    return PUBLIC + '/article/?' + urllib.parse.urlencode({'id': article_id, 'lang': language})


def https_source(source):
    if not isinstance(source, dict) or not isinstance(source.get('url'), str):
        return False
    url = urllib.parse.urlsplit(source['url'])
    return url.scheme == 'https' and bool(url.hostname) and url.username is None and url.password is None


class PublicPageTitles(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles = []
        self.tag = None
        self.fragments = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'meta' and (values.get('property') or values.get('name')) in ('og:title', 'twitter:title'):
            self.titles.append(values.get('content') or '')
        if tag in ('title', 'h1'):
            self.tag = tag
            self.fragments = []

    def handle_data(self, data):
        if self.tag:
            self.fragments.append(data)

    def handle_endtag(self, tag):
        if self.tag == tag:
            self.titles.append(''.join(self.fragments))
            self.tag = None


def title_text(value):
    return ' '.join(value.casefold().split())


def verify_language(language, article_id, origin, newly_inserted):
    query = urllib.parse.urlencode({'lang': language, 'id': article_id})
    feed = request_json(origin + '/api/buzzeur/feed?' + query)
    articles = feed.get('articles') if isinstance(feed, dict) else None
    if not isinstance(articles, list) or len(articles) != 1 or not isinstance(articles[0], dict):
        raise RequestFailure(f'Article unavailable in the public {language} feed')
    article = articles[0]
    if article.get('id') != article_id:
        raise RequestFailure(f'Unexpected article in the public {language} feed')
    body, sources = article.get('body'), article.get('sources')
    # The feed historically exposes a projection of the stored translation.
    # Caption and excerpt completeness are also checked in the historical manifest.
    minimum = 4 if newly_inserted else 3
    if (not isinstance(body, list) or len(body) < minimum or not all(isinstance(p, str) and p.strip() for p in body)
            or not isinstance(sources, list) or not sources or not all(https_source(s) for s in sources)
            or not all(isinstance(article.get(k), str) and article[k].strip() for k in ('title', 'image', 'imageCredit'))):
        raise RequestFailure(f'Incomplete article content, sources or photograph credit in {language}')

    # Article pages are served on the public site. The localized feed and media
    # are served by the CMS and do not require the public site to expose an API.
    link = public_url(article_id, language)
    final_url, content_type, sample = fetch(link, 'text/html', limit=400_000, prefix=True)
    target = urllib.parse.urlsplit(final_url)
    if (target.netloc != urllib.parse.urlsplit(PUBLIC).netloc or target.path.rstrip('/') != '/article'
            or urllib.parse.parse_qs(target.query) != {'id': [article_id], 'lang': [language]}
            or content_type != 'text/html' or b'<html' not in sample.lower()):
        raise RequestFailure(f'Public article link unavailable in {language}')
    parser = PublicPageTitles()
    parser.feed(sample.decode('utf-8', errors='replace'))
    if not any(title_text(article['title']) in title_text(t) for t in parser.titles):
        raise RequestFailure(f'Public page does not confirm the localized article title in {language}')
    return article


def verify_image(image):
    parsed = urllib.parse.urlsplit(image)
    if (parsed.scheme + '://' + parsed.netloc not in (*ORIGINS, PUBLIC)
            or not parsed.path.startswith('/api/buzzeur/media/')):
        raise RequestFailure('Unexpected public BUZZEUR photograph')
    _, content_type, sample = fetch(image, 'image/*', limit=64, prefix=True)
    valid = (sample.startswith(b'\xff\xd8\xff') or sample.startswith(b'\x89PNG\r\n\x1a\n')
             or sample[:4] == b'RIFF' and sample[8:12] == b'WEBP')
    if not content_type.startswith('image/') or not valid:
        raise RequestFailure('Public photograph content could not be verified')


def verify_deliveries(deliveries, origin=ORIGIN):
    deliveries = [item for item in deliveries
                  if item.get('status') != 'awaiting_review'
                  and not item.get('pendingReview')
                  and not (item.get('status') == 'recorded' and item.get('originalStatus') == 'awaiting_review')]
    if not deliveries:
        return []
    errors = []
    registry = request_json(origin + '/api/buzzeur/newswire')
    if not isinstance(registry, (dict, list)) or not registry:
        raise RequestFailure('Public BUZZEUR registry unavailable')
    groups = {}
    for item in deliveries:
        groups.setdefault(item['id'], []).append(item)
    for article_id, ranks in groups.items():
        checks, bodies, images, problems = {}, set(), set(), []
        newly_inserted = any(rank['status'] == 'published' for rank in ranks)
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {lang: pool.submit(verify_language, lang, article_id, origin, newly_inserted)
                       for lang in LANGUAGES}
            for language, future in futures.items():
                check = {'url': public_url(article_id, language), 'readback': 'id', 'verified': False}
                checks[language] = check
                try:
                    article = future.result()
                    fingerprint = tuple(p.strip().casefold() for p in article['body'])
                    if fingerprint in bodies:
                        raise RequestFailure(f'Repeated translation in {language}')
                    bodies.add(fingerprint)
                    image = urllib.parse.urljoin(origin + '/', article['image'])
                    images.add(image)
                    if language == 'fr':
                        for rank in ranks:
                            rank.update(title=article['title'], image=image)
                    check['verified'] = True
                except Exception as exc:
                    if getattr(exc, 'status', None) in (401, 403):
                        for pending in futures.values():
                            pending.cancel()
                        raise
                    check['error'] = str(exc)
                    problems.append({'language': language, 'error': str(exc)})
        image_verified = False
        try:
            if len(images) != 1:
                raise RequestFailure('Public photograph is missing or differs between languages')
            verify_image(next(iter(images)))
            image_verified = True
        except Exception as exc:
            if getattr(exc, 'status', None) in (401, 403):
                raise
            problems.append({'error': str(exc)})
        for rank in ranks:
            rank.update(languages=sum(v['verified'] for v in checks.values()), languageChecks=checks,
                        imageVerified=image_verified, verified=not problems, verificationErrors=problems)
            if not problems:
                rank['url'] = public_url(article_id)
            if problems and rank['status'] == 'published':
                errors.append({'rank': rank['rank'], 'phase': 'verification', 'error': 'Public verification incomplete',
                               'details': problems})
    return errors


def run_edition(hour, *, origin=ORIGIN, before_rank=None, on_receipt=None):
    """Return partial receipts on failure. Call before_rank(rank) before every delivery."""
    if not isinstance(hour, str) or not HOUR.fullmatch(hour) or origin not in ORIGINS:
        raise ValueError('Invalid BUZZEUR edition identifier or origin')
    report = {'hour': hour, 'startedAt': datetime.now(timezone.utc).isoformat(), 'results': [],
              'errors': [], 'paused': False, 'pausedCount': 0, 'noEntry': 0}
    rank = None
    phase = 'configuration'
    denied = False
    try:
        # A session-backed caller revalidates the private settings before each rank.
        # Standalone CLI users retain the public pause check.
        enabled = True
        if before_rank is None:
            config = request_json(origin + '/api/buzzeur/config')
            enabled = config.get('agent', {}).get('enabled')
            if not isinstance(enabled, bool):
                raise RequestFailure('Invalid public agent configuration')
        if not enabled:
            report['paused'] = True
        else:
            phase = 'manifest'
            manifest = request_json(REPOSITORY + hour + '/edition.json')
            articles = manifest.get('articles')
            if manifest.get('hour') != hour or not isinstance(articles, list) or not 1 <= len(articles) <= 15:
                raise RequestFailure('Invalid historical edition')
            for rank in range(len(articles), 0, -1):
                def preflight():
                    nonlocal phase
                    phase = 'preflight'
                    allowed = before_rank is None or before_rank(rank) is not False
                    if allowed:
                        phase = 'publication-policy'
                        context = request_json(origin + '/api/buzzeur/newswire')
                        policy = context.get('publicationPolicy') if isinstance(context, dict) else None
                        if (not isinstance(policy, dict) or policy.get('humanReviewRequired') is not True
                                or policy.get('agentCanApprove') is not False or policy.get('deliveryCreates') != 'review'):
                            raise RequestFailure('Human-review contract unavailable; no draft delivery was sent.')
                    phase = 'delivery'
                    return allowed

                try:
                    receipt = request_json(origin + '/api/buzzeur/newswire', {'hour': hour, 'rank': rank},
                                           before_attempt=preflight)
                except RankExcluded:
                    continue
                status = receipt.get('status')
                article_id = receipt.get('articleId') or receipt.get('id')
                if status == 'paused':
                    report.update(paused=True, pausedAtRank=rank, pausedCount=1)
                    if on_receipt is not None:
                        on_receipt({'rank': rank, 'status': 'paused'})
                    break
                if status == 'no_entry':
                    report['noEntry'] += 1
                    report['results'].append({'rank': rank, 'status': status, 'verified': False})
                    if on_receipt is not None:
                        on_receipt(report['results'][-1])
                    raise RequestFailure('Writer reported no entry for historical rank')
                if status not in ('awaiting_review', 'duplicate', 'recorded'):
                    raise RequestFailure('Writer did not confirm this delivery')
                original_status = receipt.get('originalStatus')
                pending_review = status == 'awaiting_review' or status == 'recorded' and original_status == 'awaiting_review'
                valid_id = isinstance(article_id, str) and ARTICLE_ID.fullmatch(article_id)
                if not valid_id and not (pending_review and article_id is None):
                    raise RequestFailure('Writer returned an invalid article identifier')
                result = {'rank': rank, 'status': status, 'verified': False, 'pendingReview': pending_review}
                if valid_id:
                    result['id'] = article_id
                if status == 'recorded':
                    result['originalStatus'] = original_status
                report['results'].append(result)
                if status == 'awaiting_review' and valid_id and articles[rank - 1].get('eventKey') != article_id:
                    report['results'][-1]['unexpectedId'] = True
                    raise RequestFailure('Review identifier does not match the historical rank')
                if on_receipt is not None:
                    phase = 'checkpoint'
                    on_receipt(report['results'][-1])
    except Exception as exc:
        denied = getattr(exc, 'status', None) in (401, 403)
        message = 'Private settings check interrupted delivery' if phase == 'preflight' else str(exc)
        report['errors'].append({'rank': rank, 'phase': phase, 'error': message})
    # Pending review receipts have no public page to verify or advertise.
    delivered = [r for r in report['results'] if r.get('id') and not r.get('pendingReview')]
    if delivered and not denied:
        try:
            report['errors'].extend(verify_deliveries([r for r in delivered if not r.get('unexpectedId')], origin))
        except Exception as exc:
            denied = getattr(exc, 'status', None) in (401, 403)
            report['errors'].append({'phase': 'verification', 'error': str(exc)})
    report.update(
        completedAt=datetime.now(timezone.utc).isoformat(), accessDenied=denied,
        awaitingReview=sum(bool(r.get('pendingReview')) for r in report['results']),
        newlyPublished=sum(r['status'] == 'published' and r['verified'] for r in delivered),
        publishedReceipts=sum(r['status'] == 'published' for r in delivered),
        previousWithoutPublicReadback=sum(r['status'] in ('duplicate', 'recorded') and not r['verified']
                                          for r in delivered),
        recorded=sum(r['status'] == 'recorded' for r in report['results']),
        duplicates=sum(r['status'] == 'duplicate' for r in delivered),
        verifiedPublic=sum(bool(r['verified']) for r in delivered))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('hour')
    parser.add_argument('--report')
    parser.add_argument('--origin', choices=ORIGINS, default=ORIGIN)
    args = parser.parse_args()
    report = run_edition(args.hour, origin=args.origin)
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'results'}, ensure_ascii=False))
    if report['errors']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
