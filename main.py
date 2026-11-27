import os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field

engine=create_engine(os.getenv('DATABASE_URL','sqlite:///./erp.db'))
if engine.dialect.name=="sqlite":
    from sqlalchemy import event
    @event.listens_for(engine,"connect")
    def sqlite_fk(conn,record): conn.execute("PRAGMA foreign_keys=ON")
D=Decimal

def money(v): return int((D(str(v))*100).quantize(D('1'), rounding=ROUND_HALF_UP))
def rows(c,q,**p): return [dict(r) for r in c.execute(text(q),p).mappings()]
def one(c,q,**p):
    r=rows(c,q,**p)
    if not r: raise HTTPException(404,'Registro no encontrado')
    return r[0]
def run(c,sql,**p): return c.execute(text(sql),p)
def init():
    with engine.begin() as c:
        for q in (Path(__file__).parent/'schema.sql').read_text().split(';'):
            if q.strip(): c.execute(text(q))
        for code,name,kind in [('1000','Banco','ASSET'),('1100','Clientes','ASSET'),('1200','Inventario','ASSET'),('2100','Proveedores','LIABILITY'),('2200','Recepciones pendientes','LIABILITY'),('3000','Capital','EQUITY'),('4000','Ingresos logísticos','REVENUE'),('5000','Gastos operativos','EXPENSE')]:
            run(c,'INSERT INTO accounts(code,name,kind) VALUES(:code,:name,:kind) ON CONFLICT DO NOTHING',code=code,name=name,kind=kind)
        for code,name,kind in [('C001','Cliente demo','CUSTOMER'),('P001','Proveedor demo','SUPPLIER')]:
            run(c,'INSERT INTO partners(code,name,kind) VALUES(:code,:name,:kind) ON CONFLICT DO NOTHING',code=code,name=name,kind=kind)
        run(c,"INSERT INTO items(code,name) VALUES('REP001','Repuesto demo') ON CONFLICT DO NOTHING")
        run(c,"INSERT INTO warehouses(code,name) VALUES('MAIN','Almacén principal') ON CONFLICT DO NOTHING")
@asynccontextmanager
async def lifespan(app):
    init(); yield
app=FastAPI(title='ERP Logístico',lifespan=lifespan)

def post(c,ref,day,lines):
    if sum(x[1] for x in lines)!=sum(x[2] for x in lines) or not lines or any(a<0 or b<0 or (a>0)==(b>0) for _,a,b in lines): raise HTTPException(400,'Asiento inválido')
    run(c,'INSERT INTO journals(ref,day) VALUES(:ref,:day)',ref=ref,day=str(day))
    for account,debit,credit in lines: run(c,'INSERT INTO journal_lines(ref,account,debit,credit) VALUES(:ref,:account,:debit,:credit)',ref=ref,account=account,debit=debit,credit=credit)
class Master(BaseModel):
    code:str=Field(min_length=1,max_length=40)
    name:str=Field(min_length=1,max_length=200)
    kind:str=''
class Doc(BaseModel):
    number:str=Field(min_length=1,max_length=60)
    kind:str
    partner:str
    day:date
    amount:Decimal=Field(gt=0,le=100000000)
    item:str|None=None
    warehouse:str|None=None
    quantity:int=Field(default=1,gt=0)
    base:str|None=None
class Journal(BaseModel):
    ref:str
    day:date
    debit_account:str
    credit_account:str
    amount:Decimal=Field(gt=0)
class Operation(BaseModel):
    day:date
    origin:str
    destination:str
    moves:int=Field(ge=0)
    reefers:int=Field(ge=0)
    fuel:Decimal=Field(ge=0)
class Work(BaseModel):
    number:str
    asset:str
    description:str

@app.exception_handler(IntegrityError)
async def integrity(request,exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=409,content={'detail':'Código duplicado o referencia inválida'})
@app.get('/api/{table}')
def list_table(table:str):
    if table not in ['partners','accounts','items','warehouses','documents','journals','operations','assets','work_orders','journal_lines','inventory']: raise HTTPException(404)
    with engine.connect() as c: return rows(c,'SELECT * FROM '+table)
@app.post('/api/master/{table}')
def master(table:str,p:Master):
    if table not in ['partners','accounts','items','warehouses','assets']: raise HTTPException(404)
    valid={'partners':['CUSTOMER','SUPPLIER','BOTH'],'accounts':['ASSET','LIABILITY','EQUITY','REVENUE','EXPENSE']}
    if table in valid and p.kind not in valid[table]: raise HTTPException(400,'Tipo inválido')
    with engine.begin() as c:
        cols=',kind' if table in valid else ''; vals=',:kind' if cols else ''
        run(c,f'INSERT INTO {table}(code,name{cols}) VALUES(:code,:name{vals})',**p.model_dump())
    return {'ok':True}
