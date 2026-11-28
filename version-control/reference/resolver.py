"""Reference resolution for Revision-Native Media, draft 0.8, Chapter 4.

All coordinates are exact rationals. Every function is pure: records come in
as plain dictionaries and results go out as plain dictionaries.
"""
from fractions import Fraction as Q
from itertools import product

DEFAULT_MARGIN = Q(10)
LIMIT = 10000  # enumeration limit; exceeding it marks a result incomplete


class Truncated(Exception):
    pass


def q(x):
    return Q(*x) if isinstance(x, (list, tuple)) else Q(x)


def show(x):
    return [str(x.numerator), str(x.denominator)]


def bounded(items):
    out = []
    for item in items:
        out.append(item)
        if len(out) > LIMIT:
            raise Truncated
    return out


# ---------------------------------------------------------------- geometry

def span(world, occ):
    """Presentation interval of an occurrence."""
    m, n = map(q, occ["source"])
    start = q(occ["start"])
    speed = world["assets"][occ["asset"]] * q(occ.get("rate", 1))
    return start, start + (n - m) / speed


def time_of(world, occ, j):
    m = q(occ["source"][0])
    speed = world["assets"][occ["asset"]] * q(occ.get("rate", 1))
    return q(occ["start"]) + (j - m) / speed


def contains(occ, j):
    m, n = map(q, occ["source"])
    return m <= j < n


def follow(derivation, pair):
    """Carry two positions through one affine segment that contains both."""
    out = []
    for (a, b) in derivation["segments"]:
        a0, a1 = map(q, a)
        b0, b1 = map(q, b)
        if not (a0 < a1 and b0 < b1):
            raise ValueError("only increasing time maps are defined")
        if all(a0 <= j < a1 for j in pair):
            out.append(tuple(b0 + (j - a0) * (b1 - b0) / (a1 - a0) for j in pair))
    return sorted(set(out))


def carried(ev, gamma, pair):
    pairs = {pair}
    for name in gamma:
        pairs = {y for x in pairs for y in follow(ev[name], x)}
    return pairs


# ---------------------------------------------------------------- graphs

def revision_paths(world, r, s):
    """Every path r = x0, x1, ..., xn = s through the revision graph."""
    revs = world["revisions"]

    def back(x, seen):
        if x == r:
            yield (r,)
            return
        for p in sorted(revs[x]["parents"]):
            if p not in seen:
                for path in back(p, seen | {p}):
                    yield path + (x,)

    return bounded(back(s, {s}))


def evidence(world, r, s, paths):
    on = {x for p in paths for x in p} or {r, s}
    names = {d for x in on for d in world["revisions"][x].get("derivations", [])}
    missing = sorted(n for n in names if n not in world["derivations"])
    return {n: world["derivations"][n] for n in sorted(names) if n not in missing}, missing


def derivation_paths(ev, asset):
    """Paths from asset that repeat no asset, including the empty path."""
    def go(at, seen, path):
        yield path, at
        for name, d in sorted(ev.items()):
            if d["from"] == at and d["to"] not in seen:
                yield from go(d["to"], seen | {d["to"]}, path + (name,))

    return bounded(go(asset, {asset}, ()))


# ---------------------------------------------------------------- lineage

def occurrence(world, rev, k):
    return world["revisions"][rev]["occurrences"][k]


def paired_steps(world, ev, r0, r1, state):
    """Paired lineage steps (u,k,j) -> (v,l,j*) from r0 to its successor r1."""
    u, k, j = state
    line = world["revisions"][r1].get("lineage", {}).get(r0)
    if line is None:
        return
    old = occurrence(world, r0, k)
    new_rev = world["revisions"][r1]
    for (src, v, _kind) in line.get("edges", []):
        if src != u:
            continue
        for l in new_rev["passages"].get(v, []):
            new = new_rev["occurrences"][l]
            same = new["asset"] == old["asset"]
            m0, n0 = map(q, old["source"])
            m1, n1 = map(q, new["source"])
            retained = l == k and same and max(m0, m1) < min(n0, n1)
            declared = [k, l] in line.get("occurrences", [])
            if not (retained or declared):
                continue
            if same:
                if contains(new, j):
                    yield (v, l, j), ()
            else:
                for gamma, asset in derivation_paths(ev, old["asset"]):
                    if asset != new["asset"]:
                        continue
                    for jj, _ in sorted(carried(ev, gamma, (j, j))):
                        if contains(new, jj):
                            yield (v, l, jj), gamma


