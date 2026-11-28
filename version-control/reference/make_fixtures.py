"""Write the fixtures as JSON.

Expected results are written by hand from the text of draft 0.8. They are
never produced by running the implementation.
"""
import json
import pathlib

OUT = pathlib.Path(__file__).parent / "fixtures"


def occ(asset, a, b, start, track="main", role="narration", **extra):
    return {"asset": asset, "source": [a, b], "start": start, "track": track,
            "role": role, **extra}


def rev(occs, passages, parents=(), edges=None, occ_edges=None, derivations=()):
    """edges: {parent: [[u, v, kind]]}; occ_edges: {parent: [[k, l]]}."""
    lineage = {p: {"edges": (edges or {}).get(p, []),
                   "occurrences": (occ_edges or {}).get(p, [])} for p in parents}
    return {"work": "w", "parents": list(parents), "occurrences": occs,
            "passages": passages, "lineage": lineage, "derivations": list(derivations)}


def deriv(a, b, *segments):
    return {"from": a, "to": b, "segments": [list(map(list, s)) for s in segments]}


def ref(position, passage="P", occurrence="k", asset="a", revision="r1"):
    return {"revision": revision, "passage": passage, "occurrence": occurrence,
            "asset": asset, "position": position}


# One-hundred-unit samples per second keeps the arithmetic readable.
R = 100
base = rev({"k": occ("a", 0, 3000, 0)}, {"P": ["k"]})
keep = {"r1": [["P", "P", "preserved"]]}
fixtures = []


def add(name, kind, data, expect):
    fixtures.append({"name": name, "kind": kind, "input": data, "expect": expect})


def point(name, revisions, expect, derivations=None, reference=None, target="r2",
          assets=None):
    world = {"assets": assets or {"a": R, "b": R, "c": R, "d": R, "z": R},
             "revisions": revisions, "derivations": derivations or {}}
    add(name, "resolve", {"world": world, "reference": reference or ref(500),
                          "target": target}, expect)


def cand(o, position, attributes, derivations=((),)):
    return {"occurrence": o, "position": [str(position), "1"],
            "attributes": sorted(attributes), "derivations": [list(g) for g in derivations]}


# 01 insertion outside and inside the margin
for label, gap, summary, attrs in (
        ("outside", 2000, "Continued", ["source", "occurrence", "context"]),
        ("inside", 500, "Recontextualized", ["source", "occurrence"])):
    # r1: material Z, then silence-free spacer, then P. The new item sits before Z.
    r1 = rev({"z": occ("z", 0, 2000, 0), "k": occ("a", 0, 3000, 20)},
             {"Z": ["z"], "P": ["k"]})
    if label == "outside":
        r2 = rev({"n": occ("b", 0, 500, 0), "z": occ("z", 0, 2000, 5),
                  "k": occ("a", 0, 3000, 25)}, {"N": ["n"], "Z": ["z"], "P": ["k"]},
                 ["r1"], {"r1": [["P", "P", "preserved"], ["Z", "Z", "preserved"]]})
    else:
        r2 = rev({"z": occ("z", 0, 2000, 0), "n": occ("b", 0, 500, 20),
                  "k": occ("a", 0, 3000, 25)}, {"N": ["n"], "Z": ["z"], "P": ["k"]},
                 ["r1"], {"r1": [["P", "P", "preserved"], ["Z", "Z", "preserved"]]})
    point("insertion-%s-margin" % label, {"r1": r1, "r2": r2},
          {"summary": summary, "candidates": [cand("k", 500, attrs)], "descendants": ["P"]})

# 02 montage reuse without lineage
point("montage-reuse",
      {"r1": base, "r2": rev({"m": occ("a", 400, 600, 0)}, {"M": ["m"]}, ["r1"])},
      {"summary": "Rediscovered", "candidates": [cand("m", 500, ["source"])],
       "descendants": [], "ended_at": ["r2"]})

