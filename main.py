import os,json,http.client as C,urllib.parse as U
# squares: i=r*4+k, file 2k+r%2; dirs 0,1 up (black), 2,3 down (white)
def q(r,f):return r*4+f//2 if 0<=r<8 and 0<=f<8 else-1
NB=[[q(i//4+a,2*(i%4)+i//4%2+b)for a,b in((1,-1),(1,1),(-1,-1),(-1,1))]for i in range(32)]
JP=[[q(i//4+2*a,2*(i%4)+i//4%2+2*b)for a,b in((1,-1),(1,1),(-1,-1),(-1,1))]for i in range(32)]
SN=[chr(97+2*(i%4)+i//4%2)+str(i//4+1)for i in range(32)]
def jumps(B,i,p,D,Q,path,out):
 f=0
 for d in D:
  m=NB[i][d];t=JP[i][d]
  if t>=0 and B[m]in Q and B[t]=='.':
   f=1;b=B[:];b[i]='.';b[m]='.';P=p
   if p=='b'and t>27:P='B'
   if p=='w'and t<4:P='W'
   b[t]=P
   if P!=p:out.append((path+SN[t],''.join(b),1))
   else:jumps(b,t,p,D,Q,path+SN[t],out)
 if not f and len(path)>2:out.append((path,''.join(B),1))
def gen(S,s):
 B=list(S);Q='wW'if s=='b'else'bB';c=[];m=[]
 for i in range(32):
  p=B[i]
  if p!=s and p!=s.upper():continue
  D=(0,1,2,3)if p<'a'else(0,1)if s=='b'else(2,3)
  jumps(B,i,p,D,Q,SN[i],c)
  if not c:
   for d in D:
    t=NB[i][d]
    if t>=0 and B[t]=='.':
     b=B[:];b[i]='.';b[t]='B'if p=='b'and t>27 else'W'if p=='w'and t<4 else p
     m.append((SN[i]+SN[t],''.join(b),0))
 return c or m
CEN={13,14,17,18};AD=(6,0,2,4,7,12,18,0)
def ev(B,s):
 v=n=0
 for i in range(32):
  p=B[i]
  if p=='.':continue
  # j: the square seen from the piece's own side
  n+=1;j=i if p in'bB'else 31-i;r=j//4;c=4*(j in CEN)
  if p in'bw':x=100+AD[r]+4*(j in(1,2))+c
  else:x=135+c-6*(j%8 in(0,7)or r in(0,7))
  v+=x if p in'bB'else-x
 v+=v*(24-n)//40
 return v if s=='b'else-v
class Stop(Exception):pass
TT={};HI={}
def srch(B,s,nc,d,a,b,ply):
 global nodes
 nodes+=1
 if nodes>LIM:raise Stop
 if nc>=40:return 0
 M=gen(B,s)
 if not M:return ply-30000
 cap=M[0][2]
 # an edge fades as the 40-ply no-capture draw nears: the side ahead must make progress
 if d<=0 and not cap:return ev(B,s)*(90-nc)//90
 if len(M)>1 or d>0:d-=1
 k=B+s+chr(48+max(0,nc-20));e=TT.get(k);bm=None
 if e:
  ed,es,ef,bm=e
  if ed>=d:
   if ef==0 or ef==1 and es>=b or ef==2 and es<=a:return es
 M.sort(key=lambda m:(m[0]!=bm,-HI.get(m[0],0)))
 a0=a;best=-99999;bp=None;o='w'if s=='b'else'b'
 for mv,nb,c in M:
  sc=-srch(nb,o,0 if c else nc+1,d,-b,-a,ply+1)
  if sc>best:best=sc;bp=mv
  if sc>a:a=sc
  if a>=b:HI[mv]=HI.get(mv,0)+d*d+1;break
 TT[k]=(d,best,1 if best>=b else 2 if best<=a0 else 0,bp)
 return best
def think(B,s,nc,legal):
 global nodes,LIM
 M=gen(B,s);M=[m for m in M if m[0]in legal]
 if not M:return legal[0]
 if len(M)==1:return M[0][0]
 if len(TT)>400000:TT.clear()
 best=M[0][0];nodes=0;LIM=BUD*3;o='w'if s=='b'else'b'
 for d in range(1,60):
  try:
   a=-99999;bm=best
   M.sort(key=lambda m:m[0]!=best)
   for mv,nb,c in M:
    sc=-srch(nb,o,0 if c else nc+1,d,-99999,-a,1)
    if sc>a:a=sc;bm=mv
   best=bm
  except Stop:break
  if nodes>BUD or abs(a)>20000:break
 return best
B0=BUD=int(os.environ.get('BUD','16000'))
def main():
 u=U.urlparse(os.environ['MAKEFUN_ENV_URL']);h=C.HTTPConnection(u.hostname,u.port,timeout=60)
 base=u.path.rstrip('/')
 def post(p,o):
  for _ in range(5):
   try:
    h.request('POST',base+p,json.dumps(o),{'Content-Type':'application/json'})
    return json.loads(h.getresponse().read())
   except(OSError,C.HTTPException):h.close()
 global BUD
 g=post('/game',{})
 while g and g.get('status')!='done':
  if g.get('status')=='your_move':
   # deterministic node budget; only a near-empty clock (an emergency) shrinks it
   BUD=B0 if g.get('clock_left_ms',1e9)>45000 else 800
   B,s,nc=g['position'].split()
   g=post('/move',{'game':g['game'],'move':think(B,s,int(nc),g['legal_moves'])})
  else:g=post('/game',{})
main()
