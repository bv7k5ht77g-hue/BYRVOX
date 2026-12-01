"""Offline regression tests for BUZZEUR's hourly authorization, retries and rank caps."""
from contextlib import ExitStack
import io
import urllib.error
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import buzzeur_production as production
from buzzeur_portal_session import PortalError
from buzzeur_run_report import cumulative, clean_rows


read_history = production.historical_receipts
load_real_publisher = production.load_publisher


HOUR = '2026-11-28T08'


class Session:
    origin = 'https://byrvox.today'

    def __init__(self):
        self.value = {'enabled': True, 'maxArticles': 3, 'tone': 'factuel'}
        self.version, self.due = 1, True
        self.reports = []

    def config(self):
        return {'settings': {'version': self.version, 'value': deepcopy(self.value)}, 'due': self.due}

    def report(self, version, origin, stage, detail, plans):
        if version != self.version:
            raise PortalError('portal_report_rejected', 409)
        self.reports.append((origin, stage, plans))
        return {'id': HOUR + ':' + origin, 'settingsVersion': version, 'stage': stage}


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.stack = self.enterContext(ExitStack())
        self.session = Session()
        self.details = []
        self.manifest = None
        self.sent = []
        self.observations = []

        def persist(hour, status, counters, regions, obstacles, results):
            self.observations.append((hour, status, deepcopy(counters), list(results)))
            return {'path': 'report.json', 'commit': 'test', 'counts': dict(counters)}

        self.mock('save_report', side_effect=persist)
        self.recent = self.mock('load_recent', return_value=[])
        self.mock('existing_edition', side_effect=lambda hour: self.manifest)
        self.research = self.mock('prepare_edition', side_effect=AssertionError('unexpected research'))
        self.approve = self.mock('approve_edition', side_effect=AssertionError('unexpected approval'))
        self.review = self.mock('review_rank', side_effect=AssertionError('unexpected rank review'))
        self.history = self.mock('historical_receipts', return_value={})
        self.deliver = self.mock('load_publisher', return_value=SimpleNamespace(run_edition=self.fake_publisher))
        self.after_rank = lambda rank: None

    def mock(self, name, **kwargs):
        return self.stack.enter_context(patch.object(production, name, **kwargs))

    def article(self, rank):
        return {'eventKey': f'test-title-{rank}', 'category': 'buzz', 'sources': [],
                'translations': {'fr': {'title': f'Titre {rank}', 'excerpt': 'Une description.'}}}

    def fake_publisher(self, hour, origin, before_rank, on_receipt):
        out = {'results': [], 'errors': [], 'accessDenied': False}
        for rank in range(len(self.manifest['articles']), 0, -1):
            try:
                if before_rank(rank) is False:
                    continue
                self.sent.append(rank)
                article_id = self.manifest['articles'][rank-1]['eventKey']
                out['results'].append({'rank': rank, 'status': 'recorded', 'id': article_id})
                on_receipt(out['results'][-1])
                self.after_rank(rank)
            except Exception as exc:
                out['accessDenied'] = getattr(exc, 'status', None) in (401,403)
                out['errors'].append({'rank':rank,'phase':'preflight'})
                break
        out.update(recorded=len(self.sent), newlyPublished=0)
        return out

    def test_disabled_or_not_due_precedes_any_editorial_work(self):
        for enabled, due in ((False, True), (True, False)):
            with self.subTest(enabled=enabled, due=due):
                self.session.value['enabled'], self.session.due = enabled, due
                out = production.run(HOUR, self.session)
                self.assertEqual((out['status'], out['observed']['selected']), ('skipped', 0))
                self.assertEqual(self.session.reports[-1], ('automation', 'skipped', []))
                self.recent.assert_not_called()
                self.deliver.assert_not_called()

    def test_report_conflict_regenerates_under_new_owner_version_before_approval(self):
        versions = []
        old_report = self.session.report
        def conflict_once(version, origin, stage, detail, plans):
            if stage == 'researching' and version == 1:
                self.session.version = 2
                self.session.value['tone'] = 'analytique'
                raise PortalError('portal_report_rejected', 409)
            return old_report(version, origin, stage, detail, plans)
        self.session.report = conflict_once
        def make_draft(hour, value, recent, on_stage):
            versions.append(value['tone'])
            on_stage('researching', [])
            return {'articles':[self.article(1)], 'discarded':[], 'regionsSearched':['Canada']}
        self.research.side_effect = make_draft
        def approve(hour, articles, *, origin, max_articles, before_commit, settings_version):
            self.assertEqual(settings_version, 2)
            before_commit()
            self.manifest = {'hour':hour, 'settingsVersion':settings_version, 'articles':articles}
            return {'manifest':self.manifest, 'reused':False, 'discarded':[], 'commit':'test'}
        self.approve.side_effect = approve
        out = production.run(HOUR, self.session)
        self.assertEqual(versions, ['factuel', 'analytique'])
        self.assertEqual((out['status'], self.sent), ('completed', [1]))
        self.approve.assert_called_once()
        self.assertEqual(out['observed']['newlyPublished'], 0)
        self.assertEqual(out['receipt']['settingsVersion'], 2)

    def test_isolated_resumption_rechecks_preferences_and_counts_prior_ranks_in_new_cap(self):
        self.manifest = {'hour':HOUR, 'settingsVersion':1, 'articles':[self.article(n) for n in range(1,4)]}
        self.session.version, self.session.value['maxArticles'] = 2, 2
        self.history.return_value = {3: {'recorded'}}
        self.review.side_effect = lambda article, settings: article['eventKey'] == 'test-title-1'
        out = production.run(HOUR, self.session)
        self.assertEqual((out['status'], self.sent), ('completed', [1]))
        self.assertEqual(self.review.call_count, 2)
        self.assertEqual(out['observed']['recorded'], 1)
        self.assertEqual(out['observed']['newlyPublished'], 0)
        self.research.assert_not_called()
        self.approve.assert_not_called()

    def test_pause_after_one_receipt_preserves_it_without_dispatching_more(self):
        self.manifest = {'hour':HOUR, 'settingsVersion':1, 'articles':[self.article(n) for n in range(1,4)]}
        self.after_rank = lambda rank: setattr(self.session, 'due', False)
        out = production.run(HOUR, self.session)
        self.assertEqual((out['status'], self.sent), ('skipped', [3]))
        self.assertEqual((out['observed']['recorded'], out['observed']['newlyPublished']), (1, 0))
        self.assertEqual(self.session.reports[-1], ('automation', 'skipped', []))
        self.assertEqual(self.observations[-1][3][0]['rank'], 3)

    def test_denied_configuration_stops_without_private_reporting(self):
        self.session.config = lambda: (_ for _ in ()).throw(PortalError('portal_config_rejected', 403))
        out = production.run(HOUR, self.session)
        self.assertEqual((out['status'], self.session.reports, self.sent), ('blocked', [], []))
        self.assertIn('portal_config_rejected_http_403', out['obstacles'])
        self.recent.assert_not_called()
        self.deliver.assert_not_called()

    def test_failed_session_start_can_be_recorded_without_a_session(self):
        out = production.record_blocked(HOUR, PortalError('portal_initialization_failed'))
        self.assertEqual((out['status'], out['receipt'], out['reportPath']), ('blocked', None, 'report.json'))
        self.assertEqual(out['observed']['selected'], 0)


    def test_lost_response_reconciles_only_explicit_matching_receipts(self):
        row = {'hour': HOUR, 'rank': 1, 'articleId': 'test-title-1', 'status': 'published'}
        self.mock('read_api', return_value={'recent': [row, {**row, 'rank': 2},
            {**row, 'hour': HOUR + '1'}, {**row, 'rank': 3, 'articleId': 'test-title-3', 'status': 'recorded'},
            {'id': 'test-title-2', 'status': 'published'}]})
        self.mock('read_report', return_value=(None, {'hour': HOUR, 'results': [
            {'rank': 2, 'id': 'test-title-1', 'status': 'published'}]}))
        self.assertEqual(read_history(HOUR, [self.article(n) for n in range(1, 4)], self.session.origin),
                         {1: {'published'}, 3: {'recorded'}})

    def test_registry_wire_identifier_requires_exact_hour_rank_article_and_state(self):
        wire = {'id': 'wire:' + HOUR + ':2', 'status': 'published', 'articleId': 'test-title-2'}
        self.mock('read_api', return_value={'recent': [wire,
            {**wire, 'id': HOUR + ':1', 'articleId': 'test-title-1'},
            {**wire, 'id': 'wire:' + HOUR + ':01', 'articleId': 'test-title-1'},
            {**wire, 'id': 'wire:' + HOUR + ':1', 'articleId': 'test-title-2'},
            {**wire, 'id': 'wire:' + HOUR + ':1', 'articleId': 'test-title-1', 'rank': 2},
            {**wire, 'id': 'wire:' + HOUR + ':3', 'articleId': 'test-title-3', 'status': 'ready'},
            {**wire, 'id': 'wire:' + HOUR + ':1', 'hour': '2026-11-28T09', 'articleId': 'test-title-1'}]})
        self.mock('read_report', return_value=(None, None))
        self.assertEqual(read_history(HOUR, [self.article(n) for n in range(1, 4)], self.session.origin),
                         {2: {'published'}})

    def test_each_post_retry_rechecks_settings_and_can_skip(self):
        publisher = load_real_publisher()
        transient = urllib.error.HTTPError('https://example.invalid', 503, 'busy', {}, io.BytesIO())
        from unittest.mock import Mock
        opener = Mock()
        opener.open.side_effect = transient
        guard = Mock(side_effect=[True, False])
        with patch.object(publisher.urllib.request, 'build_opener', return_value=opener), patch.object(publisher.time, 'sleep'):
            with self.assertRaises(publisher.RankExcluded):
                publisher.request_json('https://example.invalid', {'rank': 1}, before_attempt=guard)
        self.assertEqual(guard.call_count, 2)
        self.assertEqual(opener.open.call_count, 1)

    def test_checkpoint_precedes_next_rank_and_cumulative_terminal_signal(self):
        self.manifest = {'hour': HOUR, 'settingsVersion': 1, 'articles': [self.article(1), self.article(2)]}
        self.history.return_value = {1: {'published'}, 2: {'recorded'}}
        old_report = self.session.report
        def capture(version, origin, stage, detail, plans):
            if stage == 'completed':
                self.details.append(detail)
            return old_report(version, origin, stage, detail, plans)
        self.session.report = capture
        attempts = {'100/1': []}
        def persist(hour, status, counters, regions, obstacles, results):
            rows = clean_rows(results)
            attempts['100/1'].append({'results': rows, 'status': status})
            self.observations.append((hour, status, dict(counters), list(rows)))
            return {'path': 'report.json', 'commit': 'test', 'counts': cumulative(attempts, [])[0]}
        production.save_report.side_effect = persist
        def resume(hour, *, origin, before_rank, on_receipt):
            rows = []
            for rank in [2, 1]:
                self.assertTrue(before_rank(rank))
                row = {'rank': rank, 'id': self.article(rank)['eventKey'], 'status': 'recorded', 'verified': False}
                on_receipt(row)
                self.assertEqual(self.observations[-1][1], 'publishing')
                self.assertEqual(self.observations[-1][3][0]['rank'], rank)
                row.update(verified=True, imageVerified=True, languageChecks={lang: {'verified': True}
                           for lang in ('fr','en','es','it','ar','ko','ru','zh')})
                rows.append(row)
            return {'results': rows, 'errors': [], 'recorded': 2, 'newlyPublished': 0}
        self.deliver.return_value = SimpleNamespace(run_edition=resume)
        out = production.run(HOUR, self.session)
        self.assertEqual(out['counts']['newlyPublished'], 1)
        self.assertEqual(out['observed']['newlyPublished'], 0)
        self.assertIn('Nouvelles publications vérifiées : 1.', self.details[-1])
        self.assertIn('receipt_original_status_unconfirmed', out['obstacles'])
        self.assertEqual(len(self.observations), 3)



