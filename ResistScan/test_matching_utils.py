"""
test_matching_utils.py
-----------------------
Fast, self-contained tests for the core matching primitives in
amr_engine.py, using synthetic sequences instead of the real NCBI
database. These do NOT require data/reference_db or a sample genome, so
they can run anywhere, anytime, as a sanity check that the detection
algorithm itself is correct.

Run with:
    python test_matching_utils.py
"""

import random

from Bio.Seq import Seq

import amr_engine as engine

PASS = 0
FAIL = 0


def check(label, condition):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [PASS] {label}")
    else:
        FAIL += 1
        print(f"  [FAIL] {label}")


def random_dna(length, seed=None):
    rng = random.Random(seed)
    return "".join(rng.choice("ACGT") for _ in range(length))


def mutate(sequence, positions_and_bases):
    """Return sequence with specific 0-based positions replaced."""
    chars = list(sequence)
    for pos, base in positions_and_bases:
        chars[pos] = base
    return "".join(chars)


def main():
    print("\n===== encode_kmer =====")
    check("encodes ACGT deterministically", engine.encode_kmer("ACGT") == engine.encode_kmer("ACGT"))
    check("different kmers encode differently", engine.encode_kmer("ACGT") != engine.encode_kmer("TGCA"))
    check("ambiguous base returns None", engine.encode_kmer("ACGN") is None)

    print("\n===== seed_offsets =====")
    offsets_short = engine.seed_offsets(length=15, k=21, n_seeds=3)
    check("too-short sequence yields no offsets", offsets_short == [])

    offsets_exact = engine.seed_offsets(length=21, k=21, n_seeds=3)
    check("sequence exactly k long yields single offset 0", offsets_exact == [0])

    offsets_normal = engine.seed_offsets(length=1000, k=21, n_seeds=3)
    check("normal sequence yields 3 distinct offsets", len(offsets_normal) == 3)
    check("offsets are spread across the sequence", offsets_normal[0] == 0 and offsets_normal[-1] == 1000 - 21)

    print("\n===== hamming_identity =====")
    identity, mismatches = engine.hamming_identity("ACGTACGT", "ACGTACGT")
    check("identical sequences -> identity 1.0", identity == 1.0)
    check("identical sequences -> 0 mismatches", mismatches == 0)

    identity, mismatches = engine.hamming_identity("ACGTACGT", "ACGTACGA")
    check("single mismatch -> 1 mismatch counted", mismatches == 1)
    check("single mismatch -> identity 7/8", abs(identity - 0.875) < 1e-9)

    identity, mismatches = engine.hamming_identity("ACGT", "ACG")
    check("length mismatch handled without crashing", identity == 0.0)

    print("\n===== classify_identity =====")
    check("0 mismatches -> Exact match", engine.classify_identity(1.0, 0) == "Exact match")
    check("97% identity -> High-similarity match", engine.classify_identity(0.97, 10) == "High-similarity match")
    check("85% identity -> Divergent match", engine.classify_identity(0.85, 50) == "Divergent match")
    check("60% identity -> discarded (None)", engine.classify_identity(0.60, 100) is None)

    print("\n===== build_genome_index + best_alignment (synthetic genome) =====")
    random.seed(42)
    flank_a = random_dna(2000, seed=1)
    gene_wild_type = random_dna(1200, seed=2)
    flank_b = random_dna(2000, seed=3)
    genome_seq = flank_a + gene_wild_type + flank_b

    contigs = [{"id": "synthetic_contig_1", "sequence": genome_seq, "length": len(genome_seq)}]
    kmer_index = engine.build_genome_index(contigs, k=21)

    # Case 1: exact gene present -> should anchor with 0 mismatches at the
    # correct offset, on the '+' strand.
    rc_wild_type = str(Seq(gene_wild_type).reverse_complement())
    hit = engine.best_alignment(gene_wild_type, rc_wild_type, kmer_index, contigs)
    check("exact gene is found", hit is not None)