def witnesses(world, ev, paths, ref):
    """Chains of paired steps along single revision paths."""
    found = []
    for path in paths:
        chains = [(((ref["passage"], ref["occurrence"], q(ref["position"])),), ())]
        for r0, r1 in zip(path, path[1:]):
            chains = bounded(
                (states + (nxt,), used + gamma)
                for states, used in chains
                for nxt, gamma in paired_steps(world, ev, r0, r1, states[-1]))
        found += [{"path": path, "end": states[-1], "derivations": used}
                  for states, used in chains]
    return found


def descendants(world, u, paths):
    """Passages of the target reached from u, and revisions where lines end."""
    alive = set()
    for path in paths:
        here = {u}
        for r0, r1 in zip(path, path[1:]):
            edges = world["revisions"][r1].get("lineage", {}).get(r0, {}).get("edges", [])
            here = {v for (a, v, _) in edges if a in here}
        alive |= here
    return sorted(alive)


def endings(world, u, paths):
    ends = set()
    for path in paths:
        here = {u}
        for r0, r1 in zip(path, path[1:]):
            edges = world["revisions"][r1].get("lineage", {}).get(r0, {}).get("edges", [])
            here = {v for (a, v, _) in edges if a in here}
            if not here:
                ends.add(r1)
                break
    return sorted(ends)


# ---------------------------------------------------------------- context

def projection(world, rev, t, alpha, beta):
    """Contextual projection over the half-open window [t - alpha, t + beta)."""
    occs = world["revisions"][rev]["occurrences"]
    lo, hi = t - alpha, t + beta
    portions = []
    for occ in occs.values():
        a, b = span(world, occ)
        x, y = max(a, lo), min(b, hi)
        if x >= y:
            continue
        m = q(occ["source"][0])
        speed = world["assets"][occ["asset"]] * q(occ.get("rate", 1))
        fixed = (
            occ["asset"], q(occ.get("rate", 1)), occ.get("track", ""), occ.get("role", ""),
            repr(occ.get("transforms", [])), repr(occ.get("layout")),
            repr(occ.get("gain")), repr(world["revisions"][rev].get("mastering")),
            repr(occ.get("text", [])), repr(occ.get("declarations", [])))
        portions.append((x - t, y - t, m + (x - a) * speed, m + (y - a) * speed, fixed))
    chains = []
    for x, y, m, n, fixed in sorted(portions):
        for c in chains:
            if c[1] == x and c[3] == m and c[4] == fixed:
                c[1], c[3] = y, n
                break
        else:
            chains.append([x, y, m, n, fixed])
    end = max((span(world, o)[1] for o in occs.values()), default=Q(0))
    clipped = (max(Q(0), -lo), max(Q(0), hi - end))
    return sorted(map(tuple, chains)), clipped


def same_context(world, r, s, ref, o, j, margin):
    revs = world["revisions"]
    old = revs[r]["occurrences"][ref["occurrence"]]
    if q(old.get("rate", 1)) != q(revs[s]["occurrences"][o].get("rate", 1)):
        return False
    t = time_of(world, old, q(ref["position"]))
    spans = [span(world, revs[r]["occurrences"][k])
             for k in revs[r]["passages"][ref["passage"]]]
    h0, h1 = min(a for a, _ in spans), max(b for _, b in spans)
    alpha, beta = t - h0 + margin, h1 - t + margin
    t2 = time_of(world, revs[s]["occurrences"][o], j)
    return projection(world, r, t, alpha, beta) == projection(world, s, t2, alpha, beta)


# ---------------------------------------------------------------- resolution

def candidates(world, ref, s, margin=DEFAULT_MARGIN):
    r = ref["revision"]
    paths = revision_paths(world, r, s)
    ev, missing = evidence(world, r, s, paths)
    found = witnesses(world, ev, paths, ref)
    j = q(ref["position"])
    probe = (j + q(ref["end"])) / 2 if "end" in ref else j
    table = {}
    for gamma, asset in derivation_paths(ev, ref["asset"]):
        pairs = carried(ev, gamma, (j, probe))
        for o, occ in world["revisions"][s]["occurrences"].items():
            if occ["asset"] != asset:
                continue
            for jj, other in pairs:
                if not contains(occ, jj):
                    continue
                c = table.setdefault((o, jj, other), {"paths": set(), "witnesses": []})
                c["paths"].add(gamma)
                c["witnesses"] += [
                    w for w in found
                    if w["end"][1:] == (o, jj) and w["derivations"] == gamma]
    out = []
    for (o, jj, other), c in sorted(table.items()):
        attrs = set()
        if () in c["paths"]:
            attrs.add("source")
        if any(c["paths"] - {()}):
            attrs.add("derived")
        if c["witnesses"]:
            attrs.add("occurrence")
            if any(not w["derivations"] for w in c["witnesses"]) and \
                    same_context(world, r, s, ref, o, jj, margin):
                attrs.add("context")
        slope = (other - jj) / (probe - j) if probe != j else None
        out.append({"occurrence": o, "position": jj, "slope": slope, "attributes": attrs,
                    "derivations": sorted(c["paths"]),
                    "routes": sorted({w["path"] for w in c["witnesses"]})})
    return out, paths, missing


