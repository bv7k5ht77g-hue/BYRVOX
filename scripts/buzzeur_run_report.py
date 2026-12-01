"""Store the public BUZZEUR run ledger without exposing editorial settings."""
import base64
from datetime import datetime, timezone
import json
import os
import re
import time
import unicodedata

from buzzeur_approval import GithubError, edition_time, github


FORMAT = 'buzzeur-hourly-actions/v1'
ARTICLE_ID = re.compile(r'[a-z0-9][a-z0-9-]{1,128}[a-z0-9]')
RUN = re.compile(r'[1-9][0-9]{0,19}')
STATES = {'skipped', 'blocked', 'completed', 'researching', 'writing', 'verifying',
          'translating', 'ready', 'publishing'}
PHASES = {'configuration', 'manifest', 'delivery', 'preflight', 'verification', 'research',
          'approval', 'private_settings', 'portal', 'reporting', 'publication', 'researching'}
COUNTERS = ('newlyPublished', 'publishedReceipts', 'verifiedPublic', 'recorded', 'duplicates',
            'pausedCount', 'noEntry', 'selected', 'discarded', 'written', 'previousWithoutPublicReadback')
REGIONS = (
    'Afrique|Africa|Asie|Asia|Europe|Océanie|Oceania|Caraïbes|Caribbean|Amériques|Americas|'
    'Amérique du Nord|North America|Amérique du Sud|South America|Latin America|Amérique latine|Monde|Global|'
    'Canada|Québec|Quebec|Ontario|États-Unis|United States|USA|US|Floride|Florida|Miami|Broward County|'
    'Fort Lauderdale|Orlando|New York|Boston|Massachusetts|Texas|Ohio|Nevada|Jamaïque|Jamaica|'
    'République dominicaine|Dominican Republic|Haïti|Haiti|Martinique|Guadeloupe|Belize|Brésil|Brazil|'
    'France|Paris|Espagne|Spain|Allemagne|Germany|Pays-Bas|Netherlands|Suède|Sweden|Pologne|Poland|'
    'Russie|Russia|Royaume-Uni|United Kingdom|UK|Londres|London|Slovaquie|Slovakia|Bratislava|'
    'Pakistan|Ouzbékistan|Uzbekistan|Corée du Nord|North Korea|Corée du Sud|South Korea|'
    'Australie|Australia|Nouvelle-Zélande|New Zealand|Pacifique|Pacific|Japon|Japan|Chine|China|'
    'Mexique|Mexico|Chili|Chile|Argentine|Argentina|Colombie|Colombia|Inde|India|Nigéria|Nigeria|'
    'Italie|Italy|Afrique du Sud|South Africa|Afrique de l’Ouest|West Africa|Ghana|Sénégal|Senegal|World'
).split('|')


def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.casefold().replace('-', ' '))
                   if not unicodedata.combining(c))


REGION_NAMES = {normalized(name): name for name in REGIONS}
from buzzeur_languages import LANGUAGES


def public_regions(values):
    if not isinstance(values, (list, tuple, set)):
        return []
    return sorted({REGION_NAMES[normalized(value)] for value in values if isinstance(value, str)
                   and len(value) <= 64 and normalized(value) in REGION_NAMES})


def public_obstacles(values):
    if not isinstance(values, (list, tuple, set)):
        return []
    result = set()
    for value in values:
        if isinstance(value, dict):
            code = value.get('code')
            phase = value.get('phase')
        else:
            code, phase = value, None
        # Persist operational codes only. Never store arbitrary exception text, URLs or notes.
        if isinstance(code, str) and re.fullmatch(
            r'(?:portal|github|public|registry|writer|research|verification|manifest|model|'
            r'approval|editorial|source|private|delivery|draft|receipt|edition|report|'
            r'publisher|api|settings|version|configuration|article|photo|image|'
            r'no|invalid|missing|unexpected|access|policy|budget|execution|runner)'
            r'(?:_[a-z0-9]{1,24}){1,8}', code
        ):
            result.add(code)
        elif isinstance(phase, str) and phase in PHASES:
            result.add(phase + '_blocked')
        else:
            result.add('operation_blocked')
    return sorted(result)


