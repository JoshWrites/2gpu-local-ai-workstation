"""Grade one solution in a sandbox: check.py TASK SOLUTION.py -> prints PASS or FAIL reason."""
import copy, json, random, sys
sys.path.insert(0, sys.argv[3])
from tasks import T

def main():
    name, path = sys.argv[1], sys.argv[2]
    spec, ref, gen, _ = T[name]
    R = {}; exec(ref, R)
    fn = next(l.split()[1].split('(')[0] for l in ref.splitlines() if l.startswith('def '))
    S = {'__name__': 'sol'}
    try:
        exec(open(path).read(), S)
    except BaseException as e:
        return f'FAIL load {type(e).__name__}'
    rng = random.Random(12345)
    for i in range(400):
        args = gen(rng)
        want = R[fn](*copy.deepcopy(args))
        try:
            got = S[fn](*copy.deepcopy(args))
            got = json.loads(json.dumps(got))
        except BaseException as e:
            return f'FAIL case {i} {type(e).__name__}: {str(e)[:80]} args={args!r:.150}'
        want = json.loads(json.dumps(want))
        same = got == want
        if not same and isinstance(want, float) and isinstance(got, (int, float)):
            same = abs(got - want) <= 1e-9 * max(1, abs(want))
        if not same:
            return f'FAIL case {i} args={args!r:.150} want={want!r:.60} got={got!r:.60}'
    return 'PASS'

print(main())
