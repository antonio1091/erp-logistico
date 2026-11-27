import os, tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
_tmp=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(_tmp.name)/'test.db')
from app.main import app
class Flow(unittest.TestCase):
    def test_flow(self):
        with TestClient(app) as c:
            def doc(n,k,p,base=None,**extra):
                return c.post('/api/documents',json=dict(number=n,kind=k,partner=p,day='2026-11-27',amount=100,base=base,**extra))
            self.assertEqual(doc('PO1','PO','P001',item='REP001',warehouse='MAIN',quantity=2).status_code,200)
            self.assertEqual(doc('GR0','GR','P001','PO1').status_code,409)
            self.assertEqual(c.post('/api/approve/PO1').status_code,200)
            for n,k,b in [('GR1','GR','PO1'),('AP1','AP','GR1'),('PAY1','PAY','AP1')]: self.assertEqual(doc(n,k,'P001',b).status_code,200)
            self.assertEqual(doc('GR2','GR','P001','PO1').status_code,409)
            self.assertEqual(doc('AR1','AR','C001').status_code,200)
            self.assertEqual(doc('COL1','COLLECT','C001','AR1').status_code,200)
            t=c.get('/api/report/trial').json(); self.assertEqual(sum(x['balance'] for x in t),0)
            self.assertEqual(c.get('/api/inventory').json()[0]['quantity'],2)
            self.assertEqual(c.get('/').status_code,200)
            self.assertEqual(c.post('/api/journal',json=dict(ref='bad',day='2026-11-27',debit_account='NO',credit_account='1000',amount=10)).status_code,409)
            self.assertEqual(c.get('/api/journals').json().__len__(),5)
