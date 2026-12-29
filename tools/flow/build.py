# 도로 유동인구(추정) 전체 권역을 한 번에 만든다.
# 사용: python3 build.py <Seoul.osm.gz|.pbf> <slot4.npy> <출력 폴더> "<v 문구>"
# 필요: pip install osmium numpy scipy
import sys,os,json,re,math,hashlib,pickle
import numpy as np
from scipy.spatial import cKDTree
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from tm import fwd,cellid
osmf,slot,outd,vtxt=sys.argv[1:5]
REG=json.load(open(H+'/regions.json',encoding='utf8'))   # [[id, 이름, [남,서,북,동]], ...] 앞 권역이 겹친 곳을 차지
E=0.003                                                  # 가장자리 격자도 온전히 계산하려고 250m 넘게 더 읽음
ins=lambda b,la,lo,e=0:b[0]-e<=la<=b[2]+e and b[1]-e<=lo<=b[3]+e
B=np.array([r[2] for r in REG])
def near(la,lo): return bool(((B[:,0]-E<=la)&(la<=B[:,2]+E)&(B[:,1]-E<=lo)&(lo<=B[:,3]+E)).any())
def near2(g):                                            # 길의 범위가 권역에 닿는지
    a=min(p[0] for p in g);b=max(p[0] for p in g);c=min(p[1] for p in g);d=max(p[1] for p in g)
    return bool(((B[:,0]-E<=b)&(a<=B[:,2]+E)&(B[:,1]-E<=d)&(c<=B[:,3]+E)).any())
CF={'pedestrian':2.5,'living_street':2.0,'footway':1.2,'steps':0.6,'path':0.8,'residential':1.0,'unclassified':1.0,'service':0.8,'tertiary':1.3,'secondary':1.3,'primary':1.1,'road':1.0}
COM={'restaurant','cafe','bar','pub','fast_food','ice_cream','fuel','bank','pharmacy','theatre','cinema','karaoke_box'}
def load():
    c=outd+'/osm_cache.pkl'
    if os.path.exists(c) and os.path.getmtime(c)>os.path.getmtime(osmf): return pickle.load(open(c,'rb'))
    import osmium
    P=[];SUB=[];W=[]
    fp=osmium.FileProcessor(osmf).with_locations().with_filter(osmium.filter.EmptyTagFilter())
    for o in fp:
        t=o.tags
        if o.is_node():
            sub=t.get('railway')=='subway_entrance'
            com='shop' in t or t.get('amenity') in COM or 'tourism' in t or t.get('leisure') in ('amusement_arcade','escape_game')
            if (sub or com) and near(o.lat,o.lon): (SUB if sub else P).append((o.lat,o.lon))
        elif o.is_way() and t.get('highway') in CF:
            h=t.get('highway')
            if t.get('tunnel') in ('yes','building_passage') and h not in ('footway','pedestrian'): continue
            if t.get('indoor')=='yes' or (t.get('level') or '0').startswith('-'): continue
            if h=='service' and t.get('service') in ('parking_aisle','driveway','drive-through'): continue
            if t.get('access') in ('private','no'): continue
            if not all(n.location.valid() for n in o.nodes): continue
            g=[(n.lat,n.lon) for n in o.nodes]
            if near2(g): W.append((0.4 if h=='footway' and t.get('footway')=='crossing' else CF[h],g,t.get('name') or ''))
    pickle.dump((P,SUB,W),open(c,'wb'));return P,SUB,W
P,SUB,W=load()
s=open(H+'/../../index.html',encoding='utf8').read()
D=json.loads(re.search(r'const DATA = (\[.*?\]);\n',s,re.S).group(1))
TP=cKDTree([fwd(*p) for p in P]+[fwd(d['la'],d['lo']) for d in D]);TS=cKDTree([fwd(*p) for p in SUB])
print('상가',len(P),'지하철 출입구',len(SUB),'길',len(W),flush=True)
# 길을 35m 안팎 조각으로 자름
pc=[]
for wi,(cf,g,_) in enumerate(W):
    q=[fwd(*p) for p in g];cur=[g[0]];L=0
    def flush():
        if len(cur)>=2 and L>0:
            la,lo=(cur[0][0]+cur[-1][0])/2,(cur[0][1]+cur[-1][1])/2
            if near(la,lo): pc.append((wi,cur,L,cf,la,lo))
    for i in range(len(g)-1):
        a,b=g[i],g[i+1];dl=math.hypot(q[i+1][0]-q[i][0],q[i+1][1]-q[i][1]);n=max(1,math.ceil(dl/40))
        for k in range(1,n+1):
            cur.append((a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n));L+=dl/n
            if L>=35: flush();cur=[cur[-1]];L=0
    flush()
