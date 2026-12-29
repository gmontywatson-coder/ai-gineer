"""python3 compare.py original.json optimized.json: the acceptance of a comparison. Exit 1 unless all of this holds:
- every case and step in cases.py ran in both copies, with no crash, time-out or unknown case;
- the optimized copy finds exactly what cases.py says a sound gate must find: the failing check, the parts, the kind. That list
  was written from how each design was broken, not from either copy's output, so a defect that both copies miss fails here;
- where the two copies differ at all (a check, a part, a severity, a number, a wording), the step is in cases.CORRECTED, which
  says what the original got wrong and why. A difference that isn't listed there fails, and so does a listed one that isn't seen."""
import json, sys
import cases

KEYS = ("problems", "quality", "review", "service", "mass", "cg", "box", "volumes", "raised", "stats")


def pick(r):
    # stats: the counts say how the work was done, which is what was changed; which mode ran must agree
    return {k: (r[k] or {}).get("mode") if k == "stats" else r[k] for k in KEYS if k in r}


def main(a, b, quiet=False):
    A, B = json.load(open(a)), json.load(open(b)); n, bad = {}, []
    for who, R in (("original", A), ("optimized", B)):
        bad += [f"{who}: case {x} is missing" for x in cases.CASES if x not in R] + [f"{who}: unknown case {x}" for x in R if x not in cases.CASES]
        bad += [f"{who}: {x} ran out of time" if r.get("timeout") else f"{who}: {x} exit {r.get('exit')}: {str(r.get('error'))[-200:]}"
                for x, r in R.items() if r.get("timeout") or r.get("exit") != 0]
        bad += [f"{who}: {x}.{st} is a step nothing is expected of" for x, r in R.items() for st in r.get("steps", {}) if st not in cases.EXPECT.get(x, {})]
    for name in cases.CASES:
        for st in cases.EXPECT[name]:
            at = f"{name}.{st}"
            x, y = ((R.get(name) or {}).get("steps", {}).get(st) for R in (A, B))
            if x is None or y is None:
                bad.append(f"{at}: no result from the {'original' if x is None else 'optimized'} copy"); n["no result"] = n.get("no result", 0) + 1
                continue
            wx, wy = cases.wrong(name, st, x), cases.wrong(name, st, y); fix = cases.CORRECTED.get((name, st))
            diff = [k for k in KEYS if pick(x).get(k) != pick(y).get(k)]
            v = "same" if not diff else "corrected" if fix else "DIFFERENT"
            if wy:
                v = "WRONG"; bad.append(f"{at}: the optimized copy is not what the case needs: {wy}")
            elif wx and not fix:
                bad.append(f"{at}: the original is not what the case needs, and that is not listed as corrected: {wx}")
            if diff and not fix:
                bad.append(f"{at}: differs in {', '.join(diff)}")
            if fix and not diff:
                bad.append(f"{at}: listed as corrected ({fix}) but both copies say the same")
            n[v] = n.get(v, 0) + 1
            if not quiet:
                print(f"{v:10s} {at}" + (f"  [{fix}]" if fix else ""))
                for k in diff:
                    print(f"             {k}: original  {json.dumps(x.get(k), default=str)[:300]}\n             {k}: optimized {json.dumps(y.get(k), default=str)[:300]}")
    if not quiet:
        print(n); print("ACCEPTED" if not bad else "NOT ACCEPTED:\n  " + "\n  ".join(bad))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:3]) else 0)
