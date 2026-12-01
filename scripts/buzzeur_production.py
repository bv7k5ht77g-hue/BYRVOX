"""Run an approved BUZZEUR edition under the owner's current private settings."""
from copy import deepcopy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re

from buzzeur_approval import (ApprovalError, approve_edition, edition_time, existing_edition,
                              load_recent, read_api, registry_rows)
from buzzeur_editorial import EditorialError, prepare_edition
from buzzeur_portal_session import PortalError
from buzzeur_run_report import read_report, save_report


PUBLISHER = Path(__file__).with_name('publish-buzzeur.py')
STAGES = {
    'researching': 'Veille documentaire en cours.',
    'verifying': 'Vérification des sources et des photographies.',
    'writing': 'Rédaction du sujet vérifié.',
    'translating': 'Préparation des versions linguistiques.',
    'ready': 'Vérifications éditoriales effectuées.',
    'publishing': 'Livraison des rangs approuvés.',
}
COUNTERS = ('publishedReceipts', 'newlyPublished', 'duplicates', 'recorded', 'verifiedPublic',
            'previousWithoutPublicReadback', 'pausedCount', 'noEntry', 'selected', 'discarded', 'written')


class Changed(Exception):
    """The work prepared against a previous version needs to be reconsidered."""


class Paused(Exception):
    """The private portal does not authorize this slot."""


def reason(exc):
    status = getattr(exc, 'status', None)
    if isinstance(exc, PortalError):
        code = exc.code
    elif isinstance(exc, EditorialError):
        code = 'editorial_' + exc.code
    elif isinstance(exc, ApprovalError):
        code = str(exc)
    else:
        return 'execution_failed'
    if not isinstance(code, str) or not re.fullmatch(r'[a-z][a-z0-9_]{1,90}', code):
        return 'execution_failed'
    if type(status) is int and 100 <= status <= 599:
        return code + '_http_' + str(status)
    return code


def store_result(hour, status, observed, regions, obstacles, results, receipt=None):
    obstacles = list(dict.fromkeys(obstacles))
    result = {'hour': hour, 'status': status, 'observed': dict(observed),
              'counts': None, 'reportPath': None, 'reportCommit': None,
              'receipt': receipt, 'obstacles': obstacles}
    try:
        saved = save_report(hour, status, observed, regions, obstacles, results)
        result.update(counts=saved['counts'], reportPath=saved['path'], reportCommit=saved.get('commit'))
    except Exception as exc:
        result['status'] = 'blocked'
        result['obstacles'] = list(dict.fromkeys(obstacles + ['report_write_failed', reason(exc)]))
    return result


def record_blocked(hour, exc):
    """Record a session startup failure without attempting a private portal request."""
    return store_result(hour, 'blocked', dict.fromkeys(COUNTERS, 0), [], [reason(exc)], [])


