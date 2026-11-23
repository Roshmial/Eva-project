import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
import csv

import build_digest_context as entry
import telegram_monitor_pipeline as pipeline
from digest_catchup import Catchup, JOB_NAME, merged_summary, write_state


class CatchupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cron = self.root / 'cron'
        self.out = self.cron / 'output' / 'digest'
        self.out.mkdir(parents=True)
        self.state = self.root / 'checkpoint.json'
        (self.cron / 'jobs.json').write_text(json.dumps({'jobs': [{'id': 'digest', 'name': JOB_NAME}]}))
        self.conn = sqlite3.connect(self.cron / 'executions.db')
        self.addCleanup(self.conn.close)
        self.conn.execute('CREATE TABLE executions(id TEXT, job_id TEXT, status TEXT, delivery_outcome TEXT)')
        self.base = datetime.now(timezone.utc) - timedelta(hours=5)
        self.a = self.report(0, [1, 2])
        self.b = self.report(1, [2, 3])
        self.empty = self.report(2, [])
        self.checkpoint = {'after': (self.base - timedelta(days=1)).isoformat()}
        write_state(self.state, self.checkpoint)

    def report(self, offset, ids):
        ts = (self.base + timedelta(hours=offset)).isoformat()
        path = self.root / f'summary_{offset}.json'
        path.write_text(json.dumps({'non_empty_messages': len(ids), 'messages': [
            dict(chat='test', id=i, text='Обзор рынка облачных услуг.', date=ts, original_url=f'https://t.me/test/{i}') for i in ids
        ]}))
        report = dict(started_at=ts, status='ok' if ids else 'no_new_messages', collector_payload={'summary_input': str(path)})
        (self.root / f'collect_{offset}.json').write_text(json.dumps(report))
        return report

    def record(self, status, delivery, run='attempt'):
        self.conn.execute('DELETE FROM executions WHERE id=?', (run,))
        self.conn.execute('INSERT INTO executions VALUES (?, ?, ?, ?)', (run, 'digest', status, delivery))
        self.conn.commit()

    def queue(self):
        return Catchup(self.cron, self.state)

    def stage(self):
        self.queue().stage('attempt', self.a['started_at'], '/prior.csv')

    def test_generation_error_notice_is_not_a_digest(self):
        self.stage()
        self.record('failed', 'delivered')
        q = self.queue()
        self.assertTrue(q.reconcile())
        self.assertEqual(q.reports(self.b, self.root), [self.a, self.b])
        self.assertEqual(merged_summary([self.a, self.b])['non_empty_messages'], 3)

    def test_success_without_attachment_and_failed_delivery_keep_batches(self):
        for status, outcome in [('completed', 'delivered'), ('completed', 'failed'), ('unknown', None)]:
            with self.subTest(outcome=outcome):
                self.stage()
                self.record(status, outcome)
                (self.out / 'attempt.md').write_text('MEDIA:/prior.csv\n## Response\n\nДанные недоступны')
                q = self.queue()
                self.assertTrue(q.reconcile())
                self.assertEqual(q.reports(self.b, self.root), [self.a, self.b])

    def test_queued_delivery_waits_and_success_removes_only_its_batch(self):
        self.stage()
        self.record('completed', 'queued')
        self.assertFalse(self.queue().reconcile())
        self.record('completed', 'delivered')
        (self.out / 'attempt.md').write_text('\n## Response\n\nОбработано непустых сообщений: 2; в дайджесте: 1.\nMEDIA:/prior.csv\n')
        q = self.queue()
        self.assertTrue(q.reconcile())
        self.assertEqual(q.reports(self.b, self.root), [self.b])
        self.assertEqual(q.reports(self.a, self.root), [])

    def test_bootstrap_excludes_already_delivered_later_get(self):
        write_state(self.state, {**self.checkpoint, 'covered': [self.b['started_at']]})
        self.assertEqual(self.queue().reports(self.empty, self.root), [self.a])

    def test_real_preflight_carries_backlog_on_empty_day_into_full_csv(self):
        self.stage()
        self.record('failed', 'delivered')
        self.record('running', None, 'today')
        # No network: real classification, selection, CSV and checkpoint against a temporary cron store.
        with patch.dict('os.environ', {'HERMES_HOME': str(self.root)}), \
             patch.multiple(entry, RUNTIME_ROOT=self.root, REPORTS_DIR=self.root), \
             patch.object(entry, 'load_latest_collection_report', return_value=self.empty), \
             patch.multiple(pipeline, CACHE_DOCS_DIR=self.root), patch.object(pipeline, 'ensure_dirs'), \
             redirect_stdout(StringIO()) as stdout:
            (self.root / 'digest_delivery_checkpoint.json').write_bytes(self.state.read_bytes())
            self.assertEqual(entry.main(scheduled=True), 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result['collector_status'], 'ok')
        self.assertTrue(result['has_catchup'])
        payload = json.loads(Path(result['digest_payload_path']).read_text())
        self.assertEqual(payload['top_candidates'], [])
        self.assertEqual({row['id'] for items in payload['catchup_daily_shortlists'].values() for row in items}, {1, 2, 3})
        with open(result['csv_path'], encoding='utf-8-sig', newline='') as f:
            self.assertEqual([r['ссылка'] for r in csv.DictReader(f)], [f'https://t.me/test/{i}' for i in (1, 2, 3)])
        pending = json.loads((self.root / 'digest_delivery_checkpoint.json').read_text())['pending']
        self.assertEqual(pending['execution_id'], 'today')
        self.assertEqual(pending['through'], self.empty['started_at'])

    def test_daily_shortlists_are_capped_and_fresh_posts_are_separate(self):
        first = self.report(-48, range(1, 16))
        second = self.report(-24, range(16, 29))
        fresh = self.report(0, [28, 29])
        merged = merged_summary([first, second, fresh])
        merged['current_collection'] = fresh['started_at']
        summary = self.root / 'merged.json'
        summary.write_text(json.dumps(merged))
        with patch.multiple(pipeline, CACHE_DOCS_DIR=self.root), patch.object(pipeline, 'ensure_dirs'):
            payload = pipeline.build_digest_payload(summary)
        groups = list(payload['catchup_daily_shortlists'].values())
        self.assertEqual([len(group) for group in groups], [10, 10])
        self.assertEqual({row['id'] for row in payload['top_candidates']}, {28, 29})
        self.assertTrue(all(row['id'] <= 15 for row in groups[0]))
        self.assertTrue(all(16 <= row['id'] < 28 for row in groups[1]))
        self.assertEqual(payload['rows_total'], 29)


if __name__ == '__main__':
    unittest.main()
