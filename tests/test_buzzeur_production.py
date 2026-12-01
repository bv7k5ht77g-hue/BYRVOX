"""Offline regression tests for BUZZEUR's hourly authorization, retries and rank caps."""
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import buzzeur_production as production
from buzzeur_portal_session import PortalError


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
        self.history = self.mock('historical_ranks', return_value=set())
        self.deliver = self.mock('load_publisher', return_value=SimpleNamespace(run_edition=self.fake_publisher))
        self.after_rank = lambda rank: None

    def mock(self, name, **kwargs):
        return self.stack.enter_context(patch.object(production, name, **kwargs))

    def article(self, rank):
        return {'eventKey': f'test-title-{rank}', 'category': 'buzz', 'sources': [],
                'translations': {'fr': {'title': f'Titre {rank}', 'excerpt': 'Une description.'}}}

    def fake_publisher(self, hour, origin, before_rank):
        out = {'results': [], 'errors': [], 'accessDenied': False}
        for rank in range(len(self.manifest['articles']), 0, -1):
            try:
                if before_rank(rank) is False:
                    continue
                self.sent.append(rank)
                article_id = self.manifest['articles'][rank-1]['eventKey']
                out['results'].append({'rank': rank, 'status': 'recorded', 'id': article_id})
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
        self.history.return_value = {3}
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


if __name__ == '__main__':
    unittest.main()
