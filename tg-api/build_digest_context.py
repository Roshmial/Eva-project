import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from digest_catchup import Catchup, merged_summary
from telegram_monitor_pipeline import MSK, build_digest_payload, load_latest_collection_report, parse_dt
from tg_instance_paths import POINTER_PATH, REPORTS_DIR, RUNTIME_ROOT
from tg_monitor_settings import DEFAULT_CONFIG_NAME, DEFAULT_PROFILE_NAME

MAX_COLLECTION_AGE_HOURS = 18


def main(*, scheduled=False, preview=False) -> int:
    report = load_latest_collection_report()
    if not report:
        raise SystemExit("Не найден отчёт сборщика. Сначала нужно выполнить collect_daily_pipeline.py")

    started_at_raw = report.get("started_at")
    if not started_at_raw:
        raise SystemExit("В отчёте сборщика отсутствует started_at")

    started_at = parse_dt(started_at_raw)
    age = datetime.now(timezone.utc) - started_at.astimezone(timezone.utc)
    if age > timedelta(hours=MAX_COLLECTION_AGE_HOURS):
        raise SystemExit(f"Последний отчёт сборщика устарел: age_hours={age.total_seconds() / 3600:.2f}")

    if report.get("status") not in {"ok", "no_new_messages"}:
        raise SystemExit(f"Последний отчёт сборщика в некорректном статусе: {report.get('status')}")

    catchup = None
    execution_id = ''
    reports = [report] if report['status'] == 'ok' else []
    if scheduled or preview:
        home = Path(os.environ.get('HERMES_HOME') or Path.home() / '.hermes').resolve()
        catchup = Catchup(home / 'cron', RUNTIME_ROOT / 'digest_delivery_checkpoint.json')
        if not catchup.reconcile():
            print(json.dumps({'wakeAgent': False, 'reason': 'previous_delivery_pending'}))
            return 0
        execution_id = catchup.running_id() if scheduled else ''
        if not catchup.state.get('after'):
            catchup.state['after'] = (started_at - timedelta(microseconds=1)).isoformat()
        if scheduled:
            catchup.save()
        reports = catchup.reports(report, REPORTS_DIR)

    if not reports:
        if report['status'] == 'ok':
            print(json.dumps({'wakeAgent': False, 'reason': 'already_delivered'}))
            return 0
        print(json.dumps({
            "collector_status": "no_new_messages",
            "report_path": report.get("_path") or str(POINTER_PATH),
            "non_empty_messages": 0,
        }, ensure_ascii=False))
        return 0

    summary_input = reports[-1]['collector_payload']['summary_input']
    has_catchup = any(r['started_at'] != started_at_raw for r in reports)
    if has_catchup:
        merged = merged_summary(reports)
        merged['current_collection'] = started_at_raw
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'combined_summary.json'
            path.write_text(json.dumps(merged, ensure_ascii=False), encoding='utf-8')
            digest_payload = build_digest_payload(path, DEFAULT_CONFIG_NAME, DEFAULT_PROFILE_NAME, artifact_id=execution_id)
    else:
        digest_payload = build_digest_payload(Path(summary_input), DEFAULT_CONFIG_NAME, DEFAULT_PROFILE_NAME, artifact_id=execution_id)
    payload_path = Path(digest_payload["payload_path"])
    csv_path = Path(digest_payload["csv_path"])
    if not payload_path.is_file() or not csv_path.is_file():
        raise SystemExit(
            f"Подготовленные файлы дайджеста недоступны: payload={payload_path.is_file()}, csv={csv_path.is_file()}"
        )
    if scheduled:
        catchup.stage(execution_id, started_at_raw, str(csv_path))
    output = {
        "collector_status": "ok",
        "collection_dates": sorted({parse_dt(r['started_at']).astimezone(MSK).date().isoformat() for r in reports if r['started_at'] != started_at_raw}),
        "has_catchup": has_catchup,
        "collection_report_path": report.get("_path") or str(POINTER_PATH),
        "digest_payload_path": digest_payload["payload_path"],
        "csv_path": digest_payload["csv_path"],
        "non_empty_messages": digest_payload["non_empty_messages"],
        "requires_review_count": digest_payload["requires_review_count"],
        "top_candidates_preview": [
            {
                "канал": item["канал"],
                "тип поста": item["тип поста"],
                "score": item["score"],
                "краткое содержание": item["краткое содержание"],
            }
            for item in digest_payload["top_candidates"][:5]
        ],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(scheduled='--scheduled' in sys.argv, preview='--preview' in sys.argv))