# 03 original reused beside a restored descendant
point("restored-beside-original",
      {"r1": base,
       "r2": rev({"l": occ("b", 0, 3000, 0), "x": occ("a", 400, 600, 100)},
                 {"P": ["l"], "App": ["x"]}, ["r1"], {"r1": [["P", "P", "derived"]]},
                 {"r1": [["k", "l"]]}, ["d1"])},
      {"summary": "Processed",
       "candidates": [cand("l", 500, ["derived", "occurrence"], (("d1",),)),
                      cand("x", 500, ["source"])],
       "descendants": ["P"]},
      {"d1": deriv("a", "b", ((0, 3000), (0, 3000)))})

# 04 two derivation paths reaching different positions
point("two-derivation-paths",
      {"r1": base,
       "r2": rev({"l": occ("d", 0, 3000, 0)}, {"P": ["l"]}, ["r1"],
                 {"r1": [["P", "P", "derived"]]}, {"r1": [["k", "l"]]},
                 ["ab", "bd", "ac", "cd"])},
      {"summary": "Ambiguous",
       # one paired step may carry a path of records
       "candidates": [cand("l", 500, ["derived", "occurrence"], (("ab", "bd"),)),
                      cand("l", 507, ["derived", "occurrence"], (("ac", "cd"),))],
       "descendants": ["P"]},
      {"ab": deriv("a", "b", ((0, 3000), (0, 3000))),
       "bd": deriv("b", "d", ((0, 3000), (0, 3000))),
       "ac": deriv("a", "c", ((0, 3000), (7, 3007))),
       "cd": deriv("c", "d", ((0, 3007), (0, 3007)))})

# 05 identifier retained on a branch lacking passage descent
point("identifier-without-descent",
      {"r1": base,
       "r2": rev({"k": occ("a", 0, 3000, 0)}, {"New": ["k"]}, ["r1"])},
      {"summary": "Rediscovered", "candidates": [cand("k", 500, ["source"])],
       "descendants": [], "ended_at": ["r2"]})

# 06 contested withdrawal across a merge
point("contested-merge",
      {"r1": base,
       "cut": rev({"y": occ("b", 0, 100, 0)}, {"Y": ["y"]}, ["r1"]),
       "kept": rev({"k": occ("a", 0, 3000, 0)}, {"P": ["k"]}, ["r1"], keep),
       "r2": rev({"k": occ("a", 0, 3000, 0)}, {"P": ["k"]}, ["cut", "kept"],
                 {"kept": [["P", "P", "preserved"]]})},
      {"summary": "Continued",
       "candidates": [cand("k", 500, ["source", "occurrence", "context"])],
       "descendants": ["P"], "contested": ["cut"]})

# 07 removed and later inserted again
point("removed-then-reinserted",
      {"r1": base,
       "mid": rev({"y": occ("b", 0, 100, 0)}, {"Y": ["y"]}, ["r1"]),
       "r2": rev({"k": occ("a", 0, 3000, 0)}, {"P": ["k"]}, ["mid"])},
      {"summary": "Rediscovered", "candidates": [cand("k", 500, ["source"])],
       "descendants": [], "ended_at": ["mid"]})

# 08 source used twice, marked use removed
point("duplicate-uses",
      {"r1": base,
       "r2": rev({"x": occ("a", 0, 1000, 0), "y": occ("a", 0, 1000, 10)},
                 {"X": ["x", "y"]}, ["r1"])},
      {"summary": "Ambiguous",
       "candidates": [cand("x", 500, ["source"]), cand("y", 500, ["source"])],
       "descendants": [], "ended_at": ["r2"]})

# 09 changed playback rate breaks context
point("rate-change",
      {"r1": base,
       "r2": rev({"k": occ("a", 0, 3000, 0, rate=2)}, {"P": ["k"]}, ["r1"], keep)},
      {"summary": "Recontextualized",
       "candidates": [cand("k", 500, ["source", "occurrence"])], "descendants": ["P"]})

