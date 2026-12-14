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

    def load(self):
        return {k:json.loads(v) for k,v in self.db.execute('SELECT id,body FROM tasks')}

    def clock(self):
        return self.db.execute('SELECT COALESCE(MAX(clock),0) FROM events').fetchone()[0]

    def save(self, task, clock, kind, outbox=None, clear=None, detail=None):
        with self.db:
            if task is not None:
                self.db.execute('INSERT INTO tasks VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body', (task['task_id'],task.get('request_id'),json.dumps(task,allow_nan=False)))
            if clear: self.db.execute('DELETE FROM outbox WHERE id=?',(clear,))
            if outbox is not None:
                self.db.execute('INSERT INTO outbox VALUES(?,?)',(outbox['attempt_id'],json.dumps(outbox,allow_nan=False)))
            self.db.execute('INSERT INTO events(clock,kind,task_id,body,timestamp) VALUES(?,?,?,?,?)',(clock,kind,task['task_id'] if task else None,json.dumps(detail or {},allow_nan=False),time.time()))

    def pending(self):
        return [(k,json.loads(v)) for k,v in self.db.execute('SELECT id,body FROM outbox ORDER BY rowid')]

    def events(self, limit=100):
        return [dict(id=i,clock=c,kind=k,task_id=t,detail=json.loads(b),timestamp=s) for i,c,k,t,b,s in self.db.execute('SELECT id,clock,kind,task_id,body,timestamp FROM events ORDER BY id DESC LIMIT ?', (limit,))][::-1]