class CommissioningGuardTests(unittest.TestCase):
    def test_unqualified_translation_blocks_due_hour_and_pause_takes_priority(self):
        from contextlib import nullcontext, redirect_stdout
        from io import StringIO
        import buzzeur_hourly as hourly
        for due, enabled, expected in ((True, True, 'blocked'), (False, True, 'skipped'),
                                       (True, False, 'skipped')):
            with self.subTest(due=due, enabled=enabled), ExitStack() as scope:
                session = Session()
                scope.enter_context(patch('buzzeur_approval.existing_edition', return_value=None))
                session.due = due
                session.value['enabled'] = enabled
                scope.enter_context(patch.object(hourly, 'PortalSession', return_value=nullcontext(session)))
                scope.enter_context(patch.object(hourly, 'EDITORIAL_BLOCKER', 'editorial_translation_fidelity_unverified'))
                stored = scope.enter_context(patch('buzzeur_run_report.save_report', return_value={'counts':{}}))
                scope.enter_context(redirect_stdout(StringIO()))
                if expected == 'blocked':
                    with self.assertRaises(SystemExit) as failure:
                        hourly.preflight(HOUR)
                    self.assertEqual(failure.exception.code, 1)
                else:
                    hourly.preflight(HOUR)
                self.assertEqual(session.reports, [('automation', expected, [])])
                self.assertEqual(stored.call_args.args[1:3], (expected, {'selected':0}))

