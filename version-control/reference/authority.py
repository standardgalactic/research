"""Grants, restrictions, updates, traces, and heads (draft 0.8).

Signatures, digests, and log proofs are assumed to have been verified before
any record reaches these functions.
"""
from fractions import Fraction as Q

# ------------------------------------------------------------ authorization


def covers(grant, event):
    cap = [event["role"], event["operation"], event["region"]]
    return event["resource"] == grant["resource"] and cap in grant["capabilities"]


def gain_at(restrictions, asset, position):
    """Ceiling in dB from source-anchored envelopes; None means no ceiling."""
    levels = [d["gain_db"] for d in restrictions
              if d["kind"] == "attenuate" and d["asset"] == asset
              and d["source"][0] <= position < d["source"][1]]
    return min(levels) if levels else None


def forbids(restriction, event):
    if restriction["kind"] == "exclude-paid":
        return bool(event.get("paid"))
    if restriction["kind"] == "exclude-object":
        return event.get("object") == restriction["object"]
    if restriction["kind"] == "attenuate":
        a, b = event.get("source", [0, 0])
        lo, hi = restriction["source"]
        overlaps = event.get("asset") == restriction["asset"] and max(a, lo) < min(b, hi)
        return overlaps and event.get("gain_db", 0) > restriction["gain_db"]
    raise ValueError("unknown restriction")


def permitted(grants, restrictions, event):
    return any(covers(g, event) for g in grants) and \
        not any(forbids(d, event) for d in restrictions)


def remote_command(controller_may, grants, restrictions, event):
    return controller_may and permitted(grants, restrictions, event)


def dependency_ok(parent_caps, edge, child_caps):
    if not edge.get("constitutive"):
        return False
    return all(c in parent_caps for c in child_caps)


# ------------------------------------------------------------ traces

def check_trace(grants, restrictions, plan, log, bound):
    """Check a session log against the plan.

    plan: list of events with "object", "source" [a,b), "seconds_per_unit".
    log:  actions and emissions in order. Emissions may subdivide blocks.
    bound: declared seconds that may lie beyond the output boundary.
    Returns (True, None) or (False, index of the first inadmissible entry).
    """
    grants, restrictions = list(grants), list(restrictions)
    cursor, offset, epoch, spill = 0, None, 0, Q(0)
    before = None  # authorization in force before the latest narrowing

    def skip():
        nonlocal cursor, offset
        while cursor < len(plan) and not permitted(grants, restrictions, plan[cursor]):
            cursor, offset = cursor + 1, None

    for i, entry in enumerate(log):
        kind = entry["type"]
        if kind in ("revoke", "restrict"):
            before = (list(grants), list(restrictions), Q(bound))
            if kind == "revoke":
                grants = [g for g in grants if g["resource"] != entry["resource"]]
            else:
                restrictions.append(entry["restriction"])
            epoch += 1
        elif kind == "override":
            restrictions.remove(entry["restriction"])
        elif kind == "seek":
            cursor, offset = entry["to"], None
        elif kind == "emit":
            if entry["epoch"] != epoch:
                # only material already beyond the boundary may still emerge
                if before is None or entry["epoch"] != epoch - 1:
                    return False, i
                allow = before
                if cursor >= len(plan) or not permitted(allow[0], allow[1], plan[cursor]):
                    return False, i
            else:
                skip()
            if cursor >= len(plan):
                return False, i
            block = plan[cursor]
            start = block["source"][0] if offset is None else offset
            a, b = entry["source"]
            if entry["object"] != block["object"] or a != start or not a < b <= block["source"][1]:
                return False, i
            if entry["epoch"] != epoch:
                spill += (b - a) * Q(block["seconds_per_unit"])
                if spill > before[2]:
                    return False, i
            offset = b
            if b == block["source"][1]:
                cursor, offset = cursor + 1, None
        else:
            return False, i  # no other transition exists
    return True, None


# ------------------------------------------------------------ updates

DEFAULT_CLASSES = {"media", "treatment", "text", "constitutive"}
TREATMENT = {"rate", "gain", "transforms", "layout"}


def diff(r, s):
    """The set of update classes touched between two manifests."""
    out = set()
    a, b = r["occurrences"], s["occurrences"]
    roles = {o["role"] for o in a.values()}
    outputs = {(o["role"], o.get("track")) for o in a.values()}
    if set(a) != set(b):
        out.add("media")
    for k in b:
        y = b[k]
        if (y["role"], y.get("track")) not in outputs:
            out.add("capability")
        if k not in a:
            if "declarations" in y:
                out.add("declaration")
            continue
        x = a[k]
        for field in set(x) | set(y):
            if x.get(field) == y.get(field):
                continue
            if field in ("asset", "source", "start", "track"):
                out.add("media")
            elif field in TREATMENT:
                out.add("treatment")
            elif field == "text":
                out.add("text")
            elif field == "role":
                out.add("capability" if y["role"] not in roles else "media")
            elif field in ("paid", "declarations"):
                out.add("declaration")
            else:
                out.add("unclassified")
    marks = lambda m: sorted(repr((k, o.get("paid"), o.get("declarations")))
                             for k, o in m["occurrences"].items()
                             if "paid" in o or "declarations" in o)
    if marks(r) != marks(s):
        out.add("declaration")
    grows = {"capabilities": "capability", "companions": "companion", "external": "companion",
             "features": "interpreter", "languages": "interpreter",
             "constitutive": "constitutive"}
    for field in (set(r) | set(s)) - {"parents", "occurrences", "composition"}:
        if r.get(field) == s.get(field):
            continue
        if field in grows:
            if any(v not in r.get(field, []) for v in s.get(field, [])):
                out.add(grows[field])
            if field != "constitutive" and \
                    any(v not in s.get(field, []) for v in r.get(field, [])):
                out.add("unclassified")  # no class describes the removal
        elif field == "mastering":
            out.add("treatment")
        elif field == "declarations":
            out.add("declaration")
        else:
            out.add("unclassified")
    return sorted(out)


def ancestors(revs, x):
    seen, todo = set(), list(revs[x]["parents"])
    while todo:
        p = todo.pop()
        if p not in seen:
            seen.add(p)
            todo += revs[p]["parents"]
    return seen


def permit_update(grant, revs, r, s):
    classes = set(grant.get("update_classes", []))
    advance = r in ancestors(revs, s)
    return advance and all(d in classes for d in diff(revs[r], revs[s]))


# ------------------------------------------------------------ heads

def classify_head(revs, current, new, earlier_heads=(), withdraws=()):
    if current in withdraws:
        return "retraction"
    if new == current:
        return "renewal"
    comp = lambda x: revs[x]["composition"]
    past = ancestors(revs, current) | set(earlier_heads)
    if comp(new) != comp(current) and any(comp(new) == comp(x) for x in past):
        return "reinstatement"
    return "advance" if current in ancestors(revs, new) else "switch"


def latest_head(n, w, answers):
    """answers: {log: greatest sequence number proved at its checkpoint}."""
    if len(answers) < n - w + 1:
        return "unknown"
    return max(answers.values())


def substitution(current, other, accepted):
    keys = ("signer", "composition", "paid", "events", "language", "tracks")
    if any(current[k] != other[k] for k in keys):
        return "ask"
    return "automatic" if other["evidence"] in accepted else "ask"
