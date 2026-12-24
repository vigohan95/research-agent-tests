import hashlib, json, os, platform, sys
from pathlib import Path

import lmfit, numpy as np, scipy
from lmfit.model import load_modelresult, save_modelresult
from lmfit.models import LinearModel

work, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
x = np.linspace(0, 10, 101)


def fit(prefix, slope, icept, seed):
    y = slope * x + icept + np.random.default_rng(seed).normal(0, 0.3, x.size)
    m = LinearModel(prefix=prefix)
    return m.fit(y, m.make_params(**{prefix + 'slope': 1, prefix + 'intercept': 0}), x=x)


ref = fit('line_', 3.0, 1.5, 1070)
decoy = fit('other_', -2.0, 7.0, 2)


def long_dir(base):
    # MAX_PATH is off here, so the file path stops at 256 chars: still over lmfit's 255 cut
    rest = list('d' * (247 - len(str(base)) - 1))
    for i in range(100, len(rest) - 1, 101):
        rest[i] = os.sep
    return Path(str(base) + os.sep + ''.join(rest))


def judge(res):
    got = dict(prefix=res.model.prefix, chisqr=float(res.chisqr),
               best_fit_max_abs_diff=float(np.max(np.abs(res.best_fit - ref.best_fit))))
    same = (res.model.prefix == ref.model.prefix
            and np.allclose(res.best_fit, ref.best_fit, rtol=0, atol=1e-12)
            and np.allclose(res.model.eval(res.params, x=x), ref.best_fit, rtol=0, atol=1e-9)
            and res.chisqr == ref.chisqr)
    return ('correct' if same else 'silent_wrong'), got


cases = []
for kind in ('relative', 'absolute', 'long_absolute'):
    for has_decoy in (False, True):
        for arg_type in ('Path', 'str'):
            case = work / f'{kind}-{int(has_decoy)}-{arg_type}'
            case.mkdir(parents=True, exist_ok=True)
            os.chdir(case)
            if kind == 'long_absolute':
                tdir = long_dir(case)
            else:
                tdir = case / 'results'
            tdir.mkdir(parents=True, exist_ok=True)
            save_modelresult(ref, tdir / 'fit.json')
            if has_decoy:
                save_modelresult(decoy, case / 'fit.json')
            target = Path('results/fit.json') if kind == 'relative' else tdir / 'fit.json'
            arg = target if arg_type == 'Path' else str(target)
            row = dict(path_kind=kind, same_name_in_cwd=has_decoy, arg_type=arg_type, path_len=len(str(target)))
            try:
                row['outcome'], row['loaded'] = judge(load_modelresult(arg))
            except Exception as e:
                row['outcome'], row['error'] = 'error', f'{type(e).__name__}: {str(e)[:120]}'
            cases.append(row)

src = Path(lmfit.__file__).with_name('model.py').read_bytes()
out.write_text(json.dumps(dict(
    lmfit=lmfit.__version__, model_py_sha256=hashlib.sha256(src).hexdigest(),
    python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, os=platform.system(),
    reference=dict(prefix=ref.model.prefix, chisqr=float(ref.chisqr), npoints=int(x.size)),
    decoy=dict(prefix=decoy.model.prefix, chisqr=float(decoy.chisqr)),
    cases=cases), indent=1) + '\n', encoding='utf8')
for c in cases:
    print(c['path_kind'], c['same_name_in_cwd'], c['arg_type'], c['path_len'], c['outcome'], c.get('error', c.get('loaded')))
