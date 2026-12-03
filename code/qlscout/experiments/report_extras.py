"""Extra tables of Chapter 4 not produced by report.py: QLScout+Agent (B12) and its variant without the certificate
(B12b) on D-QLC and D-test-J60, the constraint ablations (G5), the LLM-role ablations and the budget runs with the LLM.

  python -m qlscout.experiments.report_extras [--out work/report/extras.json]
"""
import argparse, json, os, statistics

from .. import config
from ..cli import load_cases
from . import report as R


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(config.ROOT, "work", "report", "extras.json"))
    args = ap.parse_args(argv)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    Q=R.qlcoder()
    java=[c.cve for c in load_cases(['test_java.json']) if c.cve in Q]
    j60=[c.cve for c in load_cases(['test_j60.json'])]
    O={r:R.outcomes(r) for r in ['main_llm','main_nollm','b10','b4','b12','abl_c1','abl_c2','abl_c3','abl_c4','abl_nobar2','l2_analyst','l3_modeler','l4_proposer','x3_b10_llm','x3_b20_llm','x3_b80_llm','x3_b80_nollm','x3_b20_nollm','x3_b10_nollm']}
    L=O['main_llm']
    def comb(fb):
        out={}
        for c,x in L.items():
            if x['status']=='refused':
                if c in fb: out[c]=fb[c]
            else: out[c]=x
        return out
    H12=comb(O['b12']); H12b=comb(O['b10'])
    res={}
    cv=[c for c in java if c in H12]
    s=R.summary(H12,cv); s['qlcoder_success']=sum(Q[c] for c in cv)
    ok={c for c in cv if H12[c]['success']}; q={c for c in cv if Q[c]}
    s.update(both=len(ok&q),only_ours=len(ok-q),only_qlc=len(q-ok),union=len(ok|q))
    res['hybrid_java']=s
    res['hybrid_java_missing']=[c for c in java if c in L and L[c]['status']=='refused' and c not in O['b12']]
    cj=[c for c in java if c in j60 and all(c in d for d in (H12,H12b,O['b10'],O['b4'],L))]
    res['j60_common']={'n':len(cj),'qlcoder':sum(Q[c] for c in cj),**{n:R.summary(d,cj) for n,d in (('main_llm',L),('b12',H12),('b12b',H12b),('b10',O['b10']),('b4',O['b4']))}}
    for n,d in (('b12',H12),('b12b',H12b)):
        okk={c for c in cj if d[c]['success']}; qq={c for c in cj if Q[c]}
        res['j60_common'][n].update(both=len(okk&qq),only_ours=len(okk-qq),only_qlc=len(qq-okk))
    ref=[c for c in cj if L[c]['status']=='refused']
    tok=lambda x: R._tokens(x)
    res['j60_refused']={'n':len(ref),'b12_success':sum(O['b12'][c]['success'] for c in ref if c in O['b12']),'b12b_success':sum(O['b10'][c]['success'] for c in ref),
      'b12_tokens_median':statistics.median([tok(O['b12'][c]) for c in ref if c in O['b12']]),'b12b_tokens_median':statistics.median([tok(O['b10'][c]) for c in ref]),
      'b12_tokens_sum':sum(tok(O['b12'][c]) for c in ref if c in O['b12']),'b12b_tokens_sum':sum(tok(O['b10'][c]) for c in ref)}
    # hybrid cost over all java cases
    ht=[tok(L[c])+(tok(O['b12'][c]) if L[c]['status']=='refused' and c in O['b12'] else 0) for c in cv]
    res['hybrid_cost']={'tokens_median_all':statistics.median(ht),'tokens_mean_all':statistics.mean(ht),'main_llm_tokens_median_all':statistics.median([tok(L[c]) for c in cv]),
       'b12_fallback_runs_median':statistics.median([O['b12'][c]['r'].get('fallback_runs',0) or 0 for c in cv if L[c]['status']=='refused' and c in O['b12']])}
    for r in ['abl_c1','abl_c2','abl_c3','abl_c4','abl_nobar2','l2_analyst','l3_modeler','l4_proposer','x3_b10_llm','x3_b20_llm','x3_b80_llm']:
        base='main_llm' if r.startswith(('l','x3_b')) and r.endswith(('llm','analyst','modeler','proposer')) and not r.endswith('nollm') else 'main_nollm'
        c2=[c for c in java if c in O[r] and c in O[base]]
        res[r]={'base':base,'n':len(c2),**{k:v for k,v in R.summary(O[r],c2).items() if k in('accepted','success','false_accepts','precision')},
                'base_success':sum(O[base][c]['success'] for c in c2),'base_fa':sum(O[base][c]['status']=='accepted' and not O[base][c]['success'] for c in c2),
                'tokens_median_acc':R.cost(O[r],c2).get('tokens_median_acc')}
    json.dump(res,open(args.out,'w'),indent=1,default=str)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
