# Revision-Native Media reference resolver

A small executable reading of draft 0.8: point and interval reference resolution (resolver.py), authorization, restrictions, session traces, automatic updates, publication heads, log quorums and rendition substitution (authority.py). It uses only the Python standard library and exact rational arithmetic.

## Running

Run `python3 run_fixtures.py` to check the implementation against the JSON files in fixtures/, and `python3 -m unittest test_properties` for the randomized checks. Run `python3 make_fixtures.py` to regenerate the fixtures. Expected values are written by hand in that script and are never produced by running the implementation. A second implementation can read the same JSON files; interval fixtures compare only the fields they state.

## What is checked

The fixtures cover the worked example of Chapter 4, the differential cases of Chapter 14 including nested passages, and selected authority, trace, update, head and quorum cases. The randomized checks compare interval resolution with resolution at every sample on generated three-revision histories, including the summary of each undivided part, confirm that object key order does not change a result, and confirm that removing a grant never permits an event that was previously refused.

## Limits

Signatures, digests, canonical serialization and log or map proofs are assumed to have been verified. Lineage total accounting and attenuation of constitutive dependencies are not validated. Textual annotation migration is not implemented. Interval reports omit multiplicity, order changes and discontinuities. Output regions are represented by track names. The specification, the expected values and the code have one author in common, so agreement among them is not independent differential testing.

## Relation to the draft

Draft 0.8 settles the questions that implementing draft 0.7 raised: derivation paths within one lineage step, partition of intervals at intermediate revisions, separation of witnessed from unwitnessed selections, a summary for every interval result, normalization of contextual projections, update classes, and the evidence set and context position where the earlier draft was silent.
