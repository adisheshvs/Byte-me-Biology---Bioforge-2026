
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

from amr_engine import analyze_fasta
from report_utils import build_html_report


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="ResistScan | Genomic Intelligence",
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
# FUTURISTIC LIGHT THEME
# ============================================================

st.markdown("""
<style>

/* GLOBAL */

.stApp {
    background:
        radial-gradient(circle at 85% 5%, #e3f8ff 0%, transparent 25%),
        linear-gradient(135deg, #f8fcff 0%, #eef7ff 55%, #f8fbff 100%);
    color: #10284b;
}

[data-testid="stHeader"] {
    background: rgba(248,252,255,0.92);
}

[data-testid="stMain"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

/* TYPOGRAPHY */

h1, h2, h3, h4 {
    color: #10284b !important;
    font-weight: 750 !important;
}

p, label, .stMarkdown {
    color: #405b7d;
}

[data-testid="stCaptionContainer"] {
    color: #64809f;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #ffffff 0%, #f0f8ff 100%);
    border-right: 1px solid #d8e9f7;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] * {
    color: #17365f;
}

[data-testid="stSidebar"] hr {
    border-color: #d5e6f5;
}

/* BRAND */

.brand-logo {
    font-size: 30px;
    font-weight: 900;
    letter-spacing: -1.5px;
    color: #10284b;
}

.brand-logo span {
    color: #05a9b5;
}

.brand-subtitle {
    font-size: 11px;
    color: #6c86a5;
    letter-spacing: 2px;
    font-weight: 700;
    margin-top: -5px;
}

/* PAGE HEADER */

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4px 4px 20px 4px;
    border-bottom: 1px solid #dceaf6;
    margin-bottom: 20px;
}

.topbar-title {
    font-size: 23px;
    font-weight: 800;
    color: #10284b;
}

.prototype-tag {
    padding: 8px 15px;
    border: 1px solid #8ad9df;
    border-radius: 30px;
    color: #087d91;
    font-size: 12px;
    font-weight: 700;
    background: #f0ffff;
}

/* HERO */

.hero {
    position: relative;
    overflow: hidden;
    padding: 42px;
    border-radius: 24px;
    border: 1px solid #cce9f8;
    background:
        radial-gradient(circle at 85% 45%, #a8edfa 0%, transparent 30%),
        linear-gradient(115deg, #ffffff 0%, #e9f7ff 55%, #c9f2f7 100%);
    box-shadow: 0 12px 35px rgba(40, 112, 165, 0.09);
    min-height: 270px;
}

.hero::after {
    content: "🧬";
    position: absolute;
    right: 7%;
    top: 12%;
    font-size: 145px;
    opacity: 0.13;
    transform: rotate(-18deg);
}

.hero-kicker {
    color: #0798aa;
    font-size: 11px;
    letter-spacing: 3px;
    font-weight: 800;
    margin-bottom: 15px;
}

.hero h1 {
    font-size: clamp(40px, 5vw, 65px) !important;
    line-height: 1.05;
    margin: 0;
    letter-spacing: -2px;
}

.hero h1 span {
    color: #08a9a6;
}

.hero-description {
    max-width: 540px;
    font-size: 16px;
    line-height: 1.7;
    color: #405d80;
    margin-top: 15px;
}

.hero-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 23px;
}

.hero-pill {
    padding: 9px 15px;
    border-radius: 30px;
    background: rgba(255,255,255,0.8);
    border: 1px solid #d5edf5;
    color: #17627c;
    font-size: 12px;
    font-weight: 700;
}

/* SECTION LABELS */

.section-kicker {
    color: #079cab;
    letter-spacing: 2.5px;
    font-size: 11px;
    font-weight: 800;
    margin-bottom: 5px;
}

/* FEATURE CARDS */

.feature-card {
    background: rgba(255,255,255,0.92);
    border: 1px solid #d6e9f8;
    border-radius: 18px;
    padding: 23px;
    min-height: 165px;
    box-shadow: 0 7px 22px rgba(35, 95, 145, 0.06);
}

.feature-icon {
    font-size: 29px;
    margin-bottom: 13px;
}

.feature-title {
    color: #10284b;
    font-weight: 800;
    font-size: 17px;
    margin-bottom: 8px;
}

.feature-text {
    color: #5c7695;
    font-size: 13px;
    line-height: 1.6;
}

/* INFORMATION CARDS */

.info-card {
    background: #ffffff;
    border: 1px solid #dceaf6;
    border-radius: 17px;
    padding: 22px;
    box-shadow: 0 6px 20px rgba(35, 95, 145, 0.05);
}

/* METRICS */

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #ffffff, #edf8ff);
    border: 1px solid #d7eaf8;
    border-radius: 16px;
    padding: 18px;
    box-shadow: 0 5px 18px rgba(35, 95, 145, 0.05);
}

[data-testid="stMetricLabel"] {
    color: #577392 !important;
    font-weight: 650;
}

[data-testid="stMetricValue"] {
    color: #10284b !important;
    font-weight: 800;
}

/* BUTTONS */

div.stButton > button {
    background: linear-gradient(100deg, #069eae, #08b8ae);
    color: white;
    border: 1px solid #08aeb5;
    border-radius: 11px;
    min-height: 44px;
    font-weight: 750;
    transition: 0.2s ease;
}

div.stButton > button:hover {
    background: linear-gradient(100deg, #087d99, #079c9c);
    color: white;
    border-color: #087d99;
    box-shadow: 0 5px 16px rgba(8, 165, 180, 0.2);
}

div.stDownloadButton > button {
    background: #ffffff;
    color: #087f93;
    border: 1px solid #a6dce7;
    border-radius: 10px;
    min-height: 42px;
    font-weight: 700;
}

div.stDownloadButton > button:hover {
    background: #e9fbff;
    color: #087f93;
    border-color: #0ba8b5;
}

/* INPUTS */

[data-testid="stFileUploader"] {
    background: #ffffff;
    border: 2px dashed #9bd6e6;
    border-radius: 17px;
    padding: 15px;
}

[data-testid="stSelectbox"] > div > div {
    background: #ffffff;
    border-radius: 10px;
}

.stTextInput input {
    background: white;
    border-radius: 10px;
}

/* TABLES */

[data-testid="stDataFrame"] {
    background: white;
    border: 1px solid #d9eaf6;
    border-radius: 12px;
    overflow: hidden;
}

/* STATUS */

.status-card {
    background: #e9fbf8;
    border: 1px solid #bcebe1;
    border-radius: 12px;
    padding: 12px;
    color: #087c6e;
    font-size: 13px;
    font-weight: 750;
}

.status-dot {
    color: #0dbb81;
    font-size: 15px;
}

/* UPLOAD PANEL */

.upload-panel {
    background: #ffffff;
    border: 1px solid #d6e9f8;
    border-radius: 18px;
    padding: 22px;
}

/* REPORT EXPLANATION */

.explain-panel {
    background: linear-gradient(120deg, #ffffff, #eafaff);
    border: 1px solid #ccecf1;
    border-left: 5px solid #0ba8b5;
    border-radius: 14px;
    padding: 20px 23px;
    margin-bottom: 20px;
}

.explain-panel h3 {
    margin-top: 0;
    color: #087f93 !important;
}

/* FOOTER */

.footer {
    border-top: 1px solid #d7e8f5;
    padding: 24px 5px;
    margin-top: 40px;
    text-align: center;
    color: #7690aa;
    font-size: 12px;
}

/* PROGRESS */

.stProgress > div > div > div > div {
    background: linear-gradient(90deg, #08a9c0, #12c7ad);
}

/* ALERTS */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* MOBILE */

@media (max-width: 768px) {
    .hero {
        padding: 25px;
    }

    .hero h1 {
        font-size: 40px !important;
    }

    .topbar-title {
        font-size: 17px;
    }

    .hero::after {
        font-size: 80px;
    }
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# COMMON COMPONENTS
# ============================================================

def page_header(title):

    st.markdown(f"""
    <div class="topbar">
        <div class="topbar-title">{title}</div>
        <div class="prototype-tag">⚗ RESEARCH PROTOTYPE</div>
    </div>
    """, unsafe_allow_html=True)


def section_label(text):

    st.markdown(
        f'<div class="section-kicker">{text}</div>',
        unsafe_allow_html=True
    )


def safe_display_dataframe(dataframe):

    df = dataframe.copy()

    columns = []
    seen = {}

    for column in df.columns:

        name = str(column)

        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0

        columns.append(name)

    df.columns = columns

    safe_data = {}

    for column in df.columns:

        values = []

        for value in df[column]:

            if value is None:
                values.append("")
                continue

            try:
                missing = pd.isna(value)

                if isinstance(missing, bool) and missing:
                    values.append("")
                    continue

            except (TypeError, ValueError):
                pass

            values.append(str(value))

        safe_data[column] = values

    return pd.DataFrame(safe_data, dtype="object")


def page_footer():

    st.markdown("""
    <div class="footer">
        <b>RESISTSCAN</b> &nbsp;·&nbsp;
        NCBI AMRFinderPlus &nbsp;·&nbsp;
        Genomic Intelligence Platform
        <br><br>
        Research prototype only. Not intended for clinical diagnosis.
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("""
    <div style="padding:8px 4px 20px 4px">
        <div class="brand-logo">🧬 RESIST<span>SCAN</span></div>
        <div class="brand-subtitle">GENOMIC ANALYSIS PLATFORM</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("### NAVIGATION")

    navigation = [
        ("⌂  Home", "Home"),
        ("⌕  Analysis", "Analysis"),
        ("▥  Results", "Results"),
        ("ⓘ  About", "About")
    ]

    for label, page in navigation:

        if st.button(
            label,
            key=f"nav_{page}",
            use_container_width=True
        ):
            navigate(page)
            st.rerun()

    st.divider()

    st.markdown("### ENGINE STATUS")

    st.markdown("""
    <div class="status-card">
        <span class="status-dot">●</span>
        &nbsp; Interface Ready
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.report is not None:
        st.success("Analysis available")
    else:
        st.caption("No analysis loaded")

    st.divider()

    st.caption("ENGINE")
    st.markdown("**NCBI AMRFinderPlus**")

    st.caption("Research prototype — not for clinical use.")


# ============================================================
# HOME PAGE
# ============================================================

if st.session_state.page == "Home":

    page_header("Genomic Intelligence Dashboard")

    # HERO SECTION

    st.markdown("""
    <div class="hero">

        <div class="hero-kicker">
            GENOMIC ANALYSIS PLATFORM
        </div>

        <h1>RESIST<span>SCAN</span></h1>

        <div class="hero-description">
            Analyze bacterial genome sequences and identify
            candidate antimicrobial resistance markers using
            NCBI AMRFinderPlus.
        </div>

        <div class="hero-pills">
            <div class="hero-pill">🧬 AMR Detection</div>
            <div class="hero-pill">▤ FASTA Analysis</div>
            <div class="hero-pill">⚙ Organism Specific Screening</div>
        </div>

    </div>
    """, unsafe_allow_html=True)

    st.write("")

    # FEATURE CARDS

    section_label("PLATFORM CAPABILITIES")
    st.subheader("Your genomic analysis workspace")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">🧬</div>
            <div class="feature-title">Genome Screening</div>
            <div class="feature-text">
                Upload bacterial genomic sequences
                in FASTA format for analysis.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">🔬</div>
            <div class="feature-title">Candidate AMR Markers</div>
            <div class="feature-text">
                Identify resistance-associated genes
                and applicable point-mutation markers.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">Research Reports</div>
            <div class="feature-text">
                Explore genomic findings and download
                structured analysis reports.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    # WORKFLOW

    section_label("ANALYSIS WORKFLOW")
    st.subheader("From genome to insights")

    w1, w2, w3 = st.columns(3)

    with w1:
        st.markdown("""
        <div class="info-card">
            <h3>01 · Upload</h3>
            <p>Choose your bacterial FASTA genome file.</p>
        </div>
        """, unsafe_allow_html=True)

    with w2:
        st.markdown("""
        <div class="info-card">
            <h3>02 · Analyze</h3>
            <p>Screen the genome using NCBI AMRFinderPlus.</p>
        </div>
        """, unsafe_allow_html=True)

    with w3:
        st.markdown("""
        <div class="info-card">
            <h3>03 · Explore</h3>
            <p>Review candidate markers and download reports.</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown("""
    <div class="explain-panel">
        <h3>Research-focused genomic screening</h3>
        ResistScan is designed to make antimicrobial resistance
        marker screening easier to explore and understand.
        Its findings are genetic evidence and must not be treated
        as clinical antibiotic susceptibility results.
    </div>
    """, unsafe_allow_html=True)

    st.button(
        "Start Genome Analysis →",
        use_container_width=True,
        on_click=navigate,
        args=("Analysis",)
    )

    page_footer()


# ============================================================
# ANALYSIS PAGE
# ============================================================

elif st.session_state.page == "Analysis":

    page_header("Genome Analysis Workspace")

    section_label("01 / INPUT")

    st.title("Analyze a bacterial genome")

    st.write(
        "Select the organism and upload its corresponding "
        "genomic FASTA sequence."
    )

    st.markdown("""
    <div class="info-card">
        <h3>🧬 Genome screening</h3>
        <p>
        Submit a FASTA file to screen for known antimicrobial
        resistance genes and applicable point mutations.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    # ORGANISM SELECTION

    st.subheader("01. Select organism")

    organism_names = list(ORGANISM_OPTIONS.keys())

    if st.session_state.selected_organism not in organism_names:
        st.session_state.selected_organism = "Not specified"

    selected_organism = st.selectbox(
        "Organism",
        options=organism_names,
        index=organism_names.index(
            st.session_state.selected_organism
        ),
        key="organism_selector",
        help=(
            "Select the organism matching your genome. "
            "The selected organism is passed to AMRFinderPlus."
        )
    )

    st.session_state.selected_organism = selected_organism

    organism_value = ORGANISM_OPTIONS[selected_organism]

    if organism_value is None:
        st.info(
            "No organism specified. Organism-dependent "
            "point-mutation screening may be limited."
        )
    else:
        st.success(f"Selected organism: {selected_organism}")

    st.divider()

    # FASTA UPLOAD

    st.subheader("02. Upload genome FASTA")

    uploaded = st.file_uploader(
        "Choose your FASTA file",
        type=["fasta", "fa", "fna", "fas"],
        help="Supported extensions: FASTA, FA, FNA and FAS."
    )

    if uploaded is not None:

        st.success(f"File selected: {uploaded.name}")

        file_size = len(uploaded.getvalue()) / (1024 * 1024)

        st.caption(f"File size: {file_size:.2f} MB")

        st.divider()

        st.subheader("03. Run genomic analysis")

        if st.button(
            "🚀  Run AMR Analysis",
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
                    "Running NCBI AMRFinderPlus genomic screening..."
                ):

                    result = analyze_fasta(
                        temp_path,
                        organism=organism_value
                    )

                progress.progress(100)

                st.session_state.report = result
                st.session_state.filename = uploaded.name

                st.success("Genome analysis completed.")

                st.info(
                    "Your analysis is ready. Open the Results page "
                    "to explore the findings."
                )

                if st.button(
                    "View Analysis Results →",
                    use_container_width=True
                ):
                    navigate("Results")
                    st.rerun()

            except Exception as error:

                st.error(f"Analysis failed: {error}")

                with st.expander("Technical error details"):
                    st.exception(error)

            finally:

                progress.empty()

                if temp_path and Path(temp_path).exists():
                    Path(temp_path).unlink()

    else:
        st.info("Upload a FASTA file to begin genome analysis.")

    st.divider()

    with st.expander("Methodology and technical details"):

        st.write(
            "ResistScan uses NCBI AMRFinderPlus to identify "
            "known antimicrobial resistance genes and, when "
            "an organism is specified, applicable resistance "
            "point mutations. Results depend on the selected "
            "organism, database version and input sequence quality."
        )

    page_footer()


# ============================================================
# RESULTS PAGE
# ============================================================

elif st.session_state.page == "Results":

    page_header("Genomic Analysis Results")

    section_label("02 / RESULTS")

    st.title("Analysis overview")

    if st.session_state.report is not None:

        report = st.session_state.report

        st.caption(
            f"Input file: {st.session_state.filename}"
        )

        # REPORT EXPLANATION

        st.markdown("""
        <div class="explain-panel">

            <h3>📖 Understanding Your Report</h3>

            This report summarizes the results of scanning your
            uploaded bacterial genome for known antimicrobial
            resistance markers.

            <ul>
                <li>
                    <b>Gene matches:</b> Resistance-associated genes
                    identified in the genome.
                </li>
                <li>
                    <b>Mutation loci:</b> Genetic changes associated
                    with resistance.
                </li>
                <li>
                    <b>Antibiotic classes:</b> Antibiotic groups
                    linked to the detected markers.
                </li>
            </ul>

            These findings are genetic clues, not confirmation
            that an antibiotic will or will not work. Laboratory
            testing is required for clinical decisions.

        </div>
        """, unsafe_allow_html=True)

        # GENOME METRICS

        section_label("GENOME STATISTICS")
        st.subheader("Genome overview")

        metrics = [
            ("Genome bases", report["genome_length"]),
            ("Sequences", report["sequence_count"]),
            ("Reference markers", report["reference_count"]),
            ("Gene matches", report["gene_match_count"]),
            ("Mutation loci", report["point_match_count"])
        ]

        metric_cols = st.columns(5)

        for col, (label, value) in zip(metric_cols, metrics):
            col.metric(label, f"{int(value):,}")

        genes = report["gene_results"].copy()
        points = report["point_results"].copy()
        summary = report["antibiotic_summary"].copy()

        # NORMALIZE SUMMARY COLUMNS

        summary = summary.rename(columns={
            "antibiotic_class": "Antibiotic class",
            "subclass": "Subclass",
            "supporting_markers": "Supporting markers",
            "highest_confidence": "Highest confidence",
            "marker_count": "Marker count"
        })

        summary = summary.loc[
            :, ~summary.columns.duplicated()
        ].copy()

        # ANTIBIOTIC CLASS SUMMARY

        st.divider()

        section_label("ANTIBIOTIC ASSOCIATIONS")
        st.subheader("Antibiotic classes potentially affected")

        st.caption(
            "Associations based on detected candidate genetic markers. "
            "These are not clinical susceptibility predictions."
        )

        if not summary.empty:

            st.dataframe(
                safe_display_dataframe(summary),
                use_container_width=True,
                hide_index=True
            )

            required_columns = {
                "Antibiotic class",
                "Marker count",
                "Highest confidence"
            }

            if required_columns.issubset(summary.columns):

                chart_data = summary.copy()

                chart_data["Marker count"] = pd.to_numeric(
                    chart_data["Marker count"],
                    errors="coerce"
                ).fillna(0)

                chart_data["Antibiotic class"] = (
                    chart_data["Antibiotic class"].astype(str)
                )

                chart_data["Highest confidence"] = (
                    chart_data["Highest confidence"].astype(str)
                )

                fig = px.bar(
                    chart_data,
                    x="Antibiotic class",
                    y="Marker count",
                    color="Highest confidence",
                    template="plotly_white",
                    title="Candidate marker distribution"
                )

                fig.update_layout(
                    paper_bgcolor="rgba(255,255,255,0)",
                    plot_bgcolor="rgba(255,255,255,0)",
                    font_color="#17365f",
                    title_font_color="#10284b",
                    margin=dict(l=15, r=15, t=55, b=15)
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        else:
            st.info("No antibiotic classes were flagged.")

        # GENE RESULTS

        st.divider()

        section_label("ACQUIRED RESISTANCE MARKERS")
        st.subheader("Candidate resistance gene matches")

        if not genes.empty:

            st.dataframe(
                safe_display_dataframe(genes),
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇ Download gene matches CSV",
                genes.to_csv(index=False).encode("utf-8"),
                "resistscan_genes.csv",
                "text/csv",
                use_container_width=True
            )

        else:
            st.info(
                "No reportable acquired gene markers were found. "
                "This does not establish antibiotic susceptibility."
            )

        # POINT MUTATION RESULTS

        st.divider()

        section_label("POINT MUTATION SCREENING")
        st.subheader("Point-mutation resistance loci")

        if not points.empty:

            st.dataframe(
                safe_display_dataframe(points),
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇ Download mutation results CSV",
                points.to_csv(index=False).encode("utf-8"),
                "resistscan_mutations.csv",
                "text/csv",
                use_container_width=True
            )

        else:
            st.info("No reportable point-mutation loci were found.")

        # FULL REPORT DOWNLOAD

        st.divider()

        section_label("EXPORT")
        st.subheader("Download your report")

        html = build_html_report(
            report,
            st.session_state.filename or "genome.fasta"
        )

        st.download_button(
            "⬇ Download complete HTML report",
            html.encode("utf-8"),
            "resistscan_report.html",
            "text/html",
            use_container_width=True
        )

        # DIAGNOSTICS

        with st.expander("Technical diagnostics"):
            st.json(report.get("diagnostics", {}))

        if report.get("warnings"):

            with st.expander("Important interpretation notes"):

                for warning in report["warnings"]:
                    st.warning(warning)

    else:

        st.markdown("""
        <div class="info-card">
            <h3>No analysis loaded</h3>
            <p>
            Upload a bacterial FASTA genome and run an analysis
            before viewing the results.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.write("")

        st.button(
            "Go to Genome Analysis →",
            use_container_width=True,
            on_click=navigate,
            args=("Analysis",)
        )

    page_footer()


# ============================================================
# ABOUT PAGE
# ============================================================

elif st.session_state.page == "About":

    page_header("About ResistScan")

    section_label("03 / PROJECT")
    st.title("About the platform")

    st.markdown("""
    <div class="hero">

        <div class="hero-kicker">
            GENOMIC INTELLIGENCE PLATFORM
        </div>

        <h1>RESIST<span>SCAN</span></h1>

        <div class="hero-description">
            A research prototype designed to screen bacterial
            genomic FASTA sequences for candidate antimicrobial
            resistance markers using NCBI AMRFinderPlus.
        </div>

    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.subheader("Platform capabilities")

    c1, c2 = st.columns(2)

    with c1:
        st.markdown("""
        <div class="info-card">
            <h3>🧬 Genome screening</h3>
            <p>
            Upload bacterial genomic sequences in FASTA format
            and run AMRFinderPlus analysis.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="info-card">
            <h3>🔬 Resistance markers</h3>
            <p>
            Explore candidate acquired resistance genes and
            applicable point-mutation findings.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("""
        <div class="info-card">
            <h3>📊 Data exploration</h3>
            <p>
            Review genome statistics, marker tables and
            antibiotic class associations.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown("""
        <div class="info-card">
            <h3>📄 Report generation</h3>
            <p>
            Export gene matches, mutation results and
            complete HTML reports.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.subheader("Technology")

    st.markdown("""
    - **Analysis engine:** NCBI AMRFinderPlus
    - **Application framework:** Streamlit
    - **Data processing:** Python and Pandas
    - **Visualization:** Plotly
    - **Input format:** FASTA
    """)

    st.warning(
        "ResistScan is a research prototype and is not a clinical "
        "diagnostic tool. Detection of a genetic marker does not "
        "establish phenotypic antibiotic resistance or predict "
        "treatment outcome. Appropriate laboratory validation "
        "is required before clinical interpretation."
    )

    page_footer()
