"""
config.py
---------
Central configuration for ResistScan: file locations and tunable detection
thresholds. Keeping these in one place means every module (engine, app,
tests) agrees on the same paths and the same scientific thresholds.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# File locations
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

REFERENCE_DIR = BASE_DIR / "data" / "reference_db" / "ncbi_dataset" / "data"
REFERENCE_FASTA = REFERENCE_DIR / "nucleotide.fna"
METADATA_FILE = REFERENCE_DIR / "data_report.jsonl"

# Sample genome used by test_engine.py. This file is NOT created by this
# codebase - it is expected to already exist locally (per project setup).
SAMPLE_FASTA = BASE_DIR / "data" / "ecoli_k12.fasta"

# ---------------------------------------------------------------------------
# Matching algorithm parameters
# ---------------------------------------------------------------------------
# ResistScan locates each reference marker sequence inside the uploaded
# genome using a seed-and-extend strategy (short exact "seed" k-mers anchor
# a candidate position, then the full reference length is compared
# base-by-base against the genome at that position). This is NOT a full
# gapped aligner (no BLAST/indel handling) - it is a lightweight heuristic
# chosen so the whole prototype runs with pure Python + Biopython + NumPy,
# with no external aligner binary to install.
SEED_K = 21                 # length of each seed k-mer used for anchoring
NUM_SEEDS = 3                # distributed seed positions tried per sequence/orientation
MIN_REFERENCE_LEN = 60       # reference sequences shorter than this are skipped

# Identity thresholds (fraction of matching bases over the full reference
# length, once a candidate position has been anchored).
HIGH_IDENTITY_THRESHOLD = 0.95     # >= this (and not exact) -> "High-similarity match"
REPORT_IDENTITY_FLOOR = 0.80       # below this, a candidate is discarded entirely

# Soft warning only - analysis still runs, just may be slower / use more RAM.
LARGE_GENOME_WARNING_BP = 15_000_000

# ---------------------------------------------------------------------------
# Confidence vocabulary
# ---------------------------------------------------------------------------
# Acquired-gene confidence levels (subtype == "AMR")
CONFIDENCE_HIGH = "High"
CONFIDENCE_MODERATE = "Moderate"
CONFIDENCE_LOW = "Low"

# Point-mutation locus confidence/interpretation levels (subtype == "POINT")
CONFIDENCE_WILD_TYPE = "Wild-type (no mutation signal)"
CONFIDENCE_MUTATION_UNCONFIRMED = "Low - possible mutation, unconfirmed"

# Used to rank confidence levels when summarizing by antibiotic class.
CONFIDENCE_RANK = {
    CONFIDENCE_HIGH: 3,
    CONFIDENCE_MODERATE: 2,
    CONFIDENCE_LOW: 1,
    CONFIDENCE_MUTATION_UNCONFIRMED: 1,
    CONFIDENCE_WILD_TYPE: 0,
}

# ---------------------------------------------------------------------------
# App display text
# ---------------------------------------------------------------------------
APP_TITLE = "ResistScan"
APP_TAGLINE = "Antimicrobial resistance marker analysis from genomic FASTA sequences."

DISCLAIMER_TEXT = (
    "Research-use prototype. ResistScan performs reference-based sequence "
    "comparison only (exact and near-exact matching against the NCBI "
    "Reference Gene Catalog). It does not perform phenotypic antimicrobial "
    "susceptibility testing, and a detected genetic marker is not proof "
    "that a specific antibiotic will fail against this organism. "
    "Point-mutation rows flagged as diverging from the wild-type reference "
    "indicate sequence variation at a known resistance-associated locus; "
    "the exact nucleotide change is not confirmed at single-base resolution "
    "by this prototype. Do not use this tool for patient care, treatment, "
    "or any clinical decision."
)
