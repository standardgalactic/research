# Representation Is Not Execution: Executable Companion

Author: Flyxion

This standard-library-only Rust crate accompanies the essay's mathematical examples. Run `cargo test` from this folder. Run `cargo test --release` for the same checks with optimization. No dependencies or network access are required after Rust is installed. This is a reference implementation and conformance suite, not a performance benchmark or a proof of general correctness.

## Numerical contract

`Rational<B>` models reduced rational pairs with numerator magnitude and positive denominator at most `2^B - 1`. The sign is separate. This implementation supports `1 <= B <= 31`; larger bounds are explicitly rejected. Constructors normalize negative denominators, reduce before checking representability, and canonicalize zero to `(0,1)`. Arithmetic uses wider i128 intermediates and applies the bound to the reduced result. An out-of-range result returns `Err(RationalOutOfRange)`; zero denominators and division by zero have separate errors. Errors compose through Rust's `Result`, so an intermediate failure is not repaired by a later operation. This is not an arbitrary-precision rational library. Its wider scratch arithmetic is part of its implementation contract.

`threshold` implements the essay's threshold function on integer inputs with a strictly positive integer threshold and an inclusive zero region. `clip` also has an integer input domain; unlike clipping real inputs to an interval, integer clipping here produces only -1, 0, or 1.

## Encoding contract

`pack_5_trits` implements `sum((t[j]+1)*3^j)` with digit zero least significant. `unpack_5_trits` rejects bytes 243 through 255. The suite enumerates all 243 trit tuples and all invalid byte values. The all-zero tuple encodes as byte 121.

`flip_counts` enumerates all 1,944 valid-byte/bit-position pairs and returns `[1,1,3,3,13,13,13,13]`. The total 60 is a combinatorial count. Interpreting 60/1944 as a detection probability requires independent uniform sampling of valid bytes and bit positions; it is not a measured hardware error rate. A second enumeration from invalid bytes checks the same boundary in reverse.

`pack_weights` extends the exact five-trit mapping to arbitrary vector lengths by zero-padding the last group. The original length is carried by the activations. `dot_table` checks exact byte count and canonical zero padding, including invalid bytes. Padding is an explicit companion convention, not an additional claim about compression.

## DOT contract

Weights are trits, activations are i8 values in [-127,127], lengths agree, and length is at most 16,909,320. All public DOT functions reject a longer vector, even if that particular vector's sum would fit. The common length bound guarantees every subset sum fits i32 because its magnitude is at most 127*n. The reference uses exact i64 accumulation and checked conversion; the scalar and tree implementations use checked i32 sums. Tree reduction visits right subtrees first and uses O(log n) stack space. Table-driven DOT consumes packed weights and builds a 243-entry decode table within the call.

Tests compare scalar, packed table-driven, and reordered tree implementations with the independent i64 reference. They cover every length-at-most-three combination of trits and activations from {-127,-1,0,1,127}, mixed longer vectors, empty and partial groups, invalid inputs, and full-size positive and negative boundary vectors. The default suite includes the full boundary test; expect tens of megabytes of memory and additional runtime in debug mode.

At length 16,909,320, the extremal sums are +/-2,147,483,640. At the next length, the all-positive mathematical sum is 2,147,483,767, beyond i32. The suite checks this counterexample in i64 and separately verifies domain rejection. It does not claim to execute an overflowing conforming DOT call. The alternate -128 bound is checked algebraically; the implemented DOT APIs deliberately reject -128.

Conformance tests establish agreement on tested cases. The all-subset bound is the accompanying mathematical argument for arbitrary reduction order within the declared domain; finite testing alone does not prove it.

## Files and commands

`src/lib.rs` contains the reference APIs. `tests/conformance.rs` contains the suite. `Cargo.toml` declares no dependencies. `Cargo.lock` records the local package. `VALIDATION.txt` records checks actually run while preparing this copy.

Run `cargo test` and optionally `cargo test --release`. Review and commit the folder in your chosen repository. No repository, remote, publication, or author licensing decision is configured by this companion.
