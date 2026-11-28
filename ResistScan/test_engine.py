"""
test_engine.py
---------------
Command-line integration test: runs the real ResistScan engine against your
locally downloaded NCBI reference data and sample genome. Unlike
test_matching_utils.py (which uses synthetic data and needs nothing else),
this test requires:

  data/ecoli_k12.fasta
  data/reference_db/ncbi_dataset/data/nucleotide.fna
  data/reference_db/ncbi_dataset/data/data_report.jsonl

to already exist locally (see README.md).

Run with:
    python test_engine.py
"""

import config
from amr_engine import analyze_fasta


def main():
    if not config.SAMPLE_FASTA.exists():
        raise FileNotFoundError(
            f"Test genome not found: {config.SAMPLE_FASTA}\n"
            "Place your sample genome at data/ecoli_k12.fasta."
        )

    report = analyze_fasta(config.SAMPLE_FASTA)

    print("\n===== RESISTSCAN ENGINE TEST =====")
    print("Genome bases:", f'{report["genome_length"]:,}')
    print("FASTA sequences/contigs:", report["sequence_count"])
    print("Reference sequences loaded:", f'{report["reference_count"]:,}')
    print("Metadata entries loaded:", f'{report["metadata_count"]:,}')
    print("Acquired-gene matches:", report["gene_match_count"])
    print("Point-mutation loci flagged:", report["point_match_count"])

    print("\n----- Diagnostics -----")
    for key, value in report["diagnostics"].items():
        print(f"  {key}: {value}")
    if report["reference_count"] == 0:
        print(
            "\n  WARNING: 0 reference sequences were loaded. This usually means "
            "either the NCBI data files are missing/empty, or their JSON field "
            "names differ from what this engine expects (see the diagnostics "
            "counts above, and README.md's 'If reference_count is 0' section)."
        )

    print("\n----- Acquired resistance genes -----")
    if report["gene_results"].empty:
        print("(none detected)")
    else:
        print(report["gene_results"].to_string(index=False))

    print("\n----- Point-mutation resistance loci -----")
    if report["point_results"].empty:
        print("(none flagged)")
    else:
        print(report["point_results"].to_string(index=False))

    print("\n----- Antibiotic classes potentially affected -----")
    if report["antibiotic_summary"].empty:
        print("(none)")
    else:
        print(report["antibiotic_summary"].to_string(index=False))

    for warning in report["warnings"]:
        print(f"\nNOTE: {warning}")

    print()


if __name__ == "__main__":
    main()
