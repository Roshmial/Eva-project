"""Checkpoint collected batches only after Hermes delivers their digest and CSV."""
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from telegram_monitor_pipeline import parse_dt

JOB_NAME = 'daily-telegram-it-consulting-digest'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_state(path, state):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(state, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


class Catchup:
    def __init__(self, cron_dir, state_path):
        self.cron_dir = cron_dir
        self.state_path = state_path
        jobs = [j for j in read_json(cron_dir / 'jobs.json')['jobs'] if j['name'] == JOB_NAME]
        if len(jobs) != 1:
            raise ValueError('Не удалось однозначно определить cron-задачу дайджеста')
        self.job_id = jobs[0]['id']
        self.state = read_json(state_path) if state_path.exists() else {'after': None}

    def executions(self, condition, params=()):
        db = self.cron_dir / 'executions.db'
        with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
            return conn.execute(
                f'SELECT id, status, delivery_outcome FROM executions WHERE job_id=? AND {condition}',
                (self.job_id, *params),
            ).fetchall()

    def running_id(self):
        rows = self.executions("status='running'")
        if len(rows) != 1:
            raise RuntimeError('Не удалось однозначно определить текущий запуск дайджеста')
        return rows[0][0]

    def reconcile(self):
        """Return False while the prior attempt still owns delivery."""
        pending = self.state.get('pending')
        if not pending:
            return True
        rows = self.executions('id=?', (pending['execution_id'],))
        if rows:
            _, status, delivery = rows[0]
            if status in ('claimed', 'running') or delivery == 'queued':
                return False
            if status == 'completed' and delivery == 'delivered' and self.has_attachment(pending['csv_path']):
                self.state = {'after': pending['through']}
                return True
        self.state.pop('pending')
        return True

    def has_attachment(self, csv_path):
        marker = f'MEDIA:{csv_path}'
        for path in (self.cron_dir / 'output' / self.job_id).glob('*.md'):
            _, boundary, response = path.read_text(encoding='utf-8').rpartition('\n## Response\n')
            lines = response.strip().splitlines()
            if boundary and lines and lines[-1].strip() == marker and any(
                'Обработано непустых сообщений:' in line for line in lines[:-1]
            ):
                return True
        return False

    def reports(self, latest, reports_dir):
        upper = parse_dt(latest['started_at'])
        lower = parse_dt(self.state['after']) if self.state.get('after') else None
        covered = set(self.state.get('covered', []))
        reports = {}
        if lower is not None:
            for path in reports_dir.glob('collect_*.json'):
                report = read_json(path)
                started = parse_dt(report['started_at'])
                if lower < started <= upper:
                    reports[started] = report
        if lower is None or upper > lower:
            reports[upper] = latest
        return [r for _, r in sorted(reports.items())
                if r['status'] == 'ok' and r['started_at'] not in covered]

    def save(self):
        write_state(self.state_path, self.state)

    def stage(self, execution_id, through, csv_path):
        self.state['pending'] = {'execution_id': execution_id, 'through': through, 'csv_path': csv_path}
        self.save()


def merged_summary(reports):
    posts = {}
    sources = {}
    for report in reports:
        path = Path(report['collector_payload']['summary_input'])
        payload = read_json(path)
        messages = payload['messages']
        if not messages or len(messages) != payload['non_empty_messages']:
            raise ValueError(f'Некорректный набор сообщений: {path}')
        for post in messages:
            if post.get('chat') and post.get('id') is not None:
                key = (post['chat'].casefold().lstrip('@'), post['id'])
            else:
                key = post['original_url']
            posts[key] = post
            sources[key] = report['started_at']
    return {
        'messages': list(posts.values()), 'non_empty_messages': len(posts),
        'collection_by_url': {post['original_url']: sources[key] for key, post in posts.items()},
    }