def load_publisher():
    spec = importlib.util.spec_from_file_location('buzzeur_http_publisher', PUBLISHER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def review_rank(article, settings):
    """Evaluate an immutable approved rank again when its original preferences are unknown."""
    try:
        from buzzeur_editorial import review_approved_rank
    except ImportError:
        raise EditorialError('rank_review_unavailable') from None
    return review_approved_rank(article, settings) is True


def content_preferences(value):
    # Eligibility and cap are enforced separately for each actual delivery.
    return {k: v for k, v in value.items() if k not in {'enabled', 'maxArticles', 'schedule'}}


def historical_receipts(hour, articles, origin):
    """Return explicit CMS and ledger receipts belonging to these immutable ranks."""
    evidence = {}

    def include(row, from_registry=False):
        if not isinstance(row, dict):
            return
        rank = row.get('rank')
        state = row.get('status')
        article_id = row.get('articleId') or row.get('article_id') or row.get('id')
        if from_registry:
            edition = row.get('hour') or row.get('editionHour') or row.get('edition_hour')
            wire_id = row.get('id')
            if isinstance(wire_id, str) and wire_id.startswith('wire:'):
                # The historical CMS receipt uses wire:<UTC hour>:<decimal rank>,
                # with the actual article identity in a separate field.
                match = re.fullmatch(r'wire:' + re.escape(hour) + r':([1-9]|1[0-5])', wire_id)
                if not match or (edition is not None and edition != hour):
                    return
                wire_rank = int(match[1])
                if rank is not None and (type(rank) is not int or rank != wire_rank):
                    return
                rank = wire_rank
                article_id = row.get('articleId') or row.get('article_id')
            elif edition != hour:
                return
        if (type(rank) is not int or not 1 <= rank <= len(articles)
                or state not in {'published', 'recorded', 'duplicate'}
                or article_id != articles[rank - 1].get('eventKey') or row.get('unexpectedId')):
            return
        evidence.setdefault(rank, set()).add(state)

    registry = read_api(origin, '/api/buzzeur/newswire')
    for row in registry_rows(registry):
        include(row, from_registry=True)
    for filename in ('report.json', 'automation-report.json'):
        _, doc = read_report(f'buzzeur-newswire/{hour}/{filename}')
        if not isinstance(doc, dict) or doc.get('hour') != hour:
            continue
        batches = [doc.get('results', []), doc.get('priorReceipts', [])]
        for observations in (doc.get('attempts') or {}).values():
            batches.extend(e.get('results', []) for e in observations if isinstance(e, dict))
        for batch in batches:
            for row in batch or []:
                include(row)
    return evidence

class Edition:
    def __init__(self, hour, session, generation_blocker=None):
        self.hour, self.session = hour, session
        self.generation_blocker = generation_blocker
        self.config = None
        self.plans = []
        self.observed = dict.fromkeys(COUNTERS, 0)
        self.results, self.regions, self.obstacles = [], [], []
        self.no_portal = False
        self.known_preferences = {}
        self.editorial_discarded = 0

    def refresh(self, expected=None):
        try:
            config = self.session.config()
        except Exception:
            self.no_portal = True
            raise
        self.config = config
        if not config['settings']['value']['enabled'] or not config['due']:
            self.plans = []
            raise Paused()
        version = config['settings']['version']
        preferences = content_preferences(config['settings']['value'])
        if version in self.known_preferences and self.known_preferences[version] != preferences:
            raise PortalError('settings_changed_without_version')
        self.known_preferences[version] = deepcopy(preferences)
        if expected is not None and expected != version:
            raise Changed()
        return config['settings']

    def post(self, version, stage, detail, plans):
        try:
            return self.session.report(version, 'automation', stage, detail, plans=plans)
        except PortalError as exc:
            if exc.status == 409:
                raise Changed() from None
            if exc.status in (401, 403):
                self.no_portal = True
            raise

    def prepare(self):
        for attempt in range(3):
            owner = self.refresh()
            version, settings = owner['version'], owner['value']
            existing = existing_edition(self.hour)
            if existing is not None:
                return existing, True
            if self.generation_blocker:
                raise ApprovalError(self.generation_blocker)
            # A reader-requested, manually reviewed feature can be staged on
            # the approved main branch. It still passes the exact same source,
            # photograph, eight-language, ownership, and deduplication checks.
            commissioned = (Path(__file__).resolve().parents[1] / 'buzzeur-newswire' /
                            self.hour / 'commissioned-article.json')
            if commissioned.is_file():
                try:
                    candidate = json.loads(commissioned.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    raise ApprovalError('commissioned_candidate_unreadable') from None
                if not isinstance(candidate, dict) or candidate.get('verified') is not True:
                    raise ApprovalError('commissioned_candidate_unverified')
                # The user-commissioned article is already written in eight or nine
                # languages. Apply its dedicated factual and linguistic review;
                # do not treat it as an automatically translated draft.
                # All live-source, photograph and approval checks still follow.
                from buzzeur_commissioned import review as review_commissioned
                # A historical staged draft may contain the retired locale.
                # Remove it only from the in-memory candidate, never from a prior manifest.
                if isinstance(candidate.get('translations'), dict):
                    candidate['translations'].pop('sw', None)
                review_commissioned(candidate)
                translations = candidate['translations']
                french = translations.get('fr') or {}
                self.plans = [{
                    'id': candidate['eventKey'],
                    'title': french['title'][:200],
                    'category': candidate['category'],
                    'stage': 'ready',
                    'tone': settings.get('tone', 'factuel'),
                    'angle': french['excerpt'][:320],
                    'sourceCount': len(candidate.get('sources') or []),
                    'plannedFor': self.hour + ':00:00Z',
                }]
                self.post(version, 'verifying', STAGES['verifying'], self.plans)
                self.refresh(version)
                approval = approve_edition(
                    self.hour, [candidate], origin=self.session.origin,
                    max_articles=settings['maxArticles'], settings_version=version,
                    before_commit=lambda: self.refresh(version))
                self.observed['written'] = 1
                self.observed['discarded'] += len(approval['discarded'])
                if not approval['manifest']:
                    raise ApprovalError('commissioned_candidate_rejected_' +
                                        (approval['discarded'][0] if approval['discarded'] else 'empty'))
                return approval['manifest'], approval['reused']
            self.plans = []
            try:
                def notify(stage, plans):
                    self.refresh(version)
                    self.plans = deepcopy(plans)
                    self.post(version, stage, STAGES[stage], self.plans)

                recent = load_recent(self.hour, self.session.origin)
                draft = prepare_edition(self.hour, settings, recent, on_stage=notify)
                self.regions.extend(draft['regionsSearched'])
                codes = [str(c) for c in draft['discarded'] if re.fullmatch(r'[a-z][a-z0-9_]{1,70}', str(c))]
                self.obstacles.extend('editorial_' + c for c in dict.fromkeys(codes))
                self.editorial_discarded += len(draft['discarded'])
                self.observed['written'] = len(draft['articles'])
                self.observed['discarded'] = self.editorial_discarded
                self.refresh(version)
                if not draft['articles']:
                    self.obstacles.append('no_approved_candidates')
                    self.plans = []
                    return None, False
                approval = approve_edition(self.hour, draft['articles'], origin=self.session.origin,
                                           max_articles=settings['maxArticles'], settings_version=version,
                                           before_commit=lambda: self.refresh(version))
                self.observed['discarded'] += len(approval['discarded'])
                self.obstacles.extend('approval_' + c for c in dict.fromkeys(approval['discarded'])
                                      if isinstance(c, str) and re.fullmatch(r'[a-z][a-z0-9_]{1,70}', c))
                return approval['manifest'], approval['reused']
            except Changed:
                self.plans = []
                self.editorial_discarded += self.observed['written']
                self.observed.update(written=0, discarded=self.editorial_discarded)
        raise PortalError('settings_version_unstable')

    def deliver(self, manifest, reused):
        articles = manifest['articles']
        if not 1 <= len(articles) <= 15 or any(not isinstance(a, dict) for a in articles):
            raise ApprovalError('invalid_approved_manifest')
        self.observed['selected'] = len(articles)
        if edition_time(self.hour) > datetime.now(timezone.utc):
            raise PortalError('edition_hour_not_reached')
        approved_version = manifest.get('settingsVersion')
        known = self.known_preferences.get(approved_version)
        if approved_version is None:
            # Legacy two-field CMS manifests do not carry private settings.
            # Continue enforcing the current owner configuration each rank.
            approved_version = self.config['settings']['version']
            known = content_preferences(self.config['settings']['value'])
        if not self.plans:
            for article in articles:
                french = (article.get('translations') or {}).get('fr') or {}
                if not all(isinstance(french.get(k), str) for k in ('title', 'excerpt')):
                    continue
                self.plans.append({'id': article['eventKey'], 'title': french['title'][:200],
                                   'category': article['category'], 'stage': 'ready',
                                   'tone': self.config['settings']['value'].get('tone', 'factuel'),
                                   'angle': french['excerpt'][:320], 'sourceCount': len(article.get('sources') or []),
                                   'plannedFor': self.hour + ':00:00Z'})
        accepted = {}
        submitted, skipped = set(), set()
        known_receipts = None
        announced_version = None
        stop = None

        def history():
            nonlocal known_receipts
            if known_receipts is None:
                known_receipts = historical_receipts(self.hour, articles, self.session.origin)
            return known_receipts

        def allow(rank):
            nonlocal stop, announced_version
            try:
                for _ in range(3):
                    owner = self.refresh()
                    version, prefs = owner['version'], owner['value']
                    cap = prefs['maxArticles']
                    if rank > cap:
                        skipped.add(rank)
                        return False
                    if reused and cap < len(articles):
                        submitted.update(history())
                    if rank not in submitted and len(submitted) >= cap:
                        skipped.add(rank)
                        return False
                    if existing_edition(self.hour) != manifest:
                        raise ApprovalError('manifest_changed_before_delivery')
                    if version != approved_version and known != content_preferences(prefs):
                        key = (version, rank)
                        if key not in accepted:
                            accepted[key] = review_rank(articles[rank-1], prefs)
                        if not accepted[key]:
                            skipped.add(rank)
                            return False
                    try:
                        if announced_version != version:
                            selected = {a['eventKey'] for a in articles[:cap]}
                            self.plans = [p for p in self.plans if p['id'] in selected]
                            self.post(version, 'publishing', STAGES['publishing'], self.plans)
                            announced_version = version
                        self.refresh(version)
                    except Changed:
                        continue
                    submitted.add(rank)
                    return True
                raise PortalError('settings_version_unstable')
            except Exception as exc:
                stop = exc
                raise

        def checkpoint(receipt):
            # Persist the POST response before any other network read or later rank.
            save_report(self.hour, 'publishing', {}, [], [], [receipt])

        delivery = load_publisher().run_edition(self.hour, origin=self.session.origin,
                                               before_rank=allow, on_receipt=checkpoint)
        self.results = delivery['results']
        self.observed.update({k: v for k, v in delivery.items()
                              if k in (*COUNTERS, 'pausedAtRank') and type(v) is int})
        self.observed['discarded'] += len(skipped)
        if skipped:
            self.obstacles.append('settings_excluded_approved_ranks')
        if delivery.get('accessDenied'):
            self.no_portal = True
            self.obstacles.append('delivery_access_denied')
        # A lost response may have been followed by a 'recorded' receipt. A public
        # article's presence alone cannot establish the original insertion status.
        if stop is None and not delivery.get('accessDenied') and not self.no_portal:
            replays = [row for row in self.results if row.get('status') == 'recorded']
            if replays:
                known_receipts = None  # Re-read after the POST, including newly persisted checkpoints.
                prior = history()
                for replay in replays:
                    rank = replay['rank']
                    if replay.get('id') != articles[rank - 1].get('eventKey'):
                        self.obstacles.append('receipt_original_status_unconfirmed')
                        continue
                    states = prior.get(rank, set())
                    if 'published' in states:
                        self.results.append({'rank': rank, 'id': replay['id'], 'status': 'published',
                                             'verified': False})
                    elif 'duplicate' not in states:
                        self.obstacles.append('receipt_original_status_unconfirmed')
        if stop is not None:
            raise stop
        if delivery.get('errors'):
            self.obstacles.extend('delivery_' + p for p in dict.fromkeys(
                e.get('phase') for e in delivery['errors']) if p in
                {'manifest', 'configuration', 'delivery', 'preflight', 'verification', 'checkpoint'})
            for item in delivery['errors']:
                # Persist only a safe status code or known, non-sensitive outcome.
                # Never log the body of an arbitrary HTTP error response.
                message = item.get('error', '')
                match = (re.fullmatch(r'HTTP ([0-9]{3})(?::([a-z][a-z0-9_-]{0,60}))?', message)
                         if isinstance(message, str) else None)
                if match:
                    self.obstacles.append('delivery_http_' + match[1] +
                                          ('_' + match[2] if match[2] else ''))
                elif message == 'Writer reported no entry for approved rank':
                    self.obstacles.append('delivery_manifest_rank_missing')
                elif message == 'Writer did not confirm this delivery':
                    self.obstacles.append('delivery_receipt_unconfirmed')
                elif message == 'Invalid approved edition':
                    self.obstacles.append('delivery_manifest_unreadable')
                else:
                    self.obstacles.append('delivery_unclassified_response')
            raise ApprovalError('delivery_or_verification_failed')
        if delivery.get('paused'):
            self.plans = []
            raise Paused()

    def execute(self):
        status = 'completed'
        try:
            manifest, reused = self.prepare()
            if manifest is not None:
                self.deliver(manifest, reused)
        except Paused:
            status = 'skipped'
            if not self.results:
                self.observed['selected'] = 0
        except Exception as exc:
            status = 'blocked'
            self.obstacles.append(reason(exc))
            if getattr(exc, 'status', None) in (401, 403):
                self.no_portal = True
        # The terminal signal and the public ledger must refer to the same
        # set of verified insertions, including earlier attempts at this hour.
        saved = store_result(self.hour, status, self.observed, self.regions, self.obstacles, self.results)
        if saved['counts'] is None:
            return saved
        receipt = None
        if self.config is not None and not self.no_portal:
            for attempt in range(3):
                version = self.config['settings']['version']
                count = saved['counts']
                detail = (f"Passage {status}. Nouvelles publications vérifiées : {count['newlyPublished']}. "
                          f"Reçus recorded : {count['recorded']}, duplicate : {count['duplicates']}, "
                          f"paused : {count['pausedCount']}.")
                if self.obstacles:
                    detail += ' Contrôles : ' + ', '.join(dict.fromkeys(self.obstacles))[:240] + '.'
                try:
                    receipt = self.post(version, status, detail, [])
                    break
                except Changed:
                    if attempt < 2:
                        try:
                            self.config = self.session.config()
                            continue
                        except Exception as exc:
                            self.obstacles.append(reason(exc))
                    self.obstacles.append('settings_version_unstable')
                except Exception as exc:
                    self.obstacles.append(reason(exc))
                status = 'blocked'
                break
        if status != saved['status'] or set(self.obstacles) != set(saved['obstacles']):
            saved = store_result(self.hour, status, self.observed, self.regions, self.obstacles, self.results)
        saved['receipt'] = receipt
        return saved


def run(hour, session, generation_blocker=None):
    return Edition(hour, session, generation_blocker).execute()