class ActiveLanguageTests(unittest.TestCase):
    def test_all_active_components_share_eight_language_contract(self):
        from buzzeur_languages import LANGUAGES
        from buzzeur_approval import LANGUAGES as approval
        from buzzeur_commissioned import LANGUAGES as commissioned, MEANING
        from buzzeur_editorial import TARGETS
        from buzzeur_run_report import LANGUAGES as reporting
        expected = {'fr','en','es','it','zh','ko','ru','ar'}
        self.assertEqual(LANGUAGES, expected)
        self.assertEqual(approval, expected)
        self.assertEqual(set(commissioned), expected)
        self.assertEqual(set(MEANING), expected)
        self.assertEqual(set(TARGETS) | {'fr'}, expected)
        self.assertEqual(reporting, expected)
        self.assertEqual(set(load_real_publisher().LANGUAGES), expected)

    def test_readback_requires_all_active_languages_and_accepts_legacy_receipts(self):
        from buzzeur_languages import LANGUAGES
        row = {'rank': 1, 'id': 'verified-article', 'status': 'published',
               'verified': True, 'imageVerified': True,
               'languageChecks': {lang: {'verified': True} for lang in LANGUAGES}}
        self.assertTrue(clean_rows([row])[0]['verified'])
        row['languageChecks']['sw'] = {'verified': True}
        self.assertTrue(clean_rows([row])[0]['verified'])
        row['languageChecks'].pop('ar')
        self.assertFalse(clean_rows([row])[0]['verified'])

    def test_workflow_has_no_retired_translation_gate(self):
        workflow = (Path(__file__).resolve().parents[1] /
                    '.github/workflows/buzzeur-hourly.yml').read_text()
        for retired in ('buzzeur_swahili.py', 'swahili-test:', 'BUZZEUR_MT_DIR', 'buzzeur-mt'):
            self.assertNotIn(retired, workflow)
        self.assertIn('pillow', workflow)
        self.assertIn('scripts/buzzeur_hourly.py', workflow)

