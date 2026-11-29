"""
report_utils.py
----------------
Supporting module: builds a single self-contained HTML report from an
analyze_fasta() result, suitable for download and offline sharing. No
extra dependencies (no PDF/docx libraries) - just stdlib + pandas.to_html.
"""

from datetime import datetime

import config


def _table_html(df, empty_message):
    if df is None or df.empty:
        return f"<p class='empty-note'>{empty_message}</p>"
    return df.to_html(index=False, border=0, classes="data-table", na_rep="-")


def _build_ai_analysis_html(report, source_filename):
    """Builds a short, plain-language 'AI Analysis' write-up for THIS
    specific report, using only the data already present in `report`.
    Nothing here is hardcoded or shared between reports - a different
    FASTA file produces different text.
    """

    gene_df = report.get("gene_results")
    point_df = report.get("point_results")
    summary_df = report.get("antibiotic_summary")

    gene_count = report.get(
        "gene_match_count",
        len(gene_df) if gene_df is not None else 0
    )
    point_count = report.get(
        "point_match_count",
        len(point_df) if point_df is not None else 0
    )

    affected_classes = []
    if summary_df is not None and not summary_df.empty:
        class_col = None
        for candidate in ("antibiotic_class", "class", "Antibiotic class"):
            if candidate in summary_df.columns:
                class_col = candidate
                break
        if class_col is not None:
            affected_classes = (
                summary_df[class_col].dropna().astype(str).unique().tolist()
            )

    line1 = (
        f"This genome (<strong>{source_filename}</strong>) contains "
        f"<strong>{report['genome_length']:,} bp</strong> across "
        f"<strong>{report['sequence_count']} sequence(s)</strong>, screened "
        f"against <strong>{report['reference_count']:,} reference markers</strong>."
    )

    if gene_count or point_count:
        parts = []
        if gene_count:
            parts.append(f"<strong>{gene_count} candidate resistance gene(s)</strong>")
        if point_count:
            parts.append(f"<strong>{point_count} point-mutation locus/loci</strong>")
        line2 = (
            "We found " + " and ".join(parts) +
            " that are known, from prior studies, to be linked to "
            "antibiotic resistance."
        )
    else:
        line2 = (
            "No known resistance genes or resistance-linked mutations "
            "were detected against the reference database used."
        )

    if affected_classes:
        classes_text = ", ".join(sorted(affected_classes))
        line3 = (
            f"These matches are associated with the following antibiotic "
            f"class(es): <strong>{classes_text}</strong>."
        )
    else:
        line3 = (
            "No antibiotic classes were flagged as potentially affected "
            "by this analysis."
        )

    line4 = (
        "Finding a marker means the bacteria <em>could</em> be resistant; "
        "it is not proof of real-world resistance. Always confirm with a "
        "laboratory antibiotic-susceptibility test before any treatment "
        "decision."
    )

    paragraphs = "".join(f"<p>{line}</p>" for line in (line1, line2, line3, line4))

    return f"<div class='ai-analysis-box'>{paragraphs}</div>"


def build_html_report(report, source_filename):
    """Return a complete HTML document (as a string) summarizing a
    ResistScan analysis result produced by amr_engine.analyze_fasta().
    """
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    gene_df = report.get("gene_results")
    point_df = report.get("point_results")
    summary_df = report.get("antibiotic_summary")
    warnings = report.get("warnings") or []

    warnings_html = ""
    if warnings:
        items = "".join(f"<li>{w}</li>" for w in warnings)
        warnings_html = f"<div class='warning-box'><strong>Notes:</strong><ul>{items}</ul></div>"

    ai_analysis_html = _build_ai_analysis_html(report, source_filename)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ResistScan Report - {source_filename}</title>
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; margin: 32px; color: #1a1f29; background: #ffffff; }}
  h1 {{ color: #0b1727; margin-bottom: 4px; }}
  h2 {{ color: #10263a; border-bottom: 2px solid #20364b; padding-bottom: 4px; margin-top: 36px; }}
  table.data-table {{ border-collapse: collapse; width: 100%; margin: 12px 0 24px 0; font-size: 12.5px; }}
  table.data-table th, table.data-table td {{ border: 1px solid #cfd8e3; padding: 6px 8px; text-align: left; }}
  table.data-table th {{ background: #10263a; color: #ffffff; }}
  table.data-table tr:nth-child(even) {{ background: #f4f7fb; }}
  .meta {{ color: #444c59; font-size: 13.5px; margin-bottom: 8px; line-height: 1.5; }}
  .empty-note {{ color: #667; font-style: italic; }}
  .warning-box {{ background: #fff8e1; border: 1px solid #f1d48a; padding: 10px 14px; border-radius: 6px; font-size: 13px; margin: 16px 0; }}
  .ai-analysis-box {{ background: #eef3fb; border: 1px solid #20364b; padding: 14px 18px; border-radius: 8px; font-size: 13.5px; margin: 16px 0 24px 0; line-height: 1.6; }}
  .ai-analysis-box p {{ margin: 6px 0; }}
  .disclaimer {{ background: #fff3cd; border: 1px solid #ffeeba; padding: 16px; border-radius: 8px; font-size: 13px; margin-top: 36px; line-height: 1.5; }}
  .footer {{ color: #889; font-size: 11.5px; margin-top: 24px; }}
</style>
</head>
<body>

<h1>ResistScan - AMR Analysis Report</h1>
<div class="meta">
  File analyzed: <strong>{source_filename}</strong><br>
  Generated: {generated}<br>
  Genome length: {report['genome_length']:,} bp across {report['sequence_count']} sequence(s)<br>
  Reference sequences loaded: {report['reference_count']:,} &nbsp;|&nbsp;
  Metadata entries loaded: {report['metadata_count']:,}
</div>
{warnings_html}

<h2>Antibiotic classes potentially affected</h2>
{_table_html(summary_df, "No antibiotic classes were flagged by this analysis.")}

<h2>Candidate acquired resistance genes</h2>
{_table_html(gene_df, "No candidate acquired resistance genes were detected.")}

<h2>Point-mutation resistance loci screened</h2>
{_table_html(point_df, "No point-mutation loci from the reference catalog produced a reportable match.")}

<h2>AI Analysis</h2>
{ai_analysis_html}

<div class="disclaimer"><strong>Important:</strong> {config.DISCLAIMER_TEXT}</div>
<div class="footer">Generated by ResistScan (research prototype) &middot; NCBI Reference Gene Catalog</div>

</body>
</html>
"""
    return html