def clean_rows(items, historic=False):
    rows = []
    if not isinstance(items, list):
        return rows
    for item in items:
        if not isinstance(item, dict) or type(item.get('rank')) is not int or not 1 <= item['rank'] <= 15:
            continue
        kind = item.get('status')
        if kind not in ('published', 'recorded', 'duplicate', 'no_entry', 'paused'):
            continue
        key = item.get('id')
        row = {'rank': item['rank'], 'status': kind}
        if kind in ('published', 'recorded', 'duplicate'):
            if (not isinstance(key, str) or not ARTICLE_ID.fullmatch(key)
                    or item.get('unexpectedId') is True):
                continue
            row['id'] = key
            # Older publishers verified the feed but only constructed the article's URL.
            # Import their CMS receipt only. A new complete readback can verify it later.
            checks = item.get('languageChecks')
            # Accept legacy receipts with an extra retired language, but still
            # require a verified public readback for every active language.
            detail_ok = (isinstance(checks, dict) and LANGUAGES.issubset(checks)
                         and set(checks).issubset(LANGUAGES | {'sw'}) and all(
                             isinstance(checks[lang], dict) and checks[lang].get('verified') is True
                             for lang in LANGUAGES))
            row['verified'] = (not historic and item.get('verified') is True
                               and item.get('imageVerified') is True and detail_ok)
        rows.append(row)
    return rows


def read_report(path):
    try:
        file = github('contents/' + path + '?ref=main')
    except GithubError as exc:
        if exc.status == 404:
            return None, None
        raise
    if not isinstance(file, dict) or not re.fullmatch(r'[a-f0-9]{40}', str(file.get('sha', ''))):
        raise RuntimeError('invalid_github_report_metadata')
    sha = file['sha']
    if file.get('type') != 'file' or file.get('encoding') != 'base64':
        return sha, None
    try:
        document = json.loads(base64.b64decode(file['content']))
    except (KeyError, ValueError, UnicodeError, TypeError):
        return sha, None
    return sha, document


def owned(doc, hour):
    return (isinstance(doc, dict) and doc.get('format') == FORMAT and doc.get('hour') == hour
            and doc.get('origin') == 'automation' and isinstance(doc.get('attempts'), dict))


def cumulative(attempts, prior_rows):
    evidence = {}
    ids_at_rank = {}
    paused_ranks, missing_ranks, unranked_pauses = set(), set(), set()
    lists = [prior_rows]
    for run, events in attempts.items():
        for event in events:
            lists.append(event.get('results', []))
            counters = event.get('observed', {})
            rank = event.get('pausedAtRank')
            if rank:
                paused_ranks.add(rank)
            elif counters.get('pausedCount', 0):
                unranked_pauses.add(run)
    for rows in lists:
        for row in rows:
            rank, state = row['rank'], row['status']
            if state == 'paused':
                paused_ranks.add(rank)
                continue
            if state == 'no_entry':
                missing_ranks.add(rank)
                continue
            key = (rank, row['id'])
            ids_at_rank.setdefault(rank, set()).add(row['id'])
            seen = evidence.setdefault(key, {})
            seen[state] = seen.get(state, False) or row.get('verified') is True
    conflicts = sorted(rank for rank, ids in ids_at_rank.items() if len(ids) > 1)
    published, verified, links = set(), set(), []
    for (rank, article), statuses in sorted(evidence.items()):
        if rank in conflicts:
            continue
        if any(statuses.values()):
            verified.add(article)
            links.append({'rank': rank, 'id': article, 'url':
                          'https://buzzeur.byrvox.today/article/?id=' + article + '&lang=fr'})
        if 'published' in statuses and (statuses['published'] or statuses.get('recorded') is True):
            published.add(article)
    counts = {'newlyPublished': len(published), 'verifiedPublic': len(verified),
              'publishedReceipts': sum('published' in s for s in evidence.values()),
              'duplicates': sum('duplicate' in s for s in evidence.values()),
              'recorded': sum('recorded' in s for s in evidence.values()),
              'pausedCount': len(paused_ranks) + len(unranked_pauses), 'noEntry': len(missing_ranks)}
    return counts, links, conflicts