def summarize(cands, alive):
    linked = [c for c in cands if "occurrence" in c["attributes"]]
    if len(linked) == 1:
        a = linked[0]["attributes"]
        if {"source", "context"} <= a:
            return "Continued"
        return "Processed" if "derived" in a else "Recontextualized"
    if linked:
        return "Ambiguous"
    if cands:
        return "Rediscovered" if len(cands) == 1 else "Ambiguous"
    return "Altered" if alive else "Withdrawn"


def related(world, r, s):
    a, b = world["revisions"][r].get("work"), world["revisions"][s].get("work")
    return a == b or [a, b] in world.get("related_works", [])


def resolve(world, ref, s, margin=DEFAULT_MARGIN):
    """Point resolution, returned in canonical JSON-compatible form."""
    r = ref["revision"]
    if r not in world["revisions"] or s not in world["revisions"]:
        return {"summary": "Unavailable"}
    if not related(world, r, s):
        return {"summary": "Unrelated"}
    try:
        cands, paths, missing = candidates(world, ref, s, margin)
        alive = descendants(world, ref["passage"], paths)
        ends = endings(world, ref["passage"], paths)
    except Truncated:
        return {"summary": None, "incomplete": ["enumeration limit"]}
    result = {
        "summary": summarize(cands, alive),
        "candidates": [
            {"occurrence": c["occurrence"], "position": show(c["position"]),
             "attributes": sorted(c["attributes"]),
             "derivations": [list(g) for g in c["derivations"]]}
            for c in cands],
        "descendants": alive,
    }
    if not alive and paths:
        result["ended_at"] = ends
    if alive and ends:
        result["contested"] = ends
    if missing:
        result["summary"] = None
        result["incomplete"] = missing
    return result


def eligibility(result, tests, ev_status):
    """Second stage: which candidates may be used automatically."""
    out = []
    for c in result.get("candidates", []):
        # a candidate survives if some derivation path meets the policy
        ok = any(all(ev_status.get(d) != "contradicted" and
                     (not tests or ev_status.get(d) == "supported") for d in g)
                 for g in c["derivations"])
        if ok:
            out.append(c["occurrence"])
    return out


# ---------------------------------------------------------------- intervals

def breakpoints(world, ev, revisions, part):
    """Original coordinates at which candidate sets can change."""
    lo, hi = q(part["position"]), q(part["end"])
    cuts = {lo, hi}
    for gamma, asset in derivation_paths(ev, part["asset"]):
        # pieces: (orig0, orig1, slope, offset) with image = slope*x + offset
        pieces = [(lo, hi, Q(1), Q(0))]
        for name in gamma:
            nxt = []
            for x0, x1, m, c in pieces:
                for a, b in ev[name]["segments"]:
                    a0, a1 = map(q, a)
                    b0, b1 = map(q, b)
                    k = (b1 - b0) / (a1 - a0)
                    if k <= 0:
                        raise ValueError("only increasing time maps are defined")
                    u, v = sorted(((a0 - c) / m, (a1 - c) / m))
                    u, v = max(u, x0), min(v, x1)
                    if u < v:
                        cuts |= {u, v}
                        nxt.append((u, v, k * m, b0 + k * (c - a0)))
            pieces = nxt
        for occ in (o for x in revisions
                    for o in world["revisions"][x]["occurrences"].values()):
            if occ["asset"] != asset:
                continue
            for x0, x1, m, c in pieces:
                for bound in map(q, occ["source"]):
                    x = (bound - c) / m
                    if x0 < x < x1:
                        cuts.add(x)
    return sorted(cuts)


def domains_meet(x, y):
    return any(max(q(a[0]), q(c[0])) < min(q(a[1]), q(c[1]))
               for a, _ in x["segments"] for c, _ in y["segments"])


def compatible(ev, assets, choice):
    """Can each member take one derivation path so that no two of them, from
    the same original asset, use different records over a shared domain?"""
    def clash(g, h):
        return any(x != y and ev[x]["from"] == ev[y]["from"]
                   and domains_meet(ev[x], ev[y]) for x in g for y in h)

    def go(i, taken):
        if i == len(choice):
            return True
        return any(
            not any(a == assets[i] and clash(g, h) for a, h in taken)
            and go(i + 1, taken + [(assets[i], g)])
            for g in choice[i]["derivations"])

    return go(0, [])


