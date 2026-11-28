
"""
amr_engine.py
-------------
ResistScan detection engine.

Pipeline:
  1. Load NCBI Reference Gene Catalog metadata (data_report.jsonl).
  2. Load matching reference nucleotide sequences (nucleotide.fna).
  3. Build a k-mer index of the uploaded genome.
  4. Match reference sequences in forward and reverse orientations.
  5. Classify hits as acquired resistance gene markers or point-mutation
     locus markers, with cautious interpretations and confidence levels.

IMPORTANT:
  * Uses exact and approximate ungapped matching, not a full gapped aligner.
  * For NCBI POINT entries, the reference is wild-type. An exact match
    is NOT a resistance signal. A divergent match is not confirmation
    of a specific resistance mutation.
"""

import json
import re

import numpy as np
import pandas as pd
from Bio import SeqIO
from Bio.Seq import Seq

import config


# ---------------------------------------------------------------------------
# Low-level sequence helpers
# ---------------------------------------------------------------------------

_BASE_CODE = {"A": 0, "C": 1, "G": 2, "T": 3}
_HEADER_PATTERN = re.compile(r"([^:\s]+):(\d+)-(\d+)")


def encode_kmer(kmer):
    """Encode a k-mer using 2-bit encoding. Return None for ambiguous bases."""
    value = 0
    for base in kmer:
        code = _BASE_CODE.get(base)
        if code is None:
            return None
        value = (value << 2) | code
    return value


def seed_offsets(length, k=config.SEED_K, n_seeds=config.NUM_SEEDS):
    """Return evenly distributed seed offsets."""
    if length < k:
        return []

    span = length - k

    if span == 0 or n_seeds <= 1:
        return [0]

    step = span / (n_seeds - 1)
    return sorted({round(i * step) for i in range(n_seeds)})


def hamming_identity(seq_a, seq_b):
    """Return sequence identity and mismatch count."""
    length = len(seq_a)

    if length == 0 or length != len(seq_b):
        return 0.0, max(len(seq_a), len(seq_b))

    arr_a = np.frombuffer(seq_a.encode("ascii"), dtype=np.uint8)
    arr_b = np.frombuffer(seq_b.encode("ascii"), dtype=np.uint8)

    mismatches = int(np.count_nonzero(arr_a != arr_b))
    identity = 1.0 - (mismatches / length)

    return identity, mismatches


def classify_identity(identity, mismatches):
    """Classify a sequence match."""
    if mismatches == 0:
        return "Exact match"

    if identity >= config.HIGH_IDENTITY_THRESHOLD:
        return "High-similarity match"

    if identity >= config.REPORT_IDENTITY_FLOOR:
        return "Divergent match"

    return None


# ---------------------------------------------------------------------------
# Metadata loading
# ---------------------------------------------------------------------------

