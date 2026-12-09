"""Task 0: dedup_mitm validation (500 random instances) and family study at n = 40."""
import random, time
from common import run_measured, save_json, baseline_kb, CHARTS
from dedup import dedup_mitm
from exact import mitm
from ss import ss_heap
from rfamilies import FAMILIES
from tests.test_dedup import random_instances


def solve_both(a, t):
    st = {}; t0 = time.perf_counter(); d, w = dedup_mitm(a, t, st); t1 = time.perf_counter()
    if sum(a) < (1 << 62):
        ref = mitm(a, t)[0]; refname = 'exact.mitm'
    else:
        ref = ss_heap(a, t)[0]; refname = 'ss.ss_heap'
    t2 = time.perf_counter()
    ok_w = d == 'no' or sum(a[i] for i in w) == t
    return dict(dedup=d, ref=ref, ref_solver=refname, witness_ok=ok_w, dedup_s=t1 - t0, ref_s=t2 - t1, stats=st)


def main():
    out = {'baseline_kb': baseline_kb(), 'validation': [], 'families': []}
    for k, (n, bits, a, t) in enumerate(random_instances()):
        r = run_measured(solve_both, (a, t), timeout=120)
        v = r['value']
        out['validation'].append(dict(seed='tests.random_instances(seed=12345)#%d' % k, n=n, bits=bits,
                                      time_s=r['seconds'], peak_kb=r['peak_kb'], status=r['status'],
                                      result=v['dedup'], reference=v['ref'], ref_solver=v['ref_solver'],
                                      agree=v['dedup'] == v['ref'], witness_ok=v['witness_ok']))
    val = out['validation']
    out['validation_summary'] = dict(count=len(val), agree=sum(x['agree'] for x in val),
                                     yes=sum(x['result'] == 'yes' for x in val),
                                     big=sum(x['ref_solver'] == 'ss.ss_heap' for x in val))
    print(out['validation_summary'])
    n = 40
    for fam, gen in FAMILIES.items():
        for seed in range(3):
            for kind in ('planted', 'random'):
                a, t = gen(n, 1000 + seed, kind)
                r = run_measured(solve_both, (a, t), timeout=600)
                v = r['value']
                kept = [h['peak'] for h in v['stats']['halves']]
                row = dict(family=fam, kind=kind, seed=1000 + seed, n=n, time_s=r['seconds'], peak_kb=r['peak_kb'],
                           result=v['dedup'], reference=v['ref'], agree=v['dedup'] == v['ref'],
                           dedup_s=v['dedup_s'], mitm_s=v['ref_s'], peak_kept_per_half=kept,
                           final_kept_per_half=[h['kept'] for h in v['stats']['halves']],
                           full_half=2 ** (n // 2), complemented=v['stats']['complemented'])
                out['families'].append(row)
                print(fam, kind, seed, row['result'], row['agree'], kept, '%.2fs' % v['dedup_s'], '%.2fs' % v['ref_s'])
    save_json('task0_dedup.json', out)
    chart(out)


def chart(out):
    import math
    from plotstyle import setup, SERIES, TEXT2
    plt = setup()
    fams = list(dict.fromkeys(r['family'] for r in out['families']))
    vals = []
    for f in fams:
        rows = [r for r in out['families'] if r['family'] == f]
        vals.append((min(math.log2(max(r['peak_kept_per_half'])) for r in rows),
                     max(math.log2(max(r['peak_kept_per_half'])) for r in rows)))
    fig, ax = plt.subplots(figsize=(8, 4))
    y = range(len(fams))
    ax.barh(y, [v[1] for v in vals], color=SERIES[0], height=0.55)
    for i, v in enumerate(vals):
        ax.text(max(v[1], 20) + 0.4, i, '2^%.1f' % v[1], va='center', color=TEXT2, fontsize=9)
    ax.axvline(20, color=SERIES[1], lw=2, ls='--')
    ax.text(20.2, len(fams) - 0.6, 'plain MITM: 2^20 per half', color=SERIES[1], fontsize=9)
    ax.set_yticks(list(y)); ax.set_yticklabels(fams); ax.invert_yaxis()
    ax.set_xlabel('log2(largest distinct-total set kept in one half), worst of 6 runs')
    ax.set_xlim(0, 24); ax.grid(axis='y', visible=False)
    ax.set_title('Task 0: dedup_mitm distinct totals per half at n = 40', loc='left')
    fig.savefig(f'{CHARTS}/task0_dedup_totals.png'); plt.close(fig)


if __name__ == '__main__':
    main()
