# 서울 생활인구(250m) 원본 zip → slot4.npy, slot4_ids.json
# 사용: python3 agg.py <zip 폴더> <출력 폴더>   (zip 이름: 22784-YYMMDD.zip 내국인, 22785 장기 외국인, 22786 단기 외국인)
# 평균 낼 날짜는 아래 SL. 10월(slot4_2610.npy)과 9주 뒤 같은 요일로 맞춤. 공휴일은 피할 것.
import sys,io,json,zipfile,numpy as np
from concurrent.futures import ProcessPoolExecutor
import csv,os
Z,OUT=sys.argv[1:3];H=os.path.dirname(os.path.abspath(__file__))
WE=['261212','261213','261219','261220'];WD=['261209','261210','261215','261216','261217','261218']
SL=[(WE,range(13,18)),(WE,range(18,22)),(['261218','261212','261219'],range(22,24)),(WD,range(18,22)),(WD,range(15,18))]
v=lambda x:0.0 if x in('*','') else float(x)
def one(j):
    a,d=j;z=zipfile.ZipFile(f'{Z}/{a}-{d}.zip');T={}
    with z.open(z.namelist()[0]) as f:
        rd=csv.reader(io.TextIOWrapper(f,encoding='cp949',newline=''));h=next(rd)
        for r in rd:
            q=T.get(r[3].strip())
            if q is None: q=T[r[3].strip()]=np.zeros((2,24))
            t=int(r[1]);q[0,t]+=v(r[4])
            if a=='22784': q[1,t]+=sum(map(v,r[20:26]))
    return j,T,h
if __name__=='__main__':
    jobs=[(a,d) for a in('22784','22785','22786') for d in WE+WD]
    with ProcessPoolExecutor(4) as ex: R={j:(T,h) for j,T,h in ex.map(one,jobs)}
    print(R[jobs[0]][1][20:26])
    ids=json.load(open(H+'/slot4_ids.json'));I={c:i for i,c in enumerate(ids)}
    for T,_ in R.values():
        for c in T:
            if c not in I: I[c]=len(ids);ids.append(c)
    O=np.zeros((len(ids),5,4))
    for s,(ds,hr) in enumerate(SL):
        for k,(a,m) in enumerate((('22784',0),('22784',1),('22786',0),('22785',0))):
            for d in ds:
                for c,q in R[(a,d)][0].items(): O[I[c],s,k]+=q[m,list(hr)].mean()/len(ds)
    np.save(OUT+'/slot4.npy',O);json.dump(ids,open(OUT+'/slot4_ids.json','w'));print('격자',len(ids),O.shape,O.sum(0).round(0))
