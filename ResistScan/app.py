
import tempfile
from pathlib import Path

import plotly.express as px
import streamlit as st

import config
from amr_engine import analyze_fasta
from report_utils import build_html_report


# ---------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------

st.set_page_config(
    page_title=f"{config.APP_TITLE} | AMR Intelligence",
    page_icon="🧬",
    layout="wide",
)


# ---------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------

st.markdown("""
<style>
.stApp {
    background: #08111f;
    color: #e8eef7;
}

.block-container {
    padding-top: 2rem;
    max-width: 1300px;
}

h1, h2, h3 {
    color: #f2f6fc;
}

.hero {
    padding: 28px;
    border: 1px solid #20364b;
    border-radius: 16px;
    background: linear-gradient(120deg, #10263a, #0b1727);
    margin-bottom: 24px;
}

.hero p, .small-note {
    color: #a9bdcf;
}

.small-note {
    font-size: 13px;
}

.section-note {
    color: #a9bdcf;
    font-size: 13.5px;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# Hero section
# ---------------------------------------------------------------------

st.markdown(f"""
<div class="hero">
    <h1>🧬 {config.APP_TITLE}</h1>
    <p>{config.APP_TAGLINE}</p>
    <p class="small-note">
        Research prototype &middot; NCBI Reference Gene Catalog
    </p>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------

with st.sidebar:
    st.title("RESISTSCAN")
    st.caption("AMR intelligence platform")

    st.divider()

    st.markdown("**Analysis workflow**")

    st.write("1. Upload a genome FASTA")
    st.write("2. Scan against the NCBI reference catalog")
    st.write("3. Review acquired-gene matches")
    st.write("4. Review point-mutation loci")
    st.write("5. Check antibiotics potentially affected")
    st.write("6. Download the report")

    st.divider()

    st.caption(
        "Matching is exact + near-exact (ungapped identity), "
        "not a full aligner. See the Methodology note "
        "at the bottom of the page."
    )

    st.caption("Research prototype - not for clinical use.")


# ---------------------------------------------------------------------
# Genome upload
# ---------------------------------------------------------------------

st.subheader("Genome analysis")

uploaded_file = st.file_uploader(
    "Upload a genomic FASTA file",
    type=["fasta", "fa", "fna", "fas"],
)

if uploaded_file is not None:

    st.success(f"File selected: {uploaded_file.name}")

    if st.button(
        "Run AMR analysis",
        type="primary",
        width="stretch",
    ):

        temp_path = None

        try:
            with st.spinner(
                "Scanning genome against the NCBI reference catalog... "
                "This can take a little while for larger genomes."
            ):

                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=".fasta",
                ) as tmp:

                    tmp.write(uploaded_file.getvalue())
                    temp_path = tmp.name

                report = analyze_fasta(temp_path)

                st.session_state["resistscan_report"] = report
                st.session_state["resistscan_filename"] = (
                    uploaded_file.name
                )

        except FileNotFoundError as exc:

            st.error(
                f"Reference data not found: {exc}\n\n"
                "Make sure your downloaded NCBI dataset files are at "
                "data/reference_db/ncbi_dataset/data/ "
                "(nucleotide.fna and data_report.jsonl)."
            )

        except ValueError as exc:

            st.error(f"Could not analyze this file: {exc}")

        except Exception as exc:

            st.error(f"Analysis failed: {exc}")

        finally:

            if temp_path and Path(temp_path).exists():
                Path(temp_path).unlink()


# ---------------------------------------------------------------------
# Retrieve saved analysis
# ---------------------------------------------------------------------

report = st.session_state.get("resistscan_report")

source_filename = st.session_state.get(
    "resistscan_filename",
    "uploaded_genome.fasta",
)


# ---------------------------------------------------------------------
# Display results
# ---------------------------------------------------------------------

