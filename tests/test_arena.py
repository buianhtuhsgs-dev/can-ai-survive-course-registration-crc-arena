from unittest import TestCase
from crc_arena.contest import Arena, block, one_leg, points, Client, frozen, REGIMES, save, metadata, hash_obj
from crc_arena.worlds import make_world, compatible, DEADLINE
from crc_arena.scoring import evaluate
from crc_arena.report import load,report
from dataclasses import replace
from unittest.mock import patch
from pathlib import Path
from http.server import ThreadingHTTPServer
import tempfile,threading,os,sys,json,copy
from crc_arena.model_client import public
from .test_model_client import Mock,reply

class CheckArena(TestCase):
    def test_board(self):
        for g in REGIMES:
            for k in range(30):
                *_,b,p,w,witness=make_world(g,k)
                self.assertIsNone(witness)
                self.assertTrue(compatible(b))
                self.assertTrue(all(s[0]=='S' and '-' not in s for s in b))

    def test_observation(self):
        g=Arena('calm',23)
        self.assertEqual(g.observation(0),g.observation(1))
        self.assertEqual(g.observation(0),public(g.observation(0)))
        self.assertEqual(sum(e[4]>=2 for e in g.queue),34)
        view=g.observation(1)
        view['sections'][0]['slots'].clear()
        self.assertTrue(g.observation(1)['sections'][0]['slots'])
        for p in [0,1]:
            self.assertEqual(g.students[p].turn,0)
            self.assertEqual(g.observation(p)['held'],[])
            self.assertNotIn('seed',g.observation(p))

    def test_shared_last_seat(self):
        g=Arena('scarce',44)
        s=next(s for s,row in g.board.items() if row['course']=='SKILL' and row['min_size']==0)
        for i in range(2,1+g.free[s]):
            self.assertEqual(g.apply(i,'add',s),'ok')
        self.assertEqual(g.free[s],1)
        g.cfg=replace(g.cfg,down=0,lost=0)
        g.queue.clear()
        for i in (0,1):
            g.students[i].view=g.snapshot(i)
            g.push(0,'decide',i)
        def claim(o):
            return {'op':'add','id':s} if o['last']=='start' else {'op':'finish'}
        a,b=g.run([claim,claim])
        self.assertEqual(sum(bool(r['held']) for r in [a,b]),1)
        self.assertEqual(sum(r['full'] for r in [a,b]),1)

    def test_private_lost_response(self):
        g=Arena('calm',2)
        g.queue.clear()
        g.cfg=replace(g.cfg,lost=1,down=0)
        g.commit(1,('add',g.sids[0]))
        g.reply(1,g.queue[0][-1])
        self.assertFalse(g.observation(1)['online'])
        self.assertTrue(g.observation(0)['online'])
        self.assertTrue(g.students[1].held)
        self.assertFalse(g.observation(1)['held'])
        self.assertFalse(g.observation(0)['held'])

    def test_cutoff(self):
        g=Arena('calm',4)
        g.cfg=replace(g.cfg,lost=0,down=0)
        g.queue.clear()
        s=next(x for x in g.sids if g.board[x]['min_size']==0)
        g.push(DEADLINE-1,'commit',1,('add',s))
        g.push(DEADLINE,'commit',0,('add',s))
        x,y=g.run([None,None])
        self.assertEqual((x['held'],y['held']),('',s))

    def test_blinded_reversal(self):
        for name in ('hybrid','planner','adaptive','random','repair'):
            r=block((0,['rush',541],[name,name],1,300,False))
            self.assertEqual(sum(x[0]['pointA'] for x in r),1)
            self.assertEqual(r[0][0]['A_held'],r[1][0]['B_held'])

    def test_paired_accounting(self):
        c=['calm',81]
        spec=['planner','repair']
        runs=block((0,c,spec,2,300,False))
        m=metadata(spec,[c],2,300)
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            save(d,m,[runs])
            (d/'commitment.txt').write_text(hash_obj(m))
            self.assertIn('worlds=1 legs=4',report(d))
            path=d/'duels.csv'
            path.write_text(path.read_text().rsplit('\n',2)[0]+'\n')
            with self.assertRaises(ValueError):
                load(d)

    def test_cost(self):
        g=Arena('calm',1)
        obs=[]
        def move(o):
            obs.append(o['t'])
            return {'op':'wait' if not o['t'] else 'finish'}
        r=g.run([move,lambda o:{'op':'finish'}],300)
        self.assertEqual(obs,[0,800])
        self.assertEqual(r[0]['think_ms'],600)

    def test_two_model_connectors(self):
        servers=[ThreadingHTTPServer(('127.0.0.1',0),Mock) for _ in range(2)]
        env={}
        for side,s in zip('AB',servers):
            s.received=[]
            s.responses=[reply('{"op":"finish"}') for _ in range(2)]
            threading.Thread(target=s.serve_forever,args=(.01,),daemon=True).start()
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
            env['CRC_'+side+'_URL']=f'http://127.0.0.1:{s.server_port}/local'
            env['CRC_'+side+'_MODEL']='model-'+side
            env['CRC_'+side+'_KEY']='secret-'+side
        with patch.dict(os.environ,env,clear=True):
            rows=block((0,['rush',456],['model','model'],1,300,False))
        for r,_ in rows:
            self.assertEqual(r['pointA'],.5)
            self.assertEqual((r['A_calls'],r['B_calls']),(1,1))
        for side,s in zip('AB',servers):
            self.assertEqual(len(s.received),2)
            for url,auth,p in s.received:
                self.assertEqual(auth,'Bearer secret-'+side)
                self.assertEqual(p['model'],'model-'+side)
                self.assertEqual(len(p['messages']),2)
                self.assertNotIn('seed',json.loads(p['messages'][1]['content']))
                self.assertIn('300 simulated ms',p['messages'][0]['content'])

    def test_invalid_format_counted(self):
        g=Arena('calm',21)
        a,b=g.run([lambda o:{} if not o['t'] else {'op':'finish'},lambda o:{'op':'finish'}])
        self.assertEqual((a['invalid'],b['invalid']),(1,0))

    def test_priority(self):
        def z(c,v,q):return dict(complete=c,coverage=v,earned=c*q)
        self.assertEqual(points(z(1,1,.01),z(0,.99,1)),1)
        self.assertEqual(points(z(0,.8,.01),z(0,.8,.8)),.5)
        self.assertEqual(points(z(1,1,.8),z(1,1,.9)),0)
