"""Compare exploratory first-round timing features and scoring rules.

Run: python3 experiments/explore_first_round.py
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from load_data import load_dataset

names=['t00','t01']
features=['raw','clip18k','slow10k','slow16k','fast8k']
agg={}
for name in names:
 d=load_dataset(ROOT/(name+'.tar.gz'))
 counts=[[0]*256 for _ in range(16)]
 sums={feature:[[0]*256 for _ in range(16)] for feature in features}
 for tr in d['traces']:
  t=tr['t']
  vals=(t,min(t,18000),int(t>10000),int(t>16000),int(t<8000))
  for p,b in enumerate(bytes.fromhex(tr['pt'])):
   counts[p][b]+=1
   for f,v in zip(features,vals): sums[f][p][b]+=v
 agg[name]=(bytes.fromhex(d['k']),counts,sums)
 print('aggregated',name,flush=True)

def profile(name,feature,p,k):
 key,counts,sums=agg[name]
 a=[]
 for line in range(32):
  sel=[b for b in range(256) if (b^k)>>3==line]
  a.append(sum(sums[feature][p][b] for b in sel)/sum(counts[p][b] for b in sel))
 avg=sum(a)/32
 return [x-avg for x in a]

def ranks_template(train,test,feature,pooled=False):
 tk,tc,ts=agg[train]; vk,vc,vs=agg[test]
 ranks=[]
 for p in range(16):
  if pooled:
   template=[sum(profile(train,feature,q,tk[q])[l] for q in range(p%4,16,4))/4 for l in range(32)]
  else:template=profile(train,feature,p,tk[p])
  out=[]
  for k in range(0,256,8):
   z=profile(test,feature,p,k)
   out.append(sum(a*b for a,b in zip(template,z)))
  ranks.append(1+sum(x>out[vk[p]>>3]+1e-9 for x in out))
 return ranks

def ranks_line0(name,feature):
 key,counts,sums=agg[name]
 ranks=[]
 for p in range(16):
  totalc=sum(counts[p]);totals=sum(sums[feature][p]);out=[]
  for k in range(0,256,8):
   bs=[k^x for x in range(8)]
   c=sum(counts[p][b] for b in bs);s=sum(sums[feature][p][b] for b in bs)
   out.append(abs(s/c-(totals-s)/(totalc-c)))
  ranks.append(1+sum(x>out[key[p]>>3]+1e-9 for x in out))
 return ranks

results=[]
for f in features:
 for m in ['line0','template','pooled']:
  if m=='line0': r0=ranks_line0('t00',f);r1=ranks_line0('t01',f)
  else:
   r0=ranks_template('t01','t00',f,m=='pooled')
   r1=ranks_template('t00','t01',f,m=='pooled')
  for name,group_ranks in [('t00',r0),('t01',r1)]:
   ranks256=[1+8*(rank-1) for rank in group_ranks]
   results.append([f,m,name,'original_key',f'{sum(ranks256)/16:.4f}',*ranks256])
  print(f,m,'mean ranks among 256',sum(results[-2][5:])/16,sum(results[-1][5:])/16,flush=True)

output=Path(__file__).with_name('first_round_results.csv')
with output.open('w',newline='') as file:
 writer=csv.writer(file)
 writer.writerow(['feature','method','dataset','key_type','mean_rank_256',*[f'byte_{p:02d}' for p in range(16)]])
 writer.writerows(results)
print('Wrote',output)