class NetflixCommissionedTests(unittest.TestCase):
    def candidate(self):
        # Synthetic strings test the validation contract; they are not articles.
        from buzzeur_commissioned import NETFLIX_KEY, NETFLIX_IMAGE, NETFLIX_TERMS
        translations = {}
        for lang, (appeal, replica, not_original) in NETFLIX_TERMS.items():
            if lang in ('zh', 'ko'):
                unit = '万' if lang == 'zh' else '만'
                quantities = ' '.join(f'{n}{unit}' for n in (42, 32, 10))
            elif lang in ('ru', 'ar'):
                unit = 'тысяч' if lang == 'ru' else 'ألف'
                quantities = ' '.join(f'{n} {unit}' for n in (420, 320, 100))
            else:
                quantities = '420 000 320 000 100 000'
            translations[lang] = {
                'title': f'Test {lang}',
                'excerpt': 'Synthetic validation fixture',
                'alt': replica,
                'imageCredit': f'{replica}; {not_original}; APK; CC BY 4.0',
                'body': [
                    f'{lang}: 2019 Netflix Services Italy, Eagle Pictures and Panorama Films.',
                    f'{lang}: 2026 {quantities}. ' + 'Synthetic validation fixture. ' * 3,
                    f'{lang}: {appeal}. ' + 'Synthetic validation fixture. ' * 3,
                    f'{lang}: ' + 'Synthetic validation fixture. ' * 3,
                ],
            }
        return {'eventKey': NETFLIX_KEY, 'category': 'cine-series', 'verified': True,
                'eventDate': '2026-10-08', 'translations': translations,
                'photo': {'sourceUrl': NETFLIX_IMAGE, 'credit': 'APK',
                          'license': 'CC BY 4.0',
                          'licenseUrl': 'https://creativecommons.org/licenses/by/4.0/'}}

    def test_netflix_specific_dispatch_accepts_all_eight_locales(self):
        from buzzeur_commissioned import review
        self.assertTrue(review(self.candidate()))

    def test_netflix_rejects_missing_or_retired_locale(self):
        from buzzeur_commissioned import review
        from buzzeur_approval import ApprovalError
        for mode in ('missing', 'retired'):
            with self.subTest(mode=mode):
                candidate = self.candidate()
                if mode == 'missing':
                    candidate['translations'].pop('ar')
                else:
                    candidate['translations']['sw'] = deepcopy(candidate['translations']['en'])
                with self.assertRaisesRegex(ApprovalError, 'commissioned_eight_languages_required'):
                    review(candidate)

    def test_netflix_rejects_wrong_amounts_and_incomplete_translation(self):
        from buzzeur_commissioned import review
        from buzzeur_approval import ApprovalError
        candidate = self.candidate()
        candidate['translations']['zh']['body'][1] = candidate['translations']['zh']['body'][1].replace('42万', '43万')
        with self.assertRaisesRegex(ApprovalError, 'commissioned_translation_facts_unconfirmed'):
            review(candidate)
        candidate = self.candidate()
        candidate['translations']['fr']['body'].pop()
        with self.assertRaisesRegex(ApprovalError, 'commissioned_translation_incomplete'):
            review(candidate)

    def test_netflix_rejects_misleading_caption_and_photo_license(self):
        from buzzeur_commissioned import review
        from buzzeur_approval import ApprovalError
        candidate = self.candidate()
        candidate['translations']['en']['imageCredit'] = 'Original in Florence. APK; CC BY 4.0'
        with self.assertRaisesRegex(ApprovalError, 'commissioned_photo_attribution_unverified'):
            review(candidate)
        candidate = self.candidate()
        candidate['photo']['license'] = 'Unknown'
        with self.assertRaisesRegex(ApprovalError, 'commissioned_photo_attribution_unverified'):
            review(candidate)


if __name__ == '__main__':
    unittest.main()