def save_report(hour, status, counters, regions, obstacles, results):
    """Merge a sanitized observation under its GitHub run/attempt, using blob-SHA CAS."""
    edition_time(hour)
    run, attempt = os.environ.get('GITHUB_RUN_ID', ''), os.environ.get('GITHUB_RUN_ATTEMPT', '')
    if (os.environ.get('GITHUB_REPOSITORY') != 'bv7k5ht77g-hue/BYRVOX'
            or os.environ.get('GITHUB_REF') != 'refs/heads/main'
            or not RUN.fullmatch(run) or not RUN.fullmatch(attempt) or status not in STATES):
        raise RuntimeError('invalid_hourly_report_origin')
    counters = counters if isinstance(counters, dict) else {}
    observation = {'status': status, 'regions': public_regions(regions), 'obstacles': public_obstacles(obstacles),
                   'results': clean_rows(results), 'observed': {k: counters[k] for k in COUNTERS
                   if type(counters.get(k)) is int and 0 <= counters[k] <= 1000}}
    paused_rank = counters.get('pausedAtRank')
    if type(paused_rank) is int and 1 <= paused_rank <= 15:
        observation['pausedAtRank'] = paused_rank
    stamp = datetime.now(timezone.utc).isoformat()
    attempt_key = run + '/' + attempt
    root = 'buzzeur-newswire/' + hour + '/'
    for retry in range(5):
        path = root + 'report.json'
        sha, current = read_report(path)
        historical = []
        if sha and not owned(current, hour):
            if isinstance(current, dict) and current.get('hour') == hour:
                historical = clean_rows(current.get('results'), historic=True)
            # Preserve legacy and manually authored reports byte-for-byte.
            path = root + 'automation-report.json'
            sha, current = read_report(path)
            if sha and not owned(current, hour):
                raise RuntimeError('manual_report_occupies_automation_path')
        document = dict(current or {'format': FORMAT, 'origin': 'automation', 'hour': hour, 'attempts': {}})
        if historical:
            existing = document.get('priorReceipts', [])
            historical = [row for row in historical if row not in existing]
            document['priorReceipts'] = existing + historical
        attempts = document['attempts']
        events = attempts.setdefault(attempt_key, [])
        duplicate = any(all(e.get(k) == v for k, v in observation.items())
                        and e.get('pausedAtRank') == observation.get('pausedAtRank') for e in events)
        counts, links, conflicts = cumulative(attempts, document.get('priorReceipts', []))
        if (duplicate and not historical and counts == document.get('counts')
                and links == document.get('verifiedLinks') and conflicts == document.get('conflictingRanks')):
            return {'path': path, 'commit': None, 'counts': counts}
        if not duplicate:
            events.append({**observation, 'checkedAt': stamp})
        counts, links, conflicts = cumulative(attempts, document.get('priorReceipts', []))
        latest = max(attempts, key=lambda k: tuple(int(n) for n in k.split('/')))
        document.update(status=attempts[latest][-1]['status'], counts=counts, verifiedLinks=links,
                        conflictingRanks=conflicts)
        data = (json.dumps(document, ensure_ascii=False, indent=2) + '\n').encode()
        payload = {'branch': 'main', 'message': f'Record BUZZEUR {hour} run {attempt_key}',
                   'content': base64.b64encode(data).decode('ascii')}
        if sha:
            payload['sha'] = sha
        try:
            response = github('contents/' + path, 'PUT', payload)
            commit = response['commit']['sha']
            if not re.fullmatch(r'[0-9a-f]{40}', str(commit)):
                raise ValueError
            return {'path': path, 'commit': commit, 'counts': counts}
        except GithubError as exc:
            if exc.status not in (409, 422) or retry == 4:
                raise
            time.sleep(0.25 * (2 ** retry))
        except (KeyError, TypeError, ValueError):
            raise RuntimeError('invalid_github_run_report_receipt') from None