def resolve_interval(world, ref, s, margin=DEFAULT_MARGIN):
    """ref["parts"] lists point references that also carry an "end"."""
    r = ref["revision"]
    revs = world["revisions"]
    if r not in revs or s not in revs:
        return {"summary": "Unavailable"}
    if not related(world, r, s):
        return {"summary": "Unrelated"}
    try:
        return _interval(world, ref, s, margin)
    except Truncated:
        return {"summary": None, "incomplete": ["enumeration limit"]}


def _interval(world, ref, s, margin):
    r = ref["revision"]
    revs = world["revisions"]
    paths = revision_paths(world, r, s)
    ev, missing = evidence(world, r, s, paths)
    pieces = []
    for part in ref["parts"]:
        on_paths = sorted({x for p in paths for x in p} | {r, s})
        cuts = breakpoints(world, ev, on_paths, part)
        for x, y in zip(cuts, cuts[1:]):
            point = dict(part, revision=r, position=x, end=y)
            cands, _, _ = candidates(world, point, s, margin)
            pieces.append((point, cands))
    total = sum(p["end"] - p["position"] for p, _ in pieces)
    covered = sum(p["end"] - p["position"] for p, c in pieces if c)
    secs = lambda p: (p["end"] - p["position"]) / world["assets"][p["asset"]]
    total_s = sum(secs(p) for p, _ in pieces)
    covered_s = sum(secs(p) for p, c in pieces if c)

    def target_times(p, c):
        occ = revs[s]["occurrences"][c["occurrence"]]
        length = c["slope"] * (p["end"] - p["position"])
        start = time_of(world, occ, c["position"])
        end = time_of(world, occ, c["position"] + length)
        return start, end, occ.get("track", "")

    def adjacent_before(a, b):
        """Were two original parts adjacent in the original presentation?"""
        x = revs[r]["occurrences"][a["occurrence"]]
        y = revs[r]["occurrences"][b["occurrence"]]
        return time_of(world, x, a["end"]) == time_of(world, y, b["position"]) \
            and x.get("track", "") == y.get("track", "")

    def coherent(choice):
        routes = [set(c["routes"]) for c in choice]
        if any(routes) and not (all(routes) and set.intersection(*routes)):
            return False
        if not compatible(ev, [p["asset"] for p, _ in pieces], choice):
            return False
        times = [target_times(p, c) for (p, _), c in zip(pieces, choice)]
        for i in range(len(choice) - 1):
            if times[i + 1][0] < times[i][1]:
                return False
            if adjacent_before(pieces[i][0], pieces[i + 1][0]) and (
                    times[i][1] != times[i + 1][0] or times[i][2] != times[i + 1][2]):
                return False
        return True

    selections, complete = [], bool(pieces) and all(c for _, c in pieces)
    if complete:
        size = 1
        for _, c in pieces:
            size *= len(c)
        if size > LIMIT:
            return {"summary": None, "incomplete": ["enumeration limit"]}
        selections = [ch for ch in product(*(c for _, c in pieces)) if coherent(ch)]
    witnessed = [ch for ch in selections if all("occurrence" in c["attributes"] for c in ch)]
    if len(witnessed) == 1:
        attrs = [c["attributes"] for c in witnessed[0]]
        if all({"source", "context"} <= a for a in attrs):
            summary = "Continued"
        elif any("derived" in a for a in attrs):
            summary = "Processed"
        else:
            summary = "Recontextualized"
    elif witnessed:
        summary = "Ambiguous"
    elif selections:
        summary = "Rediscovered" if len(selections) == 1 else "Ambiguous"
    elif covered:
        summary = "Fragmented"
    else:
        alive = any(descendants(world, p["passage"], paths) for p in ref["parts"])
        summary = "Altered" if alive else "Withdrawn"
    return {
        "summary": None if missing else summary,
        "coherent_selections": len(selections),
        "witnessed_selections": len(witnessed),
        "sample_coverage": show(covered / total),
        "duration_coverage": show(covered_s / total_s),
        "parts": [{"from": show(p["position"]), "to": show(p["end"]),
                   "candidates": [c["occurrence"] for c in cs]} for p, cs in pieces],
        **({"incomplete": missing} if missing else {}),
    }


def may_apply(basis, attributes, supporting_test=False, viewer_choice=False):
    """Default annotation migration conditions."""
    a = set(attributes)
    if basis == "acoustic":
        return "source" in a or ("derived" in a and supporting_test)
    if basis == "textual":
        raise ValueError("needs the text layer comparison, not implemented")
    if basis == "function":
        return {"occurrence", "context"} <= a
    if basis == "bookmark":
        return viewer_choice
    return "context" in a
