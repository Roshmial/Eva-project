"""Read-only activity index for the daily review. Never output message content."""
import json
import sqlite3
import time
from pathlib import Path


def activity(db, now):
    with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True, timeout=5) as conn:
        return conn.execute('''
            SELECT s.id, s.source, COUNT(*), MAX(m.timestamp), s.started_at < ?,
                   (SELECT group_concat(id) FROM (
                     SELECT r.id FROM messages r WHERE r.session_id=s.id AND r.role='user'
                       AND r.active=1 AND r.timestamp BETWEEN ? AND ?
                     ORDER BY r.timestamp DESC, r.id DESC LIMIT 20
                   ))
            FROM messages m JOIN sessions s ON s.id=m.session_id
            WHERE m.role='user' AND m.active=1 AND m.timestamp>=? AND m.timestamp<=?
              AND s.source IN ('telegram','api_server','web','dashboard','cli','desktop','tui')
            GROUP BY s.id ORDER BY MAX(m.timestamp) DESC, s.id
        ''', (now-259200, now-259200, now, now-259200, now)).fetchall()


if __name__ == '__main__':
    now = time.time()
    rows = activity(Path.home()/'.hermes/state.db', now)
    print(json.dumps({'window_hours':72,'session_count':len(rows),'sessions':[
        {'session_id':i,'source':s,'user_messages':n,'last_user_message':t,'older_session':bool(old),
         'message_ids':[int(v) for v in ids.split(',')]}
        for i,s,n,t,old,ids in rows[:20]],'truncated':len(rows)>20 or any(r[2]>20 for r in rows)}))
