"""Summaries and charts for Tasks 1-3 (reads results/*.json, writes charts/*.png and results/summary.json)."""
import math, os, json
import numpy as np
from common import load_json, save_json, CHARTS, RESULTS, H
from plotstyle import setup, SERIES, TEXT2

LABEL = {'hgj2': 'HGJ-style, 2 levels, {0,1}', 'hgj3': '3 levels, {0,1}', 'bcj3': 'BCJ-style, 3 levels, {-1,0,1}'}


def fit(xs, ys):
    """least squares log2(y) = c + b*n; returns b (exponent per n) and c."""
    b, c = np.polyfit(xs, np.log2(ys), 1)
    return float(b), float(c)


def task1(summary):
    plt = setup(); fig, ax = plt.subplots(figsize=(7.5, 4.5))
    out = {}
    for k, name in enumerate(('hgj2', 'hgj3', 'bcj3')):
        p = os.path.join(RESULTS, f'task1_{name}.json')
        if not os.path.exists(p):
            continue
        rows = load_json(f'task1_{name}.json')
        ns = sorted(set(r['n'] for r in rows)); tab = []
        for n in ns:
            rr = [r for r in rows if r['n'] == n]; ok = [r for r in rr if r['result'] == 'YES']
            tab.append(dict(n=n, runs=len(rr), success=len(ok), median_s=float(np.median([r['time_s'] for r in rr])),
                            mean_s=float(np.mean([r['time_s'] for r in rr])),
                            peak_mb=max(r['peak_kb'] for r in rr) / 1024, median_iters=float(np.median([r['iters'] for r in rr])),
                            time_per_iter=sum(r['time_s'] for r in rr) / sum(r['iters'] for r in rr),
                            time_per_success=(sum(r['time_s'] for r in rr) / len(ok)) if ok else None,
                            success_per_iter=len(ok) / sum(r['iters'] for r in rr)))
        full = [t for t in tab if t['runs'] >= 3 and t['success'] == t['runs']]
        full = [t for t in tab if t['success'] > 0]          # ratio estimator: total time / successes
        fitted = fit([t['n'] for t in full], [t['time_per_success'] for t in full]) if len(full) >= 3 else (None, None)
        hi = [t for t in full if t['n'] >= 56]
        fit_hi = fit([t['n'] for t in hi], [t['time_per_success'] for t in hi]) if len(hi) >= 3 else (None, None)
        it_fit = fit([t['n'] for t in full], [t['time_per_iter'] for t in full]) if len(full) >= 3 else (None, None)
        mem = fit([t['n'] for t in full], [t['peak_mb'] for t in full]) if len(full) >= 3 else (None, None)
        out[name] = dict(table=tab, time_exponent=fitted[0], time_exponent_n56plus=fit_hi[0], per_iteration_exponent=it_fit[0], memory_exponent=mem[0])
        for r in rows:
            if r['result'] == 'YES':
                ax.scatter(r['n'] + (k - 1) * 0.6, r['time_s'], s=14, color=SERIES[k], alpha=0.45, linewidths=0)
            else:
                ax.scatter(r['n'] + (k - 1) * 0.6, r['time_s'], s=40, color=SERIES[k], marker='x', linewidths=1.5)
        ax.plot([t['n'] + (k - 1) * 0.6 for t in full], [t['time_per_success'] for t in full], color=SERIES[k], marker='o',
                label=f"{LABEL[name]}: fitted 2^{fitted[0]:.3f}n" if fitted[0] else LABEL[name])
    if out:
        n0 = 48; ref = [t for t in out.get('hgj2', {}).get('table', []) if t['n'] == n0]
        if ref:
            xs = np.array([48, 96]); y0 = ref[0]['time_per_success']
            ax.plot(xs, y0 * 2 ** (0.291 * (xs - n0)), color=TEXT2, ls='--', lw=1.2, label='published BCJ slope 2^0.291n (anchored at n=48)')
            ax.plot(xs, y0 * 2 ** (0.337 * (xs - n0)), color=TEXT2, ls=':', lw=1.2, label='published HGJ slope 2^0.337n')
    ax.set_yscale('log'); ax.set_xlabel('n (n-bit numbers, planted weight n/2)'); ax.set_ylabel('seconds (dots: each instance; line: total time / successes)')
    ax.text(46, 2e4, 'x = NOT FOUND at the 1800 s cap. At n=72 (3 levels, {0,1}), n=80 (BCJ) and\nn=88 (HGJ) every try hit the 2^26-entry list cap (memory limit).', fontsize=7.5, color=TEXT2, ha='left', va='bottom')
    ax.set_title('Task 1: representation search, time to a verified witness', loc='left'); ax.legend(fontsize=8, loc='lower right')
    fig.savefig(f'{CHARTS}/task1_size_record.png'); plt.close(fig)
    summary['task1'] = out