XY=np.array([fwd(p[4],p[5]) for p in pc]);print('조각',len(pc),flush=True)
n=np.minimum(TP.query_ball_point(XY,30,return_length=True),12);sb=np.where(TS.query_ball_point(XY,80,return_length=True)>0,1.5,1.0)
w=np.array([p[3] for p in pc])*(1+0.4*n)*sb;Ln=np.array([p[2] for p in pc])
cid=np.floor(XY/250).astype(int);_,ci=np.unique(cid,axis=0,return_inverse=True);ci=ci.ravel()
S=np.bincount(ci,w*Ln);SMIN=1567.96
# 인구: 격자 네 곳을 거리로 섞음. 20열 = [전체, 내국인 10~39세 여성, 단기 외국인, 여성+단기] x 5시간대
O=np.load(slot);I={c:i for i,c in enumerate(json.load(open(H+'/slot4_ids.json')))}
V=np.concatenate([np.concatenate([O[:,:,0]+O[:,:,2]+O[:,:,3],O[:,:,1],O[:,:,2],O[:,:,1]+O[:,:,2]],1),np.zeros((1,20))])
f=(XY-125)/250;f0=np.floor(f).astype(int);t=f-f0;pop=np.zeros((len(pc),20));cc={}
def ix(a,b):
    k=(a,b)
    if k not in cc: cc[k]=I.get(cellid(a*250+1,b*250+1)[0],len(V)-1)
    return cc[k]
for dx in (0,1):
    for dy in (0,1):
        ww=(t[:,0] if dx else 1-t[:,0])*(t[:,1] if dy else 1-t[:,1])
        pop+=V[[ix(a+dx,b+dy) for a,b in f0.tolist()]]*ww[:,None]
val=pop*(w/np.maximum(S[ci],SMIN)*10)[:,None]            # 길 10m당 사람 수
BR=json.loads(re.search(r'/\*FBR\*/(.*?)/\*FBR\*/',s).group(1))  # 색 구간은 고정해 때와 동네를 견줄 수 있게 함
code=np.stack([sum((val[:,i]>=b).astype(int) for b in BR[i//5]) for i in range(20)],1)
def enc(p):
    a=[];px=py=0
    for la,lo in p:
        x=int(round(la*1e5));y=int(round(lo*1e5));a+=[x-px,y-py];px,py=x,y
    return a
la=np.array([p[4] for p in pc]);lo=np.array([p[5] for p in pc]);used=np.zeros(len(pc),bool);FR=[]
for gid,nm,bb in REG:
    m=(bb[0]<=la)&(la<=bb[2])&(bb[1]<=lo)&(lo<=bb[3])&~used;used|=m;out=[];last=-9
    for i in np.flatnonzero(m).tolist():
        c=''.join(map(str,code[i]));p=pc[i]
        if out and last==i-1 and out[-1][0]==p[0] and out[-1][1]==c and out[-1][2][-1]==p[1][0]: out[-1][2].extend(p[1][1:])
        else: out.append([p[0],c,list(p[1])])
        last=i
    fn=f'{outd}/flow_{gid}.json';tx=json.dumps({'g':gid,'bb':bb,'v':vtxt,'br':BR,'r':[[o[1],enc(o[2])] for o in out]},separators=(',',':'),ensure_ascii=False)
    open(fn,'w',encoding='utf8').write(tx);FR.append({'g':gid,'n':nm,'bb':bb,'v':hashlib.md5(tx.encode()).hexdigest()[:8]})
    print(gid,nm,'조각',int(m.sum()),'선',len(out),len(tx)//1024,'KB','주말 오후(여성+외국인) 중앙',round(float(np.median(val[m,15])),2) if m.any() else '-')
json.dump(FR,open(outd+'/freg.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
np.savez_compressed(outd+'/val.npz',la=la,lo=lo,val=val.astype('f4'),L=Ln)
