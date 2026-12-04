"""Run every retained timing method on t11_blind without using blind labels.

Outputs are written under blind_methods/.  The final-round attack is run
separately because it is the joint full-key method; this script covers the
reference, DPA/CTA, template, independent-byte, and NumPy-MLP variants.
"""
from __future__ import annotations
import csv, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "experiments"))
from common import SBOX, aggregate  # noqa: E402
from neural_line_model import fit, line_totals  # noqa: E402
from load_data import load_dataset  # noqa: E402

def archive(name): return load_dataset(ROOT / f"{name}.tar.gz")

def trace_arrays(data):
    tr=data["traces"]; t=np.asarray([x["t"] for x in tr],float)
    pt=np.frombuffer(b"".join(bytes.fromhex(x["pt"]) for x in tr),dtype=np.uint8).reshape(-1,16)
    return pt,t

def write_rankings(name, method, scores, descending=True):
    path=OUT/f"{name}_{method}_rankings.csv"; top=[]
    with path.open("w",newline="") as f:
        w=csv.writer(f); w.writerow(["byte_position","rank_256","guess_hex","score"])
        for i,row in enumerate(scores):
            order=np.argsort(-row if descending else row,kind="stable"); top.append(int(order[0]))
            for rank,g in enumerate(order,1): w.writerow([i,rank,f"{int(g):02x}",f"{float(row[g]):.12g}"])
    return bytes(top).hex(),path.name

def reference(pt,t):
    counts=np.zeros((16,256)); sums=np.zeros((16,256))
    for i in range(16):
        counts[i]=np.bincount(pt[:,i],minlength=256); sums[i]=np.bincount(pt[:,i],weights=t,minlength=256)
    total_count=counts.sum(1); total_sum=sums.sum(1); out=np.zeros((16,256))
    for i in range(16):
        for g in range(256):
            sel=np.arange(g,g+8)^((np.arange(g,g+8)-g)*0) # keep explicit 8-value group
            sel=np.array([g^x for x in range(8)])
            hc=counts[i,sel].sum(); hs=sums[i,sel].sum(); oc=total_count[i]-hc; os=total_sum[i]-hs
            out[i,g]=abs(hs/hc-os/oc)
    return out

def dpa(pt,t):
    counts=np.zeros((16,256)); sums=np.zeros((16,256))
    for i in range(16): counts[i]=np.bincount(pt[:,i],minlength=256); sums[i]=np.bincount(pt[:,i],weights=t,minlength=256)
    out=np.zeros((16,256))
    for i in range(16):
        n=counts[i].sum(); mean=sums[i].sum()/n
        for g in range(256):
            sig=np.array([SBOX[v^g].bit_count() for v in range(256)])
            sm=sig@counts[i]/n
            out[i,g]=abs(np.sum((sums[i]-counts[i]*mean)*(sig-sm)))
    return out

def template_score(train_stats, blind_stats):
    def profile(stats,i,g):
        _,counts,slow=stats; vals=[]
        for line in range(32):
            idx=[g^((line<<3)|off) for off in range(8)]; c=sum(counts[i][v] for v in idx); vals.append(sum(slow[i][v] for v in idx)/c)
        a=np.asarray(vals); return a-a.mean()
    out=np.zeros((16,256))
    for i in range(16):
        templ=sum((profile(s,i,s[0][i]) for s in train_stats),np.zeros(32))/len(train_stats)
        for g in range(256): out[i,g]=float(templ@profile(blind_stats,i,g))
    return out

def mlp_score(train_stats, blind_stats):
    out=np.zeros((16,256))
    for i in range(16):
        probs=[]
        for stats in train_stats:
            p=fit(stats,i); probs.append(np.clip(p,1e-6,1-1e-6))
        for g in range(256):
            loss=0.0
            for p in probs:
                counts,slow=line_totals(blind_stats,i,g)
                loss += -sum(slow[l]*np.log(p[l])+(counts[l]-slow[l])*np.log1p(-p[l]) for l in range(32))
            out[i,g]=-loss
    return out

def independent_final(pt,t):
    # Here pt is actually ciphertext for final-round hypotheses.
    inv=np.empty(256,np.uint8); inv[np.asarray(SBOX)]=np.arange(256,dtype=np.uint8)
    out=np.zeros((16,256))
    for i in range(16):
        for g in range(256):
            line=inv[pt[:,i]^g]>>3; cnt=np.bincount(line,minlength=32).astype(float)
            means=np.divide(np.bincount(line,weights=t,minlength=32),cnt,out=np.full(32,t.mean()),where=cnt>0)
            out[i,g]=np.average((means-means.mean())**2,weights=cnt)
    return out

def main():
    data=archive("t11_blind"); pt,t=trace_arrays(data)
    # K0 first-round methods.
    stats=[aggregate(ROOT/f"{x}.tar.gz") for x in ("t00","t01")]
    blind_stats=aggregate(ROOT/"t11_blind.tar.gz")
    methods={"reference_dom":reference(pt,t),"dpa_sbox_hw":dpa(pt,t),"template":template_score(stats,blind_stats),"mlp":mlp_score(stats,blind_stats)}
    # Final round uses ciphertext, not plaintext.
    ct=np.frombuffer(b"".join(bytes.fromhex(x["ct"]) for x in data["traces"]),dtype=np.uint8).reshape(-1,16)
    methods["independent_final_k10"]=independent_final(ct,t)
    summary={"dataset":"t11_blind","methods":{}}
    for name,scores in methods.items():
        cand,file=write_rankings("t11_blind",name,scores)
        summary["methods"][name]={"target":"K10" if "final" in name else "K0","top_candidate":cand,"rankings":file}
    (OUT/"t11_blind_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()
