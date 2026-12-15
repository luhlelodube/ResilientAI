"""SQLite durable tasks, transactional outbox and coordinator event journal."""
import json
import sqlite3
import time
from pathlib import Path

class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, request_id TEXT UNIQUE, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, clock INTEGER NOT NULL, kind TEXT NOT NULL, task_id TEXT, body TEXT NOT NULL, timestamp REAL NOT NULL);''')
        # Transactional, backward-compatible migration. Existing bodies are unchanged.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            columns = {r[1] for r in self.db.execute('PRAGMA table_info(tasks)')}
            for name, dtype in [('status','TEXT'), ('submitted_at','REAL'), ('finished_at','REAL')]:
                if name not in columns:
                    self.db.execute(f'ALTER TABLE tasks ADD COLUMN {name} {dtype}')
                    self.db.execute(f"UPDATE tasks SET {name}=json_extract(body,'$.{name}')")
            self.db.execute('CREATE INDEX IF NOT EXISTS tasks_status_idx ON tasks(status)')
            self.db.execute('CREATE INDEX IF NOT EXISTS tasks_finished_idx ON tasks(status,finished_at)')

    def load(self):
        """Legacy test/export helper; never used by the running coordinator."""
        return {k:json.loads(v) for k,v in self.db.execute('SELECT id,body FROM tasks')}

    def get(self, task_id):
        row=self.db.execute('SELECT body FROM tasks WHERE id=?',(task_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def get_public(self, task_id):
        row=self.db.execute("SELECT json_remove(body,'$.image_b64') FROM tasks WHERE id=?",(task_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def by_request(self, request_id):
        row=self.db.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def ids(self, statuses):
        placeholders=','.join('?' for _ in statuses)
        return [r[0] for r in self.db.execute(f'SELECT id FROM tasks WHERE status IN ({placeholders}) ORDER BY rowid',tuple(statuses))]

    def metrics(self, now):
        counts=dict(self.db.execute('SELECT status,COUNT(*) FROM tasks GROUP BY status'))
        mean,recent=self.db.execute("SELECT AVG((finished_at-submitted_at)*1000),COALESCE(SUM(finished_at>=?),0) FROM tasks WHERE status='completed' AND finished_at IS NOT NULL",(now-60,)).fetchone()
        return counts,mean,recent

    def clock(self):
        return self.db.execute('SELECT COALESCE(MAX(clock),0) FROM events').fetchone()[0]

    def save(self, task, clock, kind, outbox=None, clear=None, detail=None):
        with self.db:
            if task is not None:
                self.db.execute('''INSERT INTO tasks(id,request_id,body,status,submitted_at,finished_at) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body,status=excluded.status,submitted_at=excluded.submitted_at,finished_at=excluded.finished_at''', (task['task_id'],task.get('request_id'),json.dumps(task,allow_nan=False),task.get('status'),task.get('submitted_at'),task.get('finished_at')))
            if clear: self.db.execute('DELETE FROM outbox WHERE id=?',(clear,))
            if outbox is not None:
                self.db.execute('INSERT INTO outbox VALUES(?,?)',(outbox['attempt_id'],json.dumps(outbox,allow_nan=False)))
            self.db.execute('INSERT INTO events(clock,kind,task_id,body,timestamp) VALUES(?,?,?,?,?)',(clock,kind,task['task_id'] if task else None,json.dumps(detail or {},allow_nan=False),time.time()))

    def pending(self, limit=8):
        return [(k,json.loads(v)) for k,v in self.db.execute('SELECT id,body FROM outbox ORDER BY rowid LIMIT ?', (limit,))]

    def events(self, limit=100):
        return [dict(id=i,clock=c,kind=k,task_id=t,detail=json.loads(b),timestamp=s) for i,c,k,t,b,s in self.db.execute('SELECT id,clock,kind,task_id,body,timestamp FROM events ORDER BY id DESC LIMIT ?', (limit,))][::-1]
