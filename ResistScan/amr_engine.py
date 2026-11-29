
"""
ResistScan AMR detection engine.
Uses NCBI AMRFinderPlus through the cloud-compatible adapter.
"""

from pathlib import Path
import pandas as pd

from amrfinder_adapter import run_amrfinder


def _read_fasta_stats(fasta_path):
    """Read basic FASTA statistics without requiring another dependency."""
    sequence_count = 0
    genome_length = 0

    with open(fasta_path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                sequence_count += 1
            else:
                genome_length += len(line)

    if sequence_count == 0:
        raise ValueError("The uploaded file does not contain valid FASTA sequences.")

    return sequence_count, genome_length


def _get_column(df, possible_names, default=""):
    """Return the first matching column, ignoring case and extra spaces."""
    lookup = {str(col).strip().lower(): col for col in df.columns}

    for name in possible_names:
        key = name.strip().lower()
        if key in lookup:
            return df[lookup[key]]

    return pd.Series([default] * len(df), index=df.index)


def _normalise_results(raw):
    """Convert AMRFinderPlus output into consistent ResistScan tables."""
    if raw is None:
        raw = pd.DataFrame()

    if not isinstance(raw, pd.DataFrame):
        raw = pd.DataFrame(raw)

    if raw.empty:
        empty = pd.DataFrame()
        return empty, empty, empty

    symbol = _get_column(
        raw, ["Element symbol", "element_symbol", "Gene symbol", "Gene"]
    )
    name = _get_column(
        raw, ["Element name", "element_name", "Gene name", "Product"]
    )
    class_name = _get_column(
        raw, ["Class", "class", "Antibiotic class"]
    )
    subclass = _get_column(
        raw, ["Subclass", "subclass"]
    )
    subtype = _get_column(
        raw, ["Subtype", "subtype"]
    )
    contig = _get_column(
        raw, ["Contig id", "Contig", "contig_id"]
    )
    start = _get_column(
        raw, ["Start", "start"]
    )
    strand = _get_column(
        raw, ["Strand", "strand"]
    )
    identity = _get_column(
        raw,
        ["% Identity to reference", "%Identity", "Identity", "Percent identity"],
        default=None,
    )
    method = _get_column(
        raw, ["Method", "method"]
    )
    scope = _get_column(
        raw, ["Scope", "scope"]
    )

    try:
        identity = pd.to_numeric(identity, errors="coerce")
    except Exception:
        pass

    results = pd.DataFrame({
        "marker": symbol,
        "allele": symbol,
        "gene_family": symbol,
        "gene": symbol,
        "gene_product": name,
        "product": name,
        "antibiotic_class": class_name,
        "class": class_name,
        "subclass": subclass,
        "contig": contig,
        "position": start,
        "start": start,
        "strand": strand,
        "identity": identity,
        "identity_percent": identity,
        "method": method,
        "scope": scope,
        "confidence": "AMRFinderPlus reported",
        "match_quality": "AMRFinderPlus",
        "subtype": subtype,
    })

    point_mask = subtype.astype(str).str.upper().eq("POINT")
    point_results = results.loc[point_mask].copy().reset_index(drop=True)
    gene_results = results.loc[~point_mask].copy().reset_index(drop=True)

    summary_rows = []
    grouped = results.copy()
    grouped["antibiotic_class"] = (
        grouped["antibiotic_class"].fillna("").astype(str)
    )
    grouped["subclass"] = grouped["subclass"].fillna("").astype(str)

    for (class_value, subclass_value), group in grouped.groupby(
        ["antibiotic_class", "subclass"], dropna=False
    ):
        markers = [
            str(value)
            for value in group["marker"].tolist()
            if str(value).strip()
        ]
        summary_rows.append({
            "antibiotic_class": class_value or "Unclassified",
            "class": class_value or "Unclassified",
            "subclass": subclass_value or "Unclassified",
            "supporting_markers": ", ".join(sorted(set(markers))),
            "highest_confidence": "AMRFinderPlus reported",
            "marker_count": len(group),
        })

    summary = pd.DataFrame(summary_rows)
    return gene_results, point_results, summary


def analyze_fasta(fasta_path, organism=None):
    """
    Analyse a FASTA file using NCBI AMRFinderPlus.

    Returns the report structure consumed by the ResistScan Streamlit app.
    """
    fasta_path = Path(fasta_path)

    if not fasta_path.exists():
        raise FileNotFoundError(f"FASTA file not found: {fasta_path}")

    if fasta_path.stat().st_size == 0:
        raise ValueError("The uploaded FASTA file is empty.")

    sequence_count, genome_length = _read_fasta_stats(fasta_path)

    # Run the cloud-compatible NCBI AMRFinderPlus adapter.
    raw_results = run_amrfinder(
        str(fasta_path),
        organism=organism,
    )

    gene_results, point_results, antibiotic_summary = _normalise_results(
        raw_results
    )

    diagnostics = {
        "engine": "NCBI AMRFinderPlus",
        "engine_status": "completed",
        "amrfinder_version": "4.2.7",
        "gene_hits": len(gene_results),
        "point_hits": len(point_results),
    }

    warnings = [
        "AMRFinderPlus marker detection does not establish phenotypic resistance.",
        "Interpret results with organism, clinical context, and laboratory susceptibility testing.",
    ]

    if organism is None:
        warnings.append(
            "No organism was specified. Organism-dependent point-mutation "
            "screening may be limited."
        )

    if gene_results.empty and point_results.empty:
        warnings.append(
            "No reportable AMR markers were detected. This does not prove "
            "that the isolate is susceptible to antibiotics."
        )

    return {
        "genome_length": genome_length,
        "sequence_count": sequence_count,
        "reference_count": 0,
        "metadata_count": 0,
        "gene_match_count": len(gene_results),
        "point_match_count": len(point_results),
        "gene_results": gene_results,
        "point_results": point_results,
        "antibiotic_summary": antibiotic_summary,
        "diagnostics": diagnostics,
        "warnings": warnings,
    }
