"""Final G3 table (Table 4.8):  python -m qlscout.experiments.g3_report

Final G3 table from the second run (w9-x2a / w9-x2b) plus the X2c rows of the first run.

orig_success: the local gt.json (Python rescored with the AST GT and fixed class ranges).
X2a renamed: rescored locally from the harvested x2a/{old,new}.sarif with the original structure (same files/lines).
QLScout+Agent: main_llm where main_llm accepted, b12 (agent on the refusal) elsewhere.
"""
import collections, glob, json, os, statistics

from .. import config
from ..eval import score_files


W = os.path.dirname(config.case_dir('CVE-0000-0000'))
RESULTS = os.path.join(config.PKG, 'experiments', 'results')
from ..cli import load_cases
_LANG = {c.cve: c.lang for c in load_cases(['test_java.json', 'test_python.json'])}


def lang_of(cve):
    return _LANG.get(cve, 'java')


def jl(p):
    return json.load(open(p)) if os.path.isfile(p) else None


def orig(cve, run):
    g = jl(os.path.join(W, cve, 'runs', run, 'gt.json'))
    return None if g is None else bool(g.get('Success'))


def accepted(cve, run):
    r = jl(os.path.join(W, cve, 'runs', run, 'result.json'))
    return bool(r) and r.get('status') == 'accepted'


def h6(cve):
    r = jl(os.path.join(W, cve, 'runs', 'main_llm', 'result.json')) or {}
    return ((r.get('solution') or {}).get('verified') or {}).get('H6')


cves = sorted({p.split('/')[-5] for p in glob.glob(W + '/*/runs/*/x2a/result.json')})
rescored = {}
NOSTRUCT = set()


def x2a(cve, run):
    d = os.path.join(W, cve, 'runs', run, 'x2a')
    r = jl(os.path.join(d, 'result.json'))
    if r is None:
        return None
    if r.get('error') or not os.path.isfile(os.path.join(d, 'old.sarif')):
        return {'error': True}
    try:
        s = score_files(cve, os.path.join(d, 'old.sarif'), os.path.join(d, 'new.sarif') if os.path.isfile(os.path.join(d, 'new.sarif')) else None, lang_of(cve))
    except FileNotFoundError:  # no local structure tables: keep the score computed on Kaggle
        NOSTRUCT.add(cve)
        return {'renamed': bool(r.get('renamed_success'))}
    rescored[(cve, run)] = (r.get('renamed_success'), (s or {}).get('Success'))
    return {'renamed': bool((s or {}).get('Success'))}


def x2b(cve, run):
    return jl(os.path.join(W, cve, 'runs', run, 'x2b', 'result.json'))


METHODS = {'QLScout': lambda c: 'main_llm', 'QLScout-NoLLM': lambda c: 'main_nollm',
           'QLScout+Agent': lambda c: 'main_llm' if accepted(c, 'main_llm') else 'b12',
           'LLM-Agent': lambda c: 'b4', 'LLM-Agent+Check': lambda c: 'b10'}
SPLITS = {'QLScout (H6=True)': lambda c: h6(c) is True, 'QLScout (H6=False)': lambda c: h6(c) is False}

out = {}


def row(name, pick, filt=lambda c: True):
    a = collections.Counter(); b = collections.Counter(); ages = []; outside = []
    per_lang = collections.defaultdict(collections.Counter)
    for c in cves:
        if not filt(c):
            continue
        run = pick(c)
        if not accepted(c, run) or orig(c, run) is not True:
            continue
        L = lang_of(c)
        xa = x2a(c, run)
        if xa and not xa.get('error'):
            a['n'] += 1; a['inv'] += xa['renamed']; per_lang[L]['n'] += 1; per_lang[L]['inv'] += xa['renamed']
        elif xa:
            a['err'] += 1
        xb = x2b(c, run)
        if xb and not xb.get('error') and xb.get('release_tag'):
            b['n'] += 1; b['clean'] += bool(xb.get('clean')); outside.append(xb.get('release_alerts_outside_gt') or 0)
            ages.append(xb.get('release_age_days') or 0); b['age180'] += (xb.get('release_age_days') or 0) >= 180
            if xb.get('revert_clean'):
                b['rc'] += 1; b['reg'] += bool(xb.get('regression_caught'))
        elif xb:
            b['err' if xb.get('error') else 'notag'] += 1
    out[name] = {'x2a': dict(a), 'x2a_lang': {k: dict(v) for k, v in per_lang.items()}, 'x2b': dict(b),
                 'outside_mean': round(statistics.mean(outside), 2) if outside else None,
                 'outside_nonzero': sum(1 for o in outside if o), 'age_median': statistics.median(ages) if ages else None}


for n, p in METHODS.items():
    row(n, p)
for n, f in SPLITS.items():
    row(n, METHODS['QLScout'], f)

# X2c from the first run (unchanged protocol); QLScout+Agent = main_llm rows + b12 rows (b12 exists only for refusals)
units = json.load(open(os.path.join(RESULTS, 'g3_units.json')))
x2c = collections.defaultdict(collections.Counter)
for u in units:
    if not u['run'].startswith('x2c'):
        continue
    for r in (u.get('result') or {}).get('rows', []):
        for key in {r['run'], 'merged' if r['run'] in ('main_llm', 'b12') else None} - {None}:
            k = x2c[key]; k['pairs'] += 1; k['hit'] += bool(r.get('hit_method')); k['alerts'] += r.get('alerts') or 0
for k, v in x2c.items():
    v = dict(v); v['alerts_per_pair'] = round(v['alerts'] / v['pairs'], 1) if v['pairs'] else None
    out.setdefault('_x2c', {})[k] = v
changed = {f'{c}/{r}': v for (c, r), v in rescored.items() if v[0] != v[1]}
out['_x2a_rescore_changed'] = changed
out['_no_local_structure'] = sorted(NOSTRUCT)
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(RESULTS, 'g3_final.json'), 'w'), indent=1)