# 10 withdrawn
point("withdrawn", {"r1": base, "r2": rev({}, {}, ["r1"])},
      {"summary": "Withdrawn", "candidates": [], "descendants": [], "ended_at": ["r2"]})


def interval(name, r1, r2, parts, expect, derivations=None, assets=None):
    world = {"assets": assets or {"a": R, "b": R, "c": R},
             "revisions": {"r1": r1, "r2": r2}, "derivations": derivations or {}}
    add(name, "interval", {"world": world,
                           "reference": {"revision": "r1", "parts": parts},
                           "target": "r2"}, expect)


def part(a, b, passage="P", occurrence="k", asset="a"):
    return {"passage": passage, "occurrence": occurrence, "asset": asset,
            "position": a, "end": b}


# 11 unequal sampling rates
interval("unequal-rates",
         rev({"k": occ("a", 0, 48000, 0), "m": occ("b", 0, 8000, 1)}, {"P": ["k", "m"]}),
         rev({"k": occ("a", 0, 48000, 0)}, {"P": ["k"]}, ["r1"], keep),
         [part(0, 48000), part(0, 8000, occurrence="m", asset="b")],
         {"sample_coverage": ["6", "7"], "duration_coverage": ["1", "2"],
          "summary": "Fragmented", "coherent_selections": 0},
         assets={"a": 48000, "b": 8000})

# 12 locally unique, jointly incompatible
interval("locally-unique-incoherent",
         base,
         rev({"x": occ("a", 1500, 3000, 0), "y": occ("a", 0, 1500, 15)},
             {"X": ["x", "y"]}, ["r1"]),
         [part(0, 3000)],
         {"summary": "Fragmented", "coherent_selections": 0,
          "sample_coverage": ["1", "1"]})

# 13 fractional correspondence at a boundary: image of j is 3j/2 + 1/4
interval("fractional-boundary",
         rev({"k": occ("a", 0, 10, 0)}, {"P": ["k"]}),
         rev({"l": occ("b", 0, 10, 0)}, {"P": ["l"]}, ["r1"],
             {"r1": [["P", "P", "derived"]]}, {"r1": [["k", "l"]]}, ["d"]),
         [part(0, 10)],
         {"parts": [{"from": ["0", "1"], "to": ["13", "2"], "candidates": ["l"]},
                    {"from": ["13", "2"], "to": ["10", "1"], "candidates": []}],
          "sample_coverage": ["13", "20"], "summary": "Fragmented"},
         {"d": deriv("a", "b", ((0, 10), ("1/4", "61/4")))})

# a single coherent selection without contextual continuity
interval("unique-selection-without-context",
         base,
         rev({"k": occ("a", 0, 3000, 0, rate=2)}, {"P": ["k"]}, ["r1"], keep),
         [part(0, 3000)],
         {"summary": "Recontextualized", "coherent_selections": 1,
          "witnessed_selections": 1})

# the worked example of Chapter 4: passages of twenty seconds
ex1 = rev({"ka": occ("a", 0, 2000, 0), "kb": occ("b", 0, 2000, 20),
           "kc": occ("c", 0, 2000, 40), "kd": occ("d", 0, 2000, 60)},
          {"A": ["ka"], "B": ["kb"], "C": ["kc"], "D": ["kd"]})


def example(edge_for_c=True):
    occs = {"i": occ("z", 0, 500, 0), "ka": occ("a", 0, 2000, 5),
            "b2": occ("z", 500, 2500, 25), "c1": occ("c", 0, 900, 45),
            "c2": occ("c", 1100, 2000, 54)}
    passages = {"I": ["i"], "A": ["ka"], "B2": ["b2"], "C1": ["c1"], "C2": ["c2"]}
    edges = [["A", "A", "preserved"], ["B", "B2", "replaced"],
             ["C", "C1", "split"], ["C", "C2", "split"]]
    return rev(occs, passages, ["r1"], {"r1": edges},
               {"r1": [["kc", "c1"], ["kc", "c2"]] if edge_for_c else []})