if report:

    for warning in report.get("warnings", []):
        st.warning(warning)

    st.divider()

    st.subheader("Analysis overview")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "Genome bases",
        f'{report["genome_length"]:,}',
    )

    c2.metric(
        "Sequences / contigs",
        f'{report["sequence_count"]:,}',
    )

    c3.metric(
        "Reference markers loaded",
        f'{report["reference_count"]:,}',
    )

    c4.metric(
        "Acquired-gene matches",
        f'{report["gene_match_count"]:,}',
    )

    c5.metric(
        "Point-mutation loci flagged",
        f'{report["point_match_count"]:,}',
    )

    gene_df = report["gene_results"]
    point_df = report["point_results"]
    summary_df = report["antibiotic_summary"]


    # -----------------------------------------------------------------
    # Antibiotics potentially affected
    # -----------------------------------------------------------------

    st.divider()

    st.subheader("Antibiotics potentially affected")

    st.markdown(
        "<p class='section-note'>"
        "Grouped by antibiotic class/subclass from markers with "
        "actual sequence evidence. Point-mutation loci that matched "
        "the wild-type (non-resistant) reference exactly are "
        "intentionally excluded here - they are evidence against "
        "that specific mutation, not for it."
        "</p>",
        unsafe_allow_html=True,
    )

    if not summary_df.empty:

        st.dataframe(
            summary_df,
            width="stretch",
            hide_index=True,
        )

        fig_summary = px.bar(
            summary_df,
            x="Antibiotic class",
            y="Marker count",
            color="Highest confidence",
            title="Antibiotic classes with candidate resistance evidence",
            template="plotly_dark",
            category_orders={
                "Highest confidence": [
                    "High",
                    "Moderate",
                    "Low",
                    "Low - possible mutation, unconfirmed",
                ]
            },
        )

        st.plotly_chart(
            fig_summary,
            width="stretch",
        )

    else:

        st.info(
            "No antibiotic classes were flagged by this analysis."
        )


    # -----------------------------------------------------------------
    # Acquired resistance genes
    # -----------------------------------------------------------------

    st.divider()

    st.subheader("Candidate acquired resistance genes")

    st.markdown(
        "<p class='section-note'>"
        "Exact and near-exact matches to known acquired AMR "
        "gene sequences. These are candidate genetic markers, "
        "not confirmed clinical antibiotic resistance."
        "</p>",
        unsafe_allow_html=True,
    )

    if not gene_df.empty:

        st.dataframe(
            gene_df,
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download acquired-gene matches (CSV)",
            data=gene_df.to_csv(index=False).encode("utf-8"),
            file_name="resistscan_acquired_genes.csv",
            mime="text/csv",
        )

    else:

        st.warning(
            "No acquired resistance genes were detected. "
            "This does not mean the organism is susceptible to "
            "antibiotics - it means no reference gene in this "
            "catalog matched this genome above the identity threshold."
        )


    # -----------------------------------------------------------------
    # Point-mutation loci
    # -----------------------------------------------------------------

    st.divider()

    st.subheader("Point-mutation resistance loci screened")

    st.markdown(
        "<p class='section-note'>"
        "These rows compare the genome against curated "
        "<strong>wild-type</strong> reference sequences at known "
        "resistance-associated loci (e.g. gyrA, parC). "
        "An exact match means no divergence was found - this is "
        "<strong>not</strong> a resistance signal. A divergent match "
        "means the sequence differs from the wild-type reference "
        "at that locus, which may include the catalogued mutation, "
        "but the exact nucleotide change is not confirmed."
        "</p>",
        unsafe_allow_html=True,
    )

    if not point_df.empty:

        st.dataframe(
            point_df,
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download point-mutation loci (CSV)",
            data=point_df.to_csv(index=False).encode("utf-8"),
            file_name="resistscan_point_mutation_loci.csv",
            mime="text/csv",
        )

    else:

        st.info(
            "No point-mutation loci from the reference catalog "
            "produced a reportable match (locus absent, or too "
            "divergent to compare reliably)."
        )


    # -----------------------------------------------------------------
    # Downloadable report
    # -----------------------------------------------------------------

    st.divider()

    st.subheader("Full report")

    html_report = build_html_report(
        report,
        source_filename,
    )

    st.download_button(
        "Download full analysis report (HTML)",
        data=html_report.encode("utf-8"),
        file_name="resistscan_report.html",
        mime="text/html",
        type="primary",
    )


    # -----------------------------------------------------------------
    # Diagnostics
    # -----------------------------------------------------------------

    with st.expander("Diagnostics (data loading details)"):

        st.caption(
            "If gene/reference counts look unexpectedly low, "
            "these counts show where records were filtered out, "
            "which helps diagnose a mismatch between this engine's "
            "expected NCBI data_report.jsonl field names and your "
            "actual file."
        )

        st.json(report["diagnostics"])

        st.write(
            f'Metadata entries loaded: {report["metadata_count"]:,}'
        )


    # -----------------------------------------------------------------
    # Scientific disclaimer
    # -----------------------------------------------------------------

    st.divider()

    st.caption(
        "Research-use prototype. Matching is exact + near-exact "
        "ungapped identity against the NCBI Reference Gene Catalog; "
        "it does not implement full gapped alignment, gene expression "
        "analysis, or phenotypic antimicrobial susceptibility testing. "
        "Clinical decisions require validated laboratory testing."
    )


# ---------------------------------------------------------------------
# Initial screen
# ---------------------------------------------------------------------

else:

    st.markdown("### Ready to scan")

    st.write(
        "Upload a genome FASTA file and select "
        "**Run AMR analysis**."
    )

    st.caption(
        "The engine checks exact and near-exact matches against "
        "the downloaded NCBI nucleotide reference sequences, "
        "and separately screens known point-mutation loci "
        "for divergence from their wild-type reference."
    )

    with st.expander("Methodology note"):

        st.markdown(
            "ResistScan anchors each reference marker sequence "
            "into the uploaded genome using short exact seed k-mers, "
            "then scores the candidate position by base-by-base "
            "(ungapped) identity. This finds exact matches and "
            "simple substitution-only variants efficiently without "
            "requiring an external aligner binary such as BLAST. "
            "It will under-detect reference sequences that differ "
            "from the genome by insertions or deletions rather than "
            "substitutions, and reports at most one genomic location "
            "per reference sequence even if a gene is present in "
            "multiple copies."
        )