def load_metadata():
    """Load AMR metadata from NCBI data_report.jsonl."""

    if not config.METADATA_FILE.exists():
        raise FileNotFoundError(
            f"NCBI metadata not found: {config.METADATA_FILE}"
        )

    metadata = {}

    stats = {
        "lines_read": 0,
        "json_parse_errors": 0,
        "non_amr_type_skipped": 0,
        "susceptible_subtype_skipped": 0,
        "entries_without_usable_range": 0,
        "entries_indexed": 0,
    }

    with open(config.METADATA_FILE, encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()

            if not line:
                continue

            stats["lines_read"] += 1

            try:
                item = json.loads(line)
            except (ValueError, TypeError):
                stats["json_parse_errors"] += 1
                continue

            if item.get("type") != "AMR":
                stats["non_amr_type_skipped"] += 1
                continue

            subtype = item.get("subtype") or "AMR"

            if subtype == "AMR-SUSCEPTIBLE":
                stats["susceptible_subtype_skipped"] += 1
                continue

            found_usable_range = False

            for field in ("refseqNucleotide", "genbankNucleotide"):
                nucleotide = item.get(field) or {}

                if not isinstance(nucleotide, dict):
                    continue

                accession = nucleotide.get("accessionVersion")

                if not accession:
                    continue

                ranges = nucleotide.get("range", [])

                if isinstance(ranges, dict):
                    ranges = [ranges]

                if not isinstance(ranges, list):
                    continue

                for region in ranges:
                    if not isinstance(region, dict):
                        continue

                    begin = region.get("begin")
                    end = region.get("end")

                    if begin is None or end is None:
                        continue

                    try:
                        start = int(begin)
                        finish = int(end)
                    except (ValueError, TypeError):
                        continue

                    metadata[(accession, start, finish)] = {
                        "allele": (
                            item.get("allele")
                            or item.get("geneSymbol")
                            or "Unknown"
                        ),
                        "gene_family": item.get("geneFamily", "Unknown"),
                        "product": item.get("productName", "Unknown"),
                        "class": item.get("class", "Unknown"),
                        "subclass": item.get("subclass", "Unknown"),
                        "type": item.get("type", "Unknown"),
                        "subtype": subtype,
                        "scope": item.get("scope", "Unknown"),
                        "accession": accession,
                        "start": start,
                        "end": finish,
                    }

                    found_usable_range = True
                    stats["entries_indexed"] += 1

            if not found_usable_range:
                stats["entries_without_usable_range"] += 1

    return metadata, stats


# ---------------------------------------------------------------------------
# Reference sequence loading
# ---------------------------------------------------------------------------

def load_reference_sequences(metadata):
    """Join reference FASTA sequences to NCBI metadata."""

    if not config.REFERENCE_FASTA.exists():
        raise FileNotFoundError(
            f"Reference FASTA not found: {config.REFERENCE_FASTA}"
        )

    references = []

    stats = {
        "unmatched_headers": 0,
        "no_metadata_match": 0,
        "too_short_skipped": 0,
    }

    for record in SeqIO.parse(str(config.REFERENCE_FASTA), "fasta"):
        match = _HEADER_PATTERN.search(record.id)

        if not match:
            stats["unmatched_headers"] += 1
            continue

        accession = match.group(1)
        start = int(match.group(2))
        end = int(match.group(3))

        info = metadata.get((accession, start, end))

        if not info:
            stats["no_metadata_match"] += 1
            continue

        sequence = str(record.seq).upper()

        if len(sequence) < config.MIN_REFERENCE_LEN:
            stats["too_short_skipped"] += 1
            continue

        references.append({
            **info,
            "sequence": sequence,
            "sequence_rc": str(
                Seq(sequence).reverse_complement()
            ),
            "reference_id": record.id,
        })

    return references, stats


# ---------------------------------------------------------------------------
# Genome indexing
# ---------------------------------------------------------------------------

def build_genome_index(contigs, k=config.SEED_K):
    """Build a k-mer index for the genome."""

    index = {}
    mask = (1 << (2 * k)) - 1

    for contig_idx, contig in enumerate(contigs):
        seq = contig["sequence"]

        h = 0
        valid_run = 0

        for i, base in enumerate(seq):
            code = _BASE_CODE.get(base)

            if code is None:
                valid_run = 0
                h = 0
                continue

            h = ((h << 2) | code) & mask
            valid_run += 1

            if valid_run >= k:
                pos = i - k + 1

                if h not in index:
                    index[h] = (contig_idx, pos)

    return index


# ---------------------------------------------------------------------------
# Sequence alignment
# ---------------------------------------------------------------------------

def best_alignment(
    seq_forward,
    seq_reverse_complement,
    kmer_index,
    contigs,
    k=config.SEED_K,
    n_seeds=config.NUM_SEEDS,
):
    """Find the best ungapped match in either orientation."""

    best = None
    tried_anchors = set()

    for strand, seq in (
        ("+", seq_forward),
        ("-", seq_reverse_complement),
    ):
        length = len(seq)

        for offset in seed_offsets(length, k, n_seeds):
            kmer_value = encode_kmer(seq[offset:offset + k])

            if kmer_value is None:
                continue

            anchor = kmer_index.get(kmer_value)

            if anchor is None:
                continue

            contig_idx, genome_pos = anchor
            implied_start = genome_pos - offset

            anchor_key = (strand, contig_idx, implied_start)

            if anchor_key in tried_anchors:
                continue

            tried_anchors.add(anchor_key)

            contig = contigs[contig_idx]

            if implied_start < 0:
                continue

            if implied_start + length > contig["length"]:
                continue

            candidate = contig["sequence"][
                implied_start:implied_start + length
            ]

            identity, mismatches = hamming_identity(seq, candidate)

            if best is None or identity > best["identity"]:
                best = {
                    "strand": strand,
                    "contig_idx": contig_idx,
                    "contig_id": contig["id"],
                    "start": implied_start,
                    "length": length,
                    "identity": identity,
                    "mismatches": mismatches,
                }

    return best


# ---------------------------------------------------------------------------
# Antibiotic summary
# ---------------------------------------------------------------------------

def build_antibiotic_summary(gene_df, point_df):
    """Aggregate detected markers by antibiotic class."""

    columns = [
        "Antibiotic class",
        "Subclass",
        "Allele / Marker",
        "Confidence",
    ]

    frames = []

    if gene_df is not None and not gene_df.empty:
        frames.append(gene_df[columns])

    if point_df is not None and not point_df.empty:
        divergent = point_df[
            point_df["Confidence"] != config.CONFIDENCE_WILD_TYPE
        ]

        if not divergent.empty:
            frames.append(divergent[columns])

    empty_summary = pd.DataFrame(columns=[
        "Antibiotic class",
        "Subclass",
        "Supporting markers",
        "Highest confidence",
        "Marker count",
    ])

    if not frames:
        return empty_summary

    combined = pd.concat(frames, ignore_index=True)

    combined["_rank"] = (
        combined["Confidence"]
        .map(config.CONFIDENCE_RANK)
        .fillna(0)
    )

    rows = []

    for (ab_class, subclass), group in combined.groupby(
        ["Antibiotic class", "Subclass"],
        dropna=False,
    ):
        top_rank = group["_rank"].max()

        top_confidence = group.loc[
            group["_rank"] == top_rank,
            "Confidence",
        ].iloc[0]

        markers = sorted(set(group["Allele / Marker"]))

        rows.append({
            "Antibiotic class": ab_class,
            "Subclass": subclass,
            "Supporting markers": ", ".join(markers),
            "Highest confidence": top_confidence,
            "Marker count": len(markers),
        })

    if not rows:
        return empty_summary

    return (
        pd.DataFrame(rows)
        .sort_values(
            by="Marker count",
            ascending=False,
        )
        .reset_index(drop=True)
    )


# ---------------------------------------------------------------------------
# Main analysis function
# ---------------------------------------------------------------------------

def analyze_fasta(fasta_path):
    """Run the complete ResistScan analysis pipeline."""

    if not config.REFERENCE_FASTA.exists():
        raise FileNotFoundError(
            f"Reference FASTA not found: {config.REFERENCE_FASTA}"
        )

    if not config.METADATA_FILE.exists():
        raise FileNotFoundError(
            f"NCBI metadata not found: {config.METADATA_FILE}"
        )

    genome_records = list(
        SeqIO.parse(str(fasta_path), "fasta")
    )

    if not genome_records:
        raise ValueError("Invalid or empty FASTA file.")

    contigs = []
    total_length = 0

    for record in genome_records:
        seq = str(record.seq).upper()

        contigs.append({
            "id": record.id,
            "sequence": seq,
            "length": len(seq),
        })

        total_length += len(seq)

    if total_length == 0:
        raise ValueError("The FASTA contains no sequence bases.")

    kmer_index = build_genome_index(contigs)

    metadata, meta_stats = load_metadata()

    references, ref_stats = load_reference_sequences(metadata)

    best_by_locus = {}

    for ref in references:
        result = best_alignment(
            ref["sequence"],
            ref["sequence_rc"],
            kmer_index,
            contigs,
        )

        if result is None:
            continue

        quality = classify_identity(
            result["identity"],
            result["mismatches"],
        )

        if quality is None:
            continue

        locus_key = (
            ref["allele"],
            result["contig_id"],
            result["start"],
            result["strand"],
        )

        existing = best_by_locus.get(locus_key)

        if (
            existing is not None
            and existing["identity"] >= result["identity"]
        ):
            continue

        best_by_locus[locus_key] = {
            **result,
            "quality": quality,
            "ref": ref,
        }

    gene_rows = []
    point_rows = []

    for hit in best_by_locus.values():
        ref = hit["ref"]

        identity_pct = round(
            hit["identity"] * 100,
            2,
        )

        base_row = {
            "Allele / Marker": ref["allele"],
            "Gene family": ref["gene_family"],
            "Gene / Product": ref["product"],
            "Antibiotic class": ref["class"],
            "Subclass": ref["subclass"],
            "Catalog scope": ref["scope"],
            "Contig": hit["contig_id"],
            "Query position (1-based)": hit["start"] + 1,
            "Strand": hit["strand"],
            "Reference length (bp)": hit["length"],
            "Identity to reference (%)": identity_pct,
            "Mismatches": hit["mismatches"],
            "Match quality": hit["quality"],
        }

        if ref["subtype"] == "POINT":

            if hit["mismatches"] == 0:
                interpretation = (
                    "Matches the curated wild-type reference exactly - "
                    "no divergence detected at this resistance-associated locus."
                )

                confidence = config.CONFIDENCE_WILD_TYPE

            else:
                interpretation = (
                    f"Diverges from the wild-type reference by "
                    f"{hit['mismatches']} position(s) at a known "
                    "resistance-associated locus. This may reflect the "
                    "catalogued resistance mutation or other sequence "
                    "variation; the exact nucleotide change is not "
                    "confirmed by this prototype."
                )

                confidence = config.CONFIDENCE_MUTATION_UNCONFIRMED

            point_rows.append({
                **base_row,
                "Interpretation": interpretation,
                "Confidence": confidence,
            })

        else:
            confidence = {
                "Exact match": config.CONFIDENCE_HIGH,
                "High-similarity match": config.CONFIDENCE_MODERATE,
                "Divergent match": config.CONFIDENCE_LOW,
            }.get(
                hit["quality"],
                config.CONFIDENCE_LOW,
            )

            gene_rows.append({
                **base_row,
                "Confidence": confidence,
            })

    gene_df = pd.DataFrame(gene_rows)
    point_df = pd.DataFrame(point_rows)

    antibiotic_summary = build_antibiotic_summary(
        gene_df,
        point_df,
    )

    warnings = []

    if total_length > config.LARGE_GENOME_WARNING_BP:
        warnings.append(
            f"Input is {total_length:,} bp, larger than a typical "
            "single bacterial genome assembly. Analysis may take "
            "longer and use more memory than usual."
        )

    return {
        "genome_length": total_length,
        "sequence_count": len(genome_records),
        "reference_count": len(references),
        "metadata_count": len(metadata),
        "gene_match_count": len(gene_df),
        "point_match_count": len(point_df),
        "gene_results": gene_df,
        "point_results": point_df,
        "antibiotic_summary": antibiotic_summary,
        "diagnostics": {
            **meta_stats,
            **ref_stats,
        },
        "warnings": warnings,
    }