both = ["source", "occurrence"]
for name, args, edge, expect in (
        ("kept", (500, "A", "ka", "a"), True,
         ("Recontextualized", [cand("ka", 500, both)], ["A"])),
        ("rerecorded", (500, "B", "kb", "b"), True, ("Altered", [], ["B2"])),
        ("split-with-edge", (500, "C", "kc", "c"), True,
         ("Recontextualized", [cand("c1", 500, both)], ["C1", "C2"])),
        ("split-without-edge", (500, "C", "kc", "c"), False,
         ("Rediscovered", [cand("c1", 500, ["source"])], ["C1", "C2"])),
        ("cut-pause", (1000, "C", "kc", "c"), True, ("Altered", [], ["C1", "C2"])),
        ("removed", (500, "D", "kd", "d"), True, ("Withdrawn", [], []))):
    result = {"summary": expect[0], "candidates": expect[1], "descendants": expect[2]}
    if expect[0] == "Withdrawn":
        result["ended_at"] = ["r2"]
    point("example-" + name, {"r1": ex1, "r2": example(edge)}, result,
          reference=ref(*args))

# nested passages: context comes from the referenced passage on the timeline
nest1 = rev({"s": occ("a", 0, 500, 20), "t": occ("b", 0, 4000, 25)},
            {"Sentence": ["s"], "Section": ["s", "t"]})
nest2 = rev({"s": occ("a", 0, 500, 20), "t": occ("b", 0, 3000, 25)},
            {"Sentence": ["s"], "Section": ["s", "t"]}, ["r1"],
            {"r1": [["Sentence", "Sentence", "preserved"]]})
point("nested-passages", {"r1": nest1, "r2": nest2},
      {"summary": "Continued",
       "candidates": [cand("s", 200, ["source", "occurrence", "context"])],
       "descendants": ["Sentence"]},
      reference=ref(200, "Sentence", "s"))

# contiguous identical parts are joined before projections are compared
point("inaudible-split",
      {"r1": base,
       "r2": rev({"k": occ("a", 0, 1500, 0), "m": occ("a", 1500, 3000, 15)},
                 {"P": ["k", "m"]}, ["r1"], keep)},
      {"summary": "Continued",
       "candidates": [cand("k", 500, both + ["context"])], "descendants": ["P"]})

# trimmed in a middle revision, restored afterwards: the boundary that matters
# exists only in the middle revision
world = {"assets": {"a": R}, "derivations": {}, "revisions": {
    "r1": base,
    "mid": rev({"k": occ("a", 0, 1000, 0)}, {"P": ["k"]}, ["r1"], keep),
    "r2": rev({"k": occ("a", 0, 3000, 0)}, {"P": ["k"]}, ["mid"],
              {"mid": [["P", "P", "replaced"]]})}}
add("trimmed-then-restored", "interval",
    {"world": world, "reference": {"revision": "r1", "parts": [part(0, 3000)]},
     "target": "r2"},
    # a selection may not mix witnessed and unwitnessed members
    {"summary": "Fragmented", "coherent_selections": 0, "witnessed_selections": 0,
     "parts": [{"from": ["0", "1"], "to": ["1000", "1"], "candidates": ["k"]},
               {"from": ["1000", "1"], "to": ["3000", "1"], "candidates": ["k"]}]})

# one candidate reached by two derivation paths is one selection, not a conflict
interval("agreeing-derivation-paths", base,
         rev({"l": occ("d", 0, 3000, 0)}, {"P": ["l"]}, ["r1"],
             {"r1": [["P", "P", "derived"]]}, {"r1": [["k", "l"]]},
             ["ab", "bd", "ac", "cd"]),
         [part(0, 3000)],
         {"summary": "Processed", "coherent_selections": 1, "witnessed_selections": 1},
         {n: deriv(n[0], n[1], ((0, 3000), (0, 3000))) for n in ("ab", "bd", "ac", "cd")},
         assets={"a": R, "b": R, "c": R, "d": R})

