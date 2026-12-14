"""Independent worker with RPC registration and confirmed result publication."""
import base64
import hashlib
import json
import os
import socket
import threading
import time
import uuid
import xmlrpc.client
from src.common.messaging import connect, setup, publish, EXCHANGE, RESULT_QUEUE
from src.worker.inference import InferenceEngine

class TimeoutTransport(xmlrpc.client.Transport):
    def make_connection(self, host):
        conn=super().make_connection(host); conn.timeout=5; return conn

def main():
    worker_id=os.getenv('WORKER_ID',socket.gethostname())
    session_id=str(uuid.uuid4())
    rpc_url=os.getenv('COORDINATOR_RPC_URL','http://coordinator:9000')
    engine=InferenceEngine()
    model_hash=engine.manifest['sha256']
    conn=connect(); ch=conn.channel(); setup(ch)
    queue='resilientai.worker.'+session_id
    ch.queue_declare(queue=queue, durable=True, arguments={'x-expires':3600000})
    ch.queue_bind(queue=queue,exchange=EXCHANGE,routing_key=session_id)
    ch.basic_qos(prefetch_count=1); ch.confirm_delivery()
    with xmlrpc.client.ServerProxy(rpc_url,transport=TimeoutTransport(),allow_none=True) as rpc:
        if not rpc.register(worker_id,session_id,model_hash): raise RuntimeError('registration refused')
    stop=threading.Event()
    def pulse():
        while not stop.wait(2):
            try:
                with xmlrpc.client.ServerProxy(rpc_url,transport=TimeoutTransport(),allow_none=True) as rpc:
                    if not rpc.heartbeat(worker_id,session_id):
                        # Re-registration restores discovery after a baseline coordinator restart.
                        rpc.register(worker_id,session_id,model_hash)
            except Exception as exc: print('Heartbeat:',type(exc).__name__,flush=True)
    threading.Thread(target=pulse,daemon=True).start()
    print('Worker ready:',worker_id,session_id,flush=True)
    try:
        while True:
            method,props,body=ch.basic_get(queue,auto_ack=False)
            if method is None: conn.sleep(.05); continue
            try:
                task=json.loads(body)
                result={k:task[k] for k in ('task_id','attempt_id','worker_id','session_id','input_sha256')}
                if task['session_id']!=session_id or task['worker_id']!=worker_id: raise ValueError('wrong worker session')
            except (ValueError,KeyError,TypeError):
                ch.basic_reject(method.delivery_tag,requeue=False); continue
            service_start=time.perf_counter()
            try:
                data=base64.b64decode(task['image_b64'],validate=True)
                if hashlib.sha256(data).hexdigest()!=task['input_sha256'] or task['model_sha256']!=model_hash: raise ValueError('task integrity mismatch')
                result.update(status='completed',result=engine.predict_bytes(data,top_k=task['top_k']))
            except Exception as exc:
                result.update(status='failed',error=type(exc).__name__)
            result['service_ms']=(time.perf_counter()-service_start)*1000
            publish(ch,'',RESULT_QUEUE,result)
            ch.basic_ack(method.delivery_tag)
            print('Task',task['task_id'],result['status'],flush=True)
    finally:
        stop.set()
        if conn.is_open: conn.close()

if __name__=='__main__': main()