def task2(summary):
    rows = load_json('task2_weight.json'); plt = setup()
    forced = load_json('task2_forced_guess.json') if os.path.exists(os.path.join(RESULTS, 'task2_forced_guess.json')) else []
    fidx = {(r['n'], r['seed']): r for r in forced}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    agg = []
    for ax, n in zip(axes, (48, 64)):
        rr = [r for r in rows if r['n'] == n]
        fr = sorted(set(r['frac'] for r in rr), reverse=True)
        def med(f, key):
            v = [key(r) for r in rr if r['frac'] == f]; v = [x for x in v if x]
            return float(np.median(v)) if v else None
        series = [('representation search (measured work)', lambda r: r['rep']['work'] if r['rep']['result'] == 'YES' else None),
                  ('weight-aware MITM (exact list count)', lambda r: r['wmitm']['work']),
                  ('fix 1: delete g=n/4 guessed numbers + representations', lambda r: fidx[(r['n'], r['seed'])]['work'] if (r['n'], r['seed']) in fidx and fidx[(r['n'], r['seed'])]['found'] else None),
                  ('fix 2: delete cost-optimal g + dedup_mitm', lambda r: r['fix_dedup'].get('work') if r['fix_dedup'].get('found') else None)]
        for k, (lab, key) in enumerate(series):
            ys = [med(f, key) for f in fr]
            pts = [(f, y) for f, y in zip(fr, ys) if y]
            ax.plot([p[0] for p in pts], [math.log2(p[1]) / n for p in pts], color=SERIES[k], marker='o', label=lab)
            for f, y in pts:
                agg.append(dict(n=n, frac=f, series=lab, median_work=y, log2_over_n=math.log2(y) / n))
        xs = np.linspace(0.04, 0.5, 60)
        ax.plot(xs, [H(x / 2) - x for x in xs], color=TEXT2, ls='--', lw=1.2, label='formula H(w/2) - w')
        ax.plot(xs, [H(x) / 2 for x in xs], color=TEXT2, ls=':', lw=1.2, label='formula H(w)/2')
        ax.set_title(f'n = {n}', loc='left'); ax.set_xlabel('solution weight w / n')
    axes[0].set_ylabel('log2(work) / n')
    h, l = axes[0].get_legend_handles_labels(); fig.legend(h, l, fontsize=8, loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.17))
    fig.suptitle('Task 2: representation advantage vs solution weight (medians of 3 instances)', x=0.01, ha='left')
    fig.savefig(f'{CHARTS}/task2_weight.png'); plt.close(fig)
    summary['task2'] = agg


def task3(summary):
    rows = load_json('task3_confidence.json'); plt = setup()
    fig, ax = plt.subplots(figsize=(7.5, 4.2)); out = []
    r_axis = np.arange(0, 720)
    for k, r in enumerate(rows):
        lab = f"{r['solver']} n={r['n']}: rate {r['rate']:.2f} (95% lo {r['rate_lo95']:.2f}) -> {r['reruns_for_1e6_lo95']} reruns"
        ax.plot(r_axis, np.log10((1 - r['rate_lo95']) ** r_axis), color=SERIES[k], label=lab)
        out.append({k2: v for k2, v in r.items() if k2 != 'instances'})
    ax.axhline(-6, color=TEXT2, ls='--', lw=1.2); ax.text(2, -5.8, 'miss chance 1e-6', color=TEXT2, fontsize=8)
    ax.set_xlabel('independent reruns'); ax.set_ylabel('log10(miss probability bound)')
    ax.set_ylim(-8, 0.2); ax.legend(fontsize=7.5)
    ax.set_title('Task 3: miss-probability bound vs reruns (planted YES, measured rates)', loc='left')
    fig.savefig(f'{CHARTS}/task3_confidence.png'); plt.close(fig)
    summary['task3'] = out


if __name__ == '__main__':
    s = {}
    for f in (task1, task2, task3):
        try:
            f(s)
        except FileNotFoundError as e:
            print('skip', f.__name__, e)
    save_json('summary.json', s)
    print(json.dumps(s.get('task1', {}), indent=1)[:3000])
