"""Compare exploratory final-round Te4 timing models.

Run: python3 experiments/explore_final_round.py
These models rank bytes of the *last round key* (k10), not the original key.
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from load_data import load_dataset

def gf_mul(a,b):
 out=0
 for _ in range(8):
  if b&1:out^=a
  a=((a<<1)^ (0x1b if a&0x80 else 0))&0xff
  b>>=1
 return out

def gf_pow(x,n):
 out=1
 while n:
  if n&1:out=gf_mul(out,x)
  x=gf_mul(x,x)
  n>>=1
 return out

def sbox(x):
 y=gf_pow(x,254) if x else 0
 return y ^ ((y<<1)|(y>>7))&255 ^ ((y<<2)|(y>>6))&255 ^ ((y<<3)|(y>>5))&255 ^ ((y<<4)|(y>>4))&255 ^ 0x63

S=[sbox(x) for x in range(256)]
assert len(S)==256 and S[0]==0x63 and S[0x53]==0xed
inv=[0]*256
for i,x in enumerate(S):inv[x]=i

features=['raw','slow10k','clip18k']
agg={}
for name in ['t00','t01']:
 d=load_dataset(ROOT/(name+'.tar.gz'))
 counts=[[0]*256 for _ in range(16)]
 sums={f:[[0]*256 for _ in range(16)] for f in features}
 for tr in d['traces']:
  t=tr['t']; vals=(t,int(t>10000),min(t,18000))
  for p,b in enumerate(bytes.fromhex(tr['ct'])):
   counts[p][b]+=1
   for f,v in zip(features,vals):sums[f][p][b]+=v
 agg[name]=(bytes.fromhex(d['k10']),counts,sums)
 print('aggregated',name,flush=True)

def prof(name,f,p,k):
 key,c,s=agg[name]
 vals=[]
 for line in range(32):
  bs=[b for b in range(256) if inv[b^k]>>3==line]
  vals.append(sum(s[f][p][b] for b in bs)/sum(c[p][b] for b in bs))
 mean=sum(vals)/32
 return [v-mean for v in vals]

def ranks(name,f,method):
 key,c,s=agg[name]; out=[]
 for p in range(16):
  scores=[]
  for k in range(256):
   v=prof(name,f,p,k)
   if method=='var':score=sum(x*x for x in v)
   elif method=='maxabs':score=max(abs(x) for x in v)
   elif method=='line0':score=abs(v[0])
   else:raise ValueError(method)
   scores.append(score)
  out.append(1+sum(x>scores[key[p]]+1e-12 for x in scores))
 return out

def template(train,test,f,pooled=False):
 tk,_,_=agg[train];vk,_,_=agg[test]
 ranks=[]
 for p in range(16):
  if pooled:
   qrange=range(16)
   template=[sum(prof(train,f,q,tk[q])[l] for q in qrange)/len(qrange) for l in range(32)]
  else:template=prof(train,f,p,tk[p])
  scores=[]
  for k in range(256):
   v=prof(test,f,p,k)
   scores.append(sum(a*b for a,b in zip(template,v)))
  ranks.append(1+sum(x>scores[vk[p]]+1e-12 for x in scores))
 return ranks

results=[]
for f in features:
 for method in ['var','maxabs','line0','template','pooled']:
  if method in ('template','pooled'):
   a=template('t01','t00',f,method=='pooled');b=template('t00','t01',f,method=='pooled')
  else:a=ranks('t00',f,method);b=ranks('t01',f,method)
  for name,result in [('t00',a),('t01',b)]:
   results.append([f,method,name,'last_round_key',f'{sum(result)/16:.4f}',*result])
  print(f,method,'mean ranks among 256',sum(a)/16,sum(b)/16,flush=True)

output=Path(__file__).with_name('final_round_results.csv')
with output.open('w',newline='') as file:
 writer=csv.writer(file)
 writer.writerow(['feature','method','dataset','key_type','mean_rank_256',*[f'byte_{p:02d}' for p in range(16)]])
 writer.writerows(results)
print('Wrote',output)
