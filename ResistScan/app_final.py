
import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

from amr_engine import analyze_fasta
from report_utils import build_html_report


# ============================================================
# PAGE SETUP
# ============================================================

st.set_page_config(
    page_title="ResistScan",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "page" not in st.session_state:
    st.session_state.page = "Home"

if "report" not in st.session_state:
    st.session_state.report = None

if "filename" not in st.session_state:
    st.session_state.filename = None

if "selected_organism" not in st.session_state:
    st.session_state.selected_organism = "Not specified"


def navigate(page):
    st.session_state.page = page


# ============================================================
# ORGANISM OPTIONS
# ============================================================

ORGANISM_OPTIONS = {
    "Not specified": None,
    "Escherichia coli": "Escherichia",
    "Salmonella enterica": "Salmonella",
    "Klebsiella pneumoniae": "Klebsiella_pneumoniae",
    "Staphylococcus aureus": "Staphylococcus_aureus",
}


# ============================================================
# SAFE DATAFRAME CONVERSION
# ============================================================

def make_display_safe(df):
    """
    Prepare a copy of a DataFrame for Streamlit/PyArrow.

    Handles mixed Python objects such as lists, dictionaries,
    tuples, sets, and inconsistent object columns.

    The original analysis DataFrame is never modified.
    """

    if df is None:
        return pd.DataFrame()

    safe_df = df.copy()

    for column in safe_df.columns:

        if safe_df[column].dtype == "object":

            def normalize_value(value):

                if value is None:
                    return ""

                try:
                    if pd.isna(value):
                        return ""
                except (TypeError, ValueError):
                    pass

                if isinstance(value, (dict, list, tuple, set)):
                    try:
                        return json.dumps(
                            value,
                            default=str,
                            ensure_ascii=False
                        )
                    except Exception:
                        return str(value)

                if isinstance(value, (str, int, float, bool)):
                    return str(value)

                return str(value)

            safe_df[column] = (
                safe_df[column].map(normalize_value).astype("string")
            )

    return safe_df


def display_safe_dataframe(df, **kwargs):
    """
    Display a PyArrow-compatible copy of a DataFrame.
    """

    safe_df = make_display_safe(df)

    st.dataframe(
        safe_df,
        use_container_width=True,
        hide_index=True,
        **kwargs
    )


# ============================================================
# DESIGN
# ============================================================

st.markdown("""
<style>
.stApp {
    background: #071426;
    color: #F4F0E6;
}

[data-testid="stHeader"] {
    background: #071426;
}

[data-testid="stSidebar"] {
    background: #0B1B30;
    border-right: 1px solid #294766;
}

[data-testid="stSidebar"] * {
    color: #F4F0E6 !important;
}

h1, h2, h3, h4 {
    color: #F4F0E6 !important;
}

p, label {
    color: #C3D1E0;
}

.hero {
    padding: 45px;
    border-radius: 20px;
    border: 1px solid #31516F;
    background: linear-gradient(120deg, #122B48, #0C1C32);
}

.hero h1 {
    font-size: 65px;
    font-weight: 800;
}

.kicker {
    color: #72DCD5;
    letter-spacing: 3px;
    font-size: 12px;
    font-weight: bold;
}

.card {
    background: #10233B;
    border: 1px solid #2B4968;
    border-radius: 15px;
    padding: 22px;
    min-height: 145px;
}

div.stButton > button,
div.stDownloadButton > button {
    background: #176B78;
    color: white;
    border: 1px solid #4C7194;
    border-radius: 9px;
    min-height: 42px;
    font-weight: bold;
}

div.stButton > button:hover {
    background: #2867A6;
    color: white;
    border-color: #91D5FF;
}

[data-testid="stMetric"] {
    background: #10233B;
    border: 1px solid #2B4968;
    padding: 15px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    color: #F4F0E6;
}

[data-testid="stMetricLabel"] {
    color: #B9C9DC;
}

[data-testid="stFileUploader"] {
    background: #10233B;
    border: 1px dashed #547493;
    border-radius: 12px;
    padding: 12px;
}

hr {
    border-color: #294766;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# DNA ANIMATION
# ============================================================

def dna_animation():

    rungs = ""

    for i in range(15):
        rungs += (
            f'<div style="position:absolute;left:10px;'
            f'top:{i * 18}px;width:110px;height:3px;'
            f'background:#BBDDF5;border-radius:5px;"></div>'
        )

    st.markdown(f"""
    <style>
    @keyframes spinDNA {{
        from {{ transform: rotateY(0deg); }}
        to {{ transform: rotateY(360deg); }}
    }}

    .dna {{
        width:130px;
        height:270px;
        margin:auto;
        position:relative;
        transform-style:preserve-3d;
        animation:spinDNA 8s linear infinite;
    }}

    .dna-rail {{
        position:absolute;
        left:62px;
        height:270px;
        width:6px;
        border-radius:10px;
        background:linear-gradient(#8EC5FF,#F4F0E6,#72DCD5);
    }}
    </style>

    <div style="height:300px;display:flex;align-items:center;
    justify-content:center;perspective:700px;">
      <div class="dna">
        <div class="dna-rail"></div>
        {rungs}
      </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# RESULTS DISPLAY
# ============================================================

def display_results(report, filename):

    st.subheader("Genome overview")

    cols = st.columns(5)

    metrics = [
        ("Genome bases", report["genome_length"]),
        ("Sequences", report["sequence_count"]),
        ("Reference markers", report["reference_count"]),
        ("Gene matches", report["gene_match_count"]),
        ("Mutation loci", report["point_match_count"])
    ]

    for col, (label, value) in zip(cols, metrics):

        try:
            formatted_value = f"{int(value):,}"
        except (TypeError, ValueError):
            formatted_value = str(value)

        col.metric(label, formatted_value)

    genes = report["gene_results"]
    points = report["point_results"]

    summary = report["antibiotic_summary"].copy()

    # Normalize column names for display.

    summary = summary.rename(columns={
        "antibiotic_class": "Antibiotic class",
        "class": "Antibiotic class",
        "subclass": "Subclass",
        "supporting_markers": "Supporting markers",
        "highest_confidence": "Highest confidence",
        "marker_count": "Marker count"
    })

    st.divider()

    st.subheader("Antibiotic classes potentially affected")

    if not summary.empty:

        # Safe display copy prevents mixed-object PyArrow errors.
        display_safe_dataframe(summary)

        # Use numeric values for the chart without modifying
        # the original summary DataFrame.

        if {
            "Antibiotic class",
            "Marker count",
            "Highest confidence"
        }.issubset(summary.columns):

            chart_data = summary.copy()

            chart_data["Marker count"] = pd.to_numeric(
                chart_data["Marker count"],
                errors="coerce"
            )

            chart_data = chart_data.dropna(
                subset=["Marker count"]
            )

            if not chart_data.empty:

                fig = px.bar(
                    chart_data,
                    x="Antibiotic class",
                    y="Marker count",
                    color="Highest confidence",
                    template="plotly_dark"
                )

                fig.update_layout(
                    paper_bgcolor="#10233B",
                    plot_bgcolor="#10233B",
                    font_color="#F4F0E6"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

    else:

        st.info("No antibiotic classes were flagged.")

    # --------------------------------------------------------
    # GENE MATCHES
    # --------------------------------------------------------

    st.divider()

    st.subheader("Candidate resistance gene markers")

    if genes is not None and not genes.empty:

        display_safe_dataframe(genes)

        st.download_button(
            "Download gene matches CSV",
            genes.to_csv(index=False).encode("utf-8"),
            "resistscan_genes.csv",
            "text/csv"
        )

    else:

        st.info(
            "No reportable acquired gene markers found."
        )

    # --------------------------------------------------------
    # POINT MUTATIONS
    # --------------------------------------------------------

    st.divider()

    st.subheader("Point-mutation resistance loci")

    if points is not None and not points.empty:

        display_safe_dataframe(points)

        st.download_button(
            "Download mutation results CSV",
            points.to_csv(index=False).encode("utf-8"),
            "resistscan_mutations.csv",
            "text/csv"
        )

    else:

        st.info(
            "No reportable point-mutation loci found."
        )

    # --------------------------------------------------------
    # REPORT DOWNLOAD
    # --------------------------------------------------------

    st.divider()

    st.subheader("Download full report")

    html = build_html_report(
        report,
        filename
    )

    st.download_button(
        "Download HTML report",
        html.encode("utf-8"),
        "resistscan_report.html",
        "text/html"
    )

    # --------------------------------------------------------
    # DIAGNOSTICS
    # --------------------------------------------------------

    with st.expander("Technical diagnostics"):

        diagnostics = report.get("diagnostics", {})

        try:
            st.json(diagnostics)
        except Exception:
            st.text(str(diagnostics))

    # --------------------------------------------------------
    # WARNINGS
    # --------------------------------------------------------

    if report.get("warnings"):

        with st.expander("Important interpretation notes"):

            for warning in report["warnings"]:
                st.warning(str(warning))


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🧬 RESISTSCAN")

    st.caption("GENOMIC ANALYSIS PLATFORM")

    st.divider()

    st.markdown("### NAVIGATION")

    st.button(
        "⌂  Home",
        use_container_width=True,
        on_click=navigate,
        args=("Home",)
    )

    st.button(
        "⌕  Analysis",
        use_container_width=True,
        on_click=navigate,
        args=("Analysis",)
    )

    st.button(
        "▤  Results",
        use_container_width=True,
        on_click=navigate,
        args=("Results",)
    )

    st.button(
        "ⓘ  About",
        use_container_width=True,
        on_click=navigate,
        args=("About",)
    )

    st.divider()

    st.markdown("### ENGINE STATUS")

    st.success("Interface ready")

    if st.session_state.report is not None:

        st.info("Analysis available")

    else:

        st.caption("No analysis loaded")

    st.divider()

    st.caption("ENGINE")

    st.write("NCBI AMRFinderPlus")

    st.caption(
        "Research prototype — not for clinical use."
    )


# ============================================================
# HOME PAGE
# ============================================================

if st.session_state.page == "Home":

    left, right = st.columns([1.5, 0.8])

    with left:

        st.markdown("""
        <div class="hero">
            <div class="kicker">GENOMIC ANALYSIS PLATFORM</div>
            <h1>ResistScan</h1>
            <p>
            Analyze bacterial genome sequences and identify
            candidate antimicrobial resistance markers using
            NCBI AMRFinderPlus.
            </p>
            <br>
            NCBI AMRFinderPlus &nbsp; | &nbsp;
            FASTA Analysis &nbsp; | &nbsp;
            Research Prototype
        </div>
        """, unsafe_allow_html=True)

    with right:

        dna_animation()

    st.markdown(
        '<div class="kicker">01 / OVERVIEW</div>',
        unsafe_allow_html=True
    )

    st.title("Genomic analysis, made clearer")

    st.write(
        "Upload a FASTA file, select the organism, "
        "scan for candidate markers and review the results."
    )

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("""
        <div class="card">
        <h2>01</h2>
        <h3>Genome screening</h3>
        <p>Upload a bacterial genome in FASTA format.</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:

        st.markdown("""
        <div class="card">
        <h2>02</h2>
        <h3>Marker results</h3>
        <p>Review candidate resistance genes and mutation loci.</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:

        st.markdown("""
        <div class="card">
        <h2>03</h2>
        <h3>Reports</h3>
        <p>Explore results and download analysis reports.</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.subheader("Start a new analysis")

    st.button(
        "Open genome analysis →",
        use_container_width=True,
        on_click=navigate,
        args=("Analysis",)
    )


# ============================================================
# ANALYSIS PAGE
# ============================================================

elif st.session_state.page == "Analysis":

    st.markdown(
        '<div class="kicker">01 / INPUT</div>',
        unsafe_allow_html=True
    )

    st.title("Genome analysis")

    st.write(
        "Select the organism and upload its genome FASTA file."
    )

    selected_organism = st.selectbox(
        "Select organism",
        options=list(ORGANISM_OPTIONS.keys()),
        index=list(ORGANISM_OPTIONS.keys()).index(
            st.session_state.selected_organism
        ),
        key="organism_selector",
        help=(
            "Choose the organism that matches your uploaded genome. "
            "Selecting an incorrect organism can affect "
            "organism-specific AMRFinderPlus screening."
        )
    )

    st.session_state.selected_organism = selected_organism

    organism_value = ORGANISM_OPTIONS[selected_organism]

    if organism_value is None:

        st.info(
            "Organism not specified. Organism-dependent "
            "point-mutation screening may be limited."
        )

    else:

        st.success(
            f"Selected organism: {selected_organism}"
        )

    uploaded = st.file_uploader(
        "Choose FASTA file",
        type=["fasta", "fa", "fna", "fas"],
        help="Upload a bacterial genome sequence in FASTA format."
    )

    if uploaded is not None:

        st.success(
            f"Selected file: {uploaded.name}"
        )

        st.caption(
            f"File size: "
            f"{len(uploaded.getvalue()) / (1024 * 1024):.2f} MB"
        )

        if st.button(
            "Run AMR analysis",
            type="primary",
            use_container_width=True
        ):

            temp_path = None

            progress = st.progress(0)

            try:

                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=".fasta"
                ) as temp:

                    temp.write(uploaded.getvalue())

                    temp_path = temp.name

                progress.progress(20)

                with st.spinner(
                    "Running NCBI AMRFinderPlus genome analysis..."
                ):

                    result = analyze_fasta(
                        temp_path,
                        organism=organism_value
                    )

                progress.progress(100)

                st.session_state.report = result

                st.session_state.filename = uploaded.name

                st.success(
                    "Analysis completed successfully."
                )

                st.button(
                    "View results →",
                    on_click=navigate,
                    args=("Results",)
                )

            except Exception as error:

                st.error(
                    f"Analysis failed: {error}"
                )

                with st.expander("Technical error details"):

                    st.exception(error)

            finally:

                progress.empty()

                if temp_path and Path(temp_path).exists():

                    Path(temp_path).unlink()

    else:

        st.info(
            "Select a FASTA file to begin."
        )

    with st.expander("Methodology"):

        st.write(
            "ResistScan uses NCBI AMRFinderPlus to identify "
            "known antimicrobial resistance genes and, when "
            "an organism is specified, applicable resistance "
            "point mutations. Results depend on the selected "
            "organism, database version and input sequence quality."
        )


# ============================================================
# RESULTS PAGE
# ============================================================

elif st.session_state.page == "Results":

    st.markdown(
        '<div class="kicker">02 / RESULTS</div>',
        unsafe_allow_html=True
    )

    st.title("Analysis results")

    if st.session_state.report is not None:

        st.caption(
            f"Input file: {st.session_state.filename}"
        )

        display_results(
            st.session_state.report,
            st.session_state.filename or "genome.fasta"
        )

    else:

        st.info(
            "No analysis available. Upload a FASTA file first."
        )

        st.button(
            "Go to Analysis →",
            on_click=navigate,
            args=("Analysis",)
        )


# ============================================================
# ABOUT PAGE
# ============================================================

elif st.session_state.page == "About":

    st.markdown(
        '<div class="kicker">03 / PROJECT</div>',
        unsafe_allow_html=True
    )

    st.title("About ResistScan")

    st.write(
        "ResistScan is a research prototype that screens "
        "bacterial genomic FASTA sequences using NCBI AMRFinderPlus."
    )

    st.subheader("Main features")

    st.markdown("""
    - Organism selection before analysis.
    - Candidate acquired resistance gene detection.
    - Organism-dependent point-mutation screening.
    - Antibiotic class associations.
    - CSV downloads.
    - HTML analysis reports.
    - Technical diagnostics.
    """)

    st.warning(
        "ResistScan is not a clinical diagnostic tool. "
        "Detection of a genetic marker does not establish "
        "phenotypic antibiotic resistance or predict treatment "
        "outcome. Results require appropriate laboratory validation."
    )


# ============================================================
# FOOTER
# ============================================================

st.markdown("""
<hr>
<div style="text-align:center;color:#91A8BF;padding:20px">
RESISTSCAN · NCBI AMRFinderPlus · Research prototype only
</div>
""", unsafe_allow_html=True)
