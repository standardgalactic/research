The Compositional Keyboard, source and verification files, December 2026.

The book is built from the-compositional-keyboard.tex, which inputs the part and appendix files in this folder. Appendices A and B are generated from the archival corpus by gen.py, and the fixture table in Appendix G is generated from verification/fixtures.json.

The verification folder holds the archival corpus (command-corpus.tsv), the layered corpus that separates original readings from editorial corrections (corpus-layered.tsv, produced by make-corpus-layers.py), the executable fixtures and property tests with their runners (run-fixtures.py and run-properties.py), and the execution records from Vim 9.1 (results-fixtures.log and results-properties.log). Run the two programs with python3 -I from inside the verification folder. The existence check behind the corpus column existence_status is recorded in exists.txt.