interval("descendant-beside-reused-original", base,
         rev({"l": occ("b", 0, 3000, 0), "x": occ("a", 400, 600, 100)},
             {"P": ["l"], "App": ["x"]}, ["r1"], {"r1": [["P", "P", "derived"]]},
             {"r1": [["k", "l"]]}, ["d1"]),
         [part(400, 600)],
         {"summary": "Processed", "coherent_selections": 2, "witnessed_selections": 1},
         {"d1": deriv("a", "b", ((0, 3000), (0, 3000)))})

# two maps that agree at the first position of the part and nowhere else
interval("maps-crossing-at-start", base,
         rev({"l": occ("d", 0, 6000, 0)}, {"P": ["l"]}, ["r1"],
             {"r1": [["P", "P", "derived"]]}, {"r1": [["k", "l"]]},
             ["ab", "bd", "ac", "cd"]),
         [part(0, 1000)],
         {"summary": "Ambiguous", "coherent_selections": 2, "witnessed_selections": 2,
          "parts": [{"from": ["0", "1"], "to": ["1000", "1"], "candidates": ["l", "l"]}]},
         {"ab": deriv("a", "b", ((0, 3000), (0, 3000))),
          "bd": deriv("b", "d", ((0, 3000), (0, 3000))),
          "ac": deriv("a", "c", ((0, 3000), (0, 3000))),
          "cd": deriv("c", "d", ((0, 3000), (0, 6000)))},
         assets={"a": R, "b": R, "c": R, "d": R})

# 14 contradicted derivation: same candidates, ineligible
add("contradicted-derivation", "eligibility",
    {"result": {"candidates": [{"occurrence": "l", "derivations": [["d1"]]},
                               {"occurrence": "x", "derivations": [[]]}]},
     "tests": [], "status": {"d1": "contradicted"}}, ["x"])

# 15 commercial annotation after recontextualization
add("commercial-annotation", "migrate",
    {"basis": "function", "attributes": ["source", "occurrence"]}, False)
add("acoustic-annotation", "migrate",
    {"basis": "acoustic", "attributes": ["source"]}, True)

lecture = {"resource": "w", "capabilities": [["narration", "play", "main"]]}
loud = {"kind": "attenuate", "asset": "a", "source": [100, 200], "gain_db": -30}


def ev(**kw):
    return {"resource": "w", "role": "narration", "operation": "play", "region": "main",
            "object": "k", "asset": "a", "source": [0, 100], "gain_db": 0, **kw}


# 16 envelope follows source samples wherever they are placed
add("envelope-follows-source", "permitted",
    {"grants": [lecture], "restrictions": [loud],
     "events": [ev(source=[100, 200], start=900), ev(source=[100, 200], start=900, gain_db=-30),
                ev(source=[0, 100], start=100)]},
    [False, True, True])
add("exclusion-beats-selection", "permitted",
    {"grants": [lecture], "restrictions": [{"kind": "exclude-paid"}],
     "events": [ev(paid=True), ev()]}, [False, True])
add("controller-cannot-override", "remote",
    {"controller": True, "grants": [lecture], "restrictions": [{"kind": "exclude-paid"}],
     "event": ev(paid=True)}, False)


def block(o, a, b):
    return {**ev(object=o, source=[a, b]), "seconds_per_unit": "1/100"}


def emit(o, a, b, epoch=0):
    return {"type": "emit", "object": o, "source": [a, b], "epoch": epoch}


def trace(name, log, expect, bound="1/2"):
    add(name, "trace", {"grants": [lecture], "restrictions": [],
                        "plan": [block("A", 0, 100), block("B", 100, 200), block("C", 200, 300)],
                        "log": log, "bound": bound}, expect)


