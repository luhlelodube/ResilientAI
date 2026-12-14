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
