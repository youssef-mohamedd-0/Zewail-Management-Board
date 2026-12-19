"""Measure local Flask test-client response times against SRS NFR-01."""
import argparse, json, math, statistics, time
from datetime import date, timedelta
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from app import create_app
from extensions import db
from models import User, Workspace, Board, Task
import auth_stub

def measure(samples=30):
    app=create_app('testing')
    with app.app_context():
        db.drop_all(); db.create_all(); user=User(name='Perf User',email='perf@example.com'); user.set_password('StrongPass123!'); db.session.add(user); db.session.flush(); ws=Workspace.create('Performance','',user); db.session.flush(); board=Board.create(ws,'Perf board',''); db.session.flush()
        for i in range(100): db.session.add(Task(title=f'Task {i}',priority='Medium',due_date=date.today()+timedelta(days=i%7),column=board.ordered_columns()[i%3],creator=user))
        db.session.commit(); auth_stub.FAKE_USER_ID=user.id
    client=app.test_client(); paths=[f'/workspaces/1/boards/1','/workspaces/1']
    result={}
    for path in paths:
        for _ in range(3): client.get(path)
        times=[]
        for _ in range(samples):
            start=time.perf_counter(); response=client.get(path); times.append((time.perf_counter()-start)*1000)
            if response.status_code!=200: raise RuntimeError(f'{path} returned {response.status_code}')
        ordered=sorted(times); result[path]={'samples':samples,'median_ms':round(statistics.median(times),2),'p95_ms':round(ordered[math.ceil(samples*.95)-1],2),'within_2000ms':sum(t<=2000 for t in times)}
    return {'method':'Flask test client, in-memory SQLite, 100 tasks, 3 warmups; excludes network and SMTP','nfr01_target':'at least 95% of attempts within 2000ms','routes':result}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--samples',type=int,default=30); parser.add_argument('--output',type=Path); args=parser.parse_args(); data=measure(args.samples); output=json.dumps(data,indent=2); print(output)
    if args.output: args.output.write_text(output+'\n',encoding='utf-8')
