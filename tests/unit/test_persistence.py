import sqlite3
import pytest
from src.common.clock import LamportClock
from src.coordinator.store import Store

def test_lamport_receive():
    c=LamportClock(); assert c.tick()==1; assert c.tick(10)==11; assert c.tick(2)==12

def test_lamport_restart():
    assert LamportClock(12).tick()==13

def test_store_reopen(tmp_path):
    p=tmp_path/'state.sqlite'; s=Store(p); t={'task_id':'a','request_id':'r','status':'queued','image_b64':'abc'}
    s.save(t,1,'submitted'); s.db.close(); s=Store(p)
    assert s.load()=={'a':t}; assert s.clock()==1; assert s.events()[0]['kind']=='submitted'

def test_outbox_atomic(tmp_path):
    s=Store(tmp_path/'state.sqlite'); t={'task_id':'a','status':'dispatched'}; msg={'attempt_id':'x','task_id':'a'}
    s.save(t,1,'dispatched',outbox=msg); assert s.pending()==[('x',msg)]
    with pytest.raises(sqlite3.IntegrityError): s.save(dict(t,status='failed'),2,'bad',outbox=msg)
    assert s.load()['a']['status']=='dispatched'; assert s.clock()==1
    s.save(dict(t,status='completed'),2,'result_committed',clear='x'); assert s.pending()==[]; assert s.load()['a']['status']=='completed'

def test_unique_request(tmp_path):
    s=Store(tmp_path/'state.sqlite'); s.save({'task_id':'a','request_id':'r'},1,'submitted')
    with pytest.raises(sqlite3.IntegrityError): s.save({'task_id':'b','request_id':'r'},2,'submitted')
    assert list(s.load())==['a']

def test_legacy_database_migration(tmp_path):
    import json
    p=tmp_path/'legacy.sqlite'
    db=sqlite3.connect(p)
    db.execute('CREATE TABLE tasks(id TEXT PRIMARY KEY, request_id TEXT UNIQUE, body TEXT NOT NULL)')
    task=dict(task_id='old',request_id='req',status='completed',submitted_at=100.,finished_at=101.,image_b64='x'*100000,result={'ok':True})
    db.execute('INSERT INTO tasks VALUES(?,?,?)',('old','req',json.dumps(task)))
    db.commit(); db.close()
    s=Store(p)
    assert s.get('old')==task and s.by_request('req')==task
    assert s.get_public('old')=={k:v for k,v in task.items() if k!='image_b64'}
    assert s.metrics(120)==({'completed':1},1000.,1)
    assert s.ids(('queued','running'))==[]
    s.db.close(); s=Store(p)
    assert s.get('old')==task

def test_indexed_lifecycle_and_metrics(tmp_path):
    s=Store(tmp_path/'state.sqlite')
    for i in range(40):
        s.save(dict(task_id=str(i),status='completed',submitted_at=100.,finished_at=102.,image_b64='x'*100000),i+1,'done')
    t=dict(task_id='new',request_id='r',status='queued',submitted_at=103.,image_b64='abc')
    s.save(t,41,'submitted')
    assert s.ids(('queued','retry_pending'))==['new']
    assert s.metrics(200)==({'completed':40,'queued':1},2000.,0)
    s.save(dict(t,status='running'),42,'claimed')
    assert s.ids(('queued',))==[] and s.ids(('running',))==['new']
    s.save(dict(t,status='completed',finished_at=104.),43,'result_committed')
    assert s.metrics(120)[0]=={'completed':41}
    assert s.by_request('r')['status']=='completed'
    assert s.get_public('missing') is None

def test_outbox_bounded_batch(tmp_path):
    s=Store(tmp_path/'state.sqlite')
    for i in range(12):
        s.save(None,i+1,'dispatch',outbox={'attempt_id':str(i)})
    assert [k for k,_ in s.pending()]==list(map(str,range(8)))
    for i in range(8): s.save(None,20+i,'confirmed',clear=str(i))
    assert [k for k,_ in s.pending()]==['8','9','10','11']