@app.post('/api/documents')
def document(p:Doc):
    m=money(p.amount)
    if m<=0: raise HTTPException(400,'Importe mínimo 0.01')
    k=p.kind
    if k not in ['PO','GR','AP','AR','PAY','COLLECT']: raise HTTPException(400,'Tipo inválido')
    with engine.begin() as c:
        partner=one(c,'SELECT * FROM partners WHERE code=:code',code=p.partner)
        if partner['kind'] not in (['CUSTOMER','BOTH'] if k in ['AR','COLLECT'] else ['SUPPLIER','BOTH']): raise HTTPException(400,'Tipo de socio incorrecto')
        b=None
        if k in ['GR','PAY','COLLECT'] or p.base:
            b=one(c,'SELECT * FROM documents WHERE number=:n',n=p.base)
            expected={'GR':'PO','AP':'GR','PAY':'AP','COLLECT':'AR'}.get(k)
            if b['kind']!=expected or b['partner']!=p.partner or b['amount']!=m: raise HTTPException(400,'Documento base incompatible; demo admite solo importes completos')
            if b['status']!='OPEN': raise HTTPException(409,'Documento base cerrado o no aprobado')
            updated=run(c,"UPDATE documents SET status='CLOSED' WHERE number=:n AND status='OPEN'",n=p.base)
            if updated.rowcount!=1: raise HTTPException(409,'Documento ya procesado')
        if k=='PO' and (not p.item or not p.warehouse): raise HTTPException(400,'Seleccione artículo y almacén')
        item=p.item; wh=p.warehouse; qty=p.quantity
        if k=='GR':
            item=b['item']; wh=b['warehouse']; qty=b['quantity']
            run(c,'INSERT INTO inventory(item,warehouse,quantity,value) VALUES(:i,:w,:q,:v) ON CONFLICT(item,warehouse) DO UPDATE SET quantity=inventory.quantity+excluded.quantity,value=inventory.value+excluded.value',i=item,w=wh,q=qty,v=m)
        run(c,'INSERT INTO documents(number,kind,partner,day,amount,item,warehouse,quantity,base,status) VALUES(:n,:k,:p,:d,:m,:i,:w,:q,:b,:s)',n=p.number,k=k,p=p.partner,d=str(p.day),m=m,i=item,w=wh,q=qty,b=p.base,s='DRAFT' if k=='PO' else ('CLOSED' if k in ['PAY','COLLECT'] else 'OPEN'))
        pairs={'GR':('1200','2200'),'AP':('2200' if b else '5000','2100'),'AR':('1100','4000'),'PAY':('2100','1000'),'COLLECT':('1000','1100')}
        if k in pairs:
            a,z=pairs[k]; post(c,'DOC:'+p.number,p.day,[(a,m,0),(z,0,m)])
    return {'ok':True}
@app.post('/api/approve/{number}')
def approve(number:str):
    with engine.begin() as c:
        r=run(c,"UPDATE documents SET status='OPEN' WHERE number=:n AND kind='PO' AND status='DRAFT'",n=number)
        if r.rowcount!=1: raise HTTPException(409,'PO no está en borrador')
    return {'ok':True}
@app.post('/api/journal')
def journal(p:Journal):
    with engine.begin() as c: post(c,'MAN:'+p.ref,p.day,[(p.debit_account,money(p.amount),0),(p.credit_account,0,money(p.amount))])
    return {'ok':True}
@app.post('/api/operations')
def operations(p:Operation):
    if p.reefers>p.moves: raise HTTPException(400,'Reefers exceden movimientos')
    with engine.begin() as c: run(c,'INSERT INTO operations(day,origin,destination,moves,reefers,fuel) VALUES(:day,:origin,:destination,:moves,:reefers,:fuel)',**(p.model_dump()|{'day':str(p.day),'fuel':str(p.fuel)}))
    return {'ok':True}
@app.post('/api/work_orders')
def work(p:Work):
    with engine.begin() as c: run(c,"INSERT INTO work_orders(number,asset,description,status) VALUES(:number,:asset,:description,'OPEN')",**p.model_dump())
    return {'ok':True}
@app.post('/api/work_orders/{number}/close')
def close_work(number:str):
    with engine.begin() as c: run(c,"UPDATE work_orders SET status='CLOSED' WHERE number=:n",n=number)
    return {'ok':True}
@app.get('/api/report/trial')
def trial():
    with engine.connect() as c: return rows(c,'SELECT a.code,a.name,a.kind,COALESCE(SUM(l.debit),0) debit,COALESCE(SUM(l.credit),0) credit,COALESCE(SUM(l.debit-l.credit),0) balance FROM accounts a LEFT JOIN journal_lines l ON a.code=l.account GROUP BY a.code,a.name,a.kind ORDER BY a.code')
app.mount('/',StaticFiles(directory=Path(__file__).parent/'static',html=True),name='ui')