abc = [emit("A", 0, 100), emit("B", 100, 200), emit("C", 200, 300)]
trace("trace-plain", abc, [True, None])
trace("trace-subdivided", [emit("A", 0, 40), emit("A", 40, 100)], [True, None])
trace("trace-host-repeat", [abc[0], abc[1], abc[1]], [False, 2])
trace("trace-viewer-repeat", [abc[0], abc[1], {"type": "seek", "to": 1}, abc[1]], [True, None])
trace("trace-reordered", [abc[1]], [False, 0])
revoke = {"type": "revoke", "resource": "w"}
trace("revoke-within-bound", [abc[0], revoke, emit("B", 100, 150)], [True, None])
trace("revoke-beyond-bound", [abc[0], revoke, emit("B", 100, 150), emit("B", 150, 151)], [False, 3])


def manifest(parents, occs, **extra):
    return {"parents": parents, "occurrences": occs, **extra}


m1 = manifest([], {"k": occ("a", 0, 100, 0)})
sub = {"resource": "w", "update_classes": ["media", "treatment", "text", "constitutive"]}
for name, m2, expect in (
        ("update-corrected-narration", manifest(["r1"], {"l": occ("b", 0, 120, 0)}), True),
        ("update-new-companion",
         manifest(["r1"], {"k": occ("a", 0, 100, 0)}, companions=["c"]), False),
        ("update-new-paid",
         manifest(["r1"], {"l": occ("b", 0, 120, 0, paid="sponsor")}), False)):
    add(name, "update", {"grant": sub, "revisions": {"r1": m1, "r2": m2}}, expect)

paid = manifest([], {"k": occ("a", 0, 100, 0, paid="sponsor")})
for name, m_old, m_new, expect in (
        ("update-paid-declaration-removed", paid, manifest(["r1"], {"k": occ("a", 0, 100, 0)}), False),
        ("update-remastered", m1, manifest(["r1"], {"k": occ("a", 0, 100, 0, gain=-3)}), True),
        ("update-corrected-text", manifest([], {"k": occ("a", 0, 100, 0, text=["teh"])}),
         manifest(["r1"], {"k": occ("a", 0, 100, 0, text=["the"])}), True),
        ("update-new-track", m1, manifest(["r1"], {"k": occ("a", 0, 100, 0, track="overlay")}), False),
        ("update-new-language", m1, manifest(["r1"], m1["occurrences"], languages=["fr"]), False),
        ("update-unclassified-field", m1, manifest(["r1"], m1["occurrences"], telemetry="on"), False)):
    add(name, "update", {"grant": sub, "revisions": {"r1": m_old, "r2": m_new}}, expect)

history = {"r1": {"parents": [], "composition": "X"},
           "r2": {"parents": ["r1"], "composition": "Y"},
           "r3": {"parents": ["r2"], "composition": "X"}}
add("descendant-restores-composition", "head",
    {"revisions": history, "current": "r2", "new": "r3"}, "reinstatement")
add("backwards-to-ancestor", "head",
    {"revisions": history, "current": "r2", "new": "r1"}, "reinstatement")
add("superseded-head", "quorum", {"n": 3, "w": 2, "answers": {"L1": 1, "L2": 2}}, 2)
add("too-few-logs", "quorum", {"n": 3, "w": 2, "answers": {"L1": 1}}, "unknown")

rendition = {"signer": "s", "composition": "c", "paid": [], "events": "e",
             "language": "en", "tracks": "t", "evidence": "bit-exact"}
add("substitute-unaccepted-evidence", "substitute",
    {"current": rendition, "other": dict(rendition, evidence="binding-only"),
     "accepted": ["bit-exact"]}, "ask")

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    for i, f in enumerate(fixtures, 1):
        (OUT / ("%02d-%s.json" % (i, f["name"]))).write_text(
            json.dumps(f, indent=1, sort_keys=True) + "\n")
    print(len(fixtures), "fixtures written")
