"""Independent single-byte final-round timing attack (training diagnostic).

For each byte and each K10 guess, split traces by the predicted inverse-S-box
cache line and score the between-line timing variance.  This deliberately
ignores pairwise cache-line collisions; it is a useful comparator for the
successful expanded 120-pair attack.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from load_data import load_dataset

def sbox():
    def mul(a,b):
        o=0
        for _ in range(8):
            if b&1:o^=a
            a=((a<<1)^(0x1b if a&0x80 else 0))&255; b>>=1
        return o
    def pw(a,n):
        o=1
        while n:
            if n&1:o=mul(o,a)
            a=mul(a,a); n>>=1
        return o
    return np.array([((lambda x: x ^ ((x<<1|x>>7)&255) ^ ((x<<2|x>>6)&255) ^ ((x<<3|x>>5)&255) ^ ((x<<4|x>>4)&255) ^ 0x63)(pw(v,254) if v else 0)) for v in range(256)],dtype=np.uint8)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('dataset',choices=['t00','t01']); ap.add_argument('--max-factor',type=float,default=2.0)
    a=ap.parse_args(); d=load_dataset(ROOT/f'{a.dataset}.tar.gz'); tr=d['traces']; t=np.array([x['t'] for x in tr],float); keep=t<=a.max_factor*t.min(); t=t[keep]; c=np.frombuffer(b''.join(bytes.fromhex(x['ct']) for x,k in zip(tr,keep) if k),dtype=np.uint8).reshape(-1,16)
    inv=np.empty(256,np.uint8); sb=sbox(); inv[sb]=np.arange(256,dtype=np.uint8)
    true=np.frombuffer(bytes.fromhex(d['k10']),dtype=np.uint8); ranks=[]; guesses=[]
    for i in range(16):
        score=np.empty(256)
        for g in range(256):
            line=inv[c[:,i]^g]>>3; counts=np.bincount(line,minlength=32).astype(float)
            means=np.divide(np.bincount(line,weights=t,minlength=32),counts,out=np.full(32,t.mean()),where=counts>0)
            score[g]=np.average((means-means.mean())**2,weights=counts)
        order=np.argsort(-score); guesses.append(order.tolist()); ranks.append(1+int(np.where(order==true[i])[0][0]))
    out={'dataset':a.dataset,'max_factor':a.max_factor,'true_k10':true.tobytes().hex(),'independent_k10':bytes(int(x[0]) for x in guesses).hex(),'ranks':ranks,'mean_rank':float(np.mean(ranks)),'full_key':False}
    print(json.dumps(out,indent=2)); (ROOT/'experiments'/f'{a.dataset}_single_byte_final_round.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__': main()
