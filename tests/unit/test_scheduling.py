from src.common.scheduling import choose, update_service
import pytest


def worker(name, outstanding, service):
    return dict(worker_id=name, outstanding=outstanding, service_ms=service)


def test_round_robin():
    a,b=worker('a',3,20),worker('b',0,10)
    assert [choose([b,a],'round_robin',i)['worker_id'] for i in range(4)] == ['a','b','a','b']


def test_adaptive_load():
    assert choose([worker('a',3,18),worker('b',1,25)],'adaptive',0)['worker_id']=='b'


def test_adaptive_speed():
    assert choose([worker('a',0,50),worker('b',1,10)],'adaptive',0)['worker_id']=='b'


def test_tie():
    assert choose([worker('b',0,20),worker('a',0,20)],'adaptive',0)['worker_id']=='a'


def test_empty():
    with pytest.raises(ValueError): choose([], 'adaptive',0)


def test_unknown():
    with pytest.raises(ValueError): choose([worker('a',0,10)], 'unknown',0)


def test_ewma():
    assert update_service(20,40)==25

@pytest.mark.parametrize('sample',[0,-1,float('nan'),float('inf')])
def test_invalid_sample(sample):
    assert update_service(20,sample)==20
