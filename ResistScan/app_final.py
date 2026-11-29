
import base64
import tempfile
import textwrap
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

BASE_DIR = Path(__file__).parent
DNA_IMAGE = BASE_DIR / "dna_helix.png"


# ============================================================
# SESSION STATE
# ============================================================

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
# HTML RENDERING HELPER
# ============================================================

def render_html(content):
    st.markdown(
        textwrap.dedent(content).strip(),
        unsafe_allow_html=True
    )


# ============================================================
# LOAD DNA IMAGE
# ============================================================

def load_dna_image():

    if not DNA_IMAGE.exists():
        return None

    try:
        with open(DNA_IMAGE, "rb") as image_file:
            return base64.b64encode(
                image_file.read()
            ).decode("utf-8")

    except OSError:
        return None


DNA_BASE64 = load_dna_image()


# ============================================================
# MIDNIGHT VIOLET DESIGN SYSTEM
# ============================================================

st.markdown("""
<style>

/* GLOBAL */

.stApp {
    background:
        radial-gradient(
            circle at 85% 5%,
            rgba(104, 72, 180, 0.16),
            transparent 28%
        ),
        radial-gradient(
            circle at 5% 95%,
            rgba(44, 173, 194, 0.08),
            transparent 25%
        ),
        #11111B;

    color: #F3F0FF;
}

[data-testid="stHeader"] {
    background: rgba(17, 17, 27, 0.95);
}

[data-testid="stMain"] {
    background: transparent;
}

.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* TYPOGRAPHY */

h1, h2, h3, h4 {
    color: #F3F0FF !important;
    font-weight: 750 !important;
}

p, label {
    color: #B9B4D0;
}

[data-testid="stCaptionContainer"] {
    color: #9691AF;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #191827 0%,
        #151522 100%
    );

    border-right: 1px solid #302C47;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] * {
    color: #EDEAFF;
}

[data-testid="stSidebar"] hr {
    border-color: #37334F;
}

/* BRAND */

.brand-logo {
    font-size: 29px;
    font-weight: 900;
    letter-spacing: -1.5px;
    color: #F3F0FF;
}

.brand-logo span {
    color: #A78BFA;
}

.brand-subtitle {
    font-size: 10px;
    color: #9691AF;
    letter-spacing: 2px;
    font-weight: 700;
    margin-top: 3px;
}

/* TOPBAR */

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 4px 4px 20px 4px;
    border-bottom: 1px solid #302C47;
    margin-bottom: 24px;
}

.topbar-title {
    font-size: 22px;
    font-weight: 800;
    color: #F3F0FF;
}

.prototype-tag {
    padding: 8px 14px;
    border: 1px solid #6954A0;
    border-radius: 30px;
    color: #C4B5FD;
    font-size: 11px;
    font-weight: 750;
    background: rgba(124, 92, 210, 0.12);
}

/* HERO */

.hero {
    position: relative;
    overflow: hidden;
    border-radius: 23px;
    border: 1px solid #514477;

    background:
        radial-gradient(
            circle at 85% 45%,
            rgba(125, 92, 220, 0.30),
            transparent 35%
        ),
        linear-gradient(
            115deg,
            #211D36 0%,
            #1B1B31 55%,
            #172C3E 100%
        );

    box-shadow:
        0 15px 45px rgba(0, 0, 0, 0.22),
        inset 0 1px 0 rgba(255,255,255,0.04);
}

.hero::after {
    content: none;
}

.hero-split {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 25px;
    min-height: 410px;
    padding: 30px 35px 30px 42px;
}

.hero-content {
    flex: 1;
    min-width: 0;
    position: relative;
    z-index: 2;
}

.hero-kicker {
    color: #67DCEB;
    font-size: 11px;
    letter-spacing: 3px;
    font-weight: 800;
    margin-bottom: 16px;
}

.hero h1 {
    font-size: clamp(42px, 5vw, 68px) !important;
    line-height: 1.05;
    margin: 0;
    letter-spacing: -2px;
}

.hero h1 span {
    color: #A78BFA;
}

.hero-description {
    max-width: 590px;
    font-size: 16px;
    line-height: 1.7;
    color: #C4C0D8;
    margin-top: 16px;
}

.hero-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 24px;
}

.hero-pill {
    padding: 9px 14px;
    border-radius: 30px;
    background: rgba(167, 139, 250, 0.10);
    border: 1px solid rgba(167, 139, 250, 0.35);
    color: #D9D0FF;
    font-size: 12px;
    font-weight: 700;
}

.hero-image {
    flex: 0 0 36%;
    display: flex;
    justify-content: flex-end;
    align-items: center;
    min-width: 0;
    position: relative;
    z-index: 1;
}

.hero-image img {
    width: 100%;
    max-width: 350px;
    height: 365px;
    object-fit: contain;
    display: block;
    filter:
        drop-shadow(0 0 18px rgba(69, 217, 232, 0.32))
        drop-shadow(0 0 35px rgba(139, 92, 246, 0.15));
}

/* SECTION LABELS */

.section-kicker {
    color: #67DCEB;
    letter-spacing: 2.5px;
    font-size: 10px;
    font-weight: 800;
    margin-bottom: 6px;
}

/* FEATURE CARDS */

.feature-card {
    background: linear-gradient(
        145deg,
        #211F32,
        #1B1A2A
    );

    border: 1px solid #39334F;
    border-radius: 17px;
    padding: 22px;
    min-height: 175px;
    box-shadow: 0 8px 25px rgba(0,0,0,0.12);
    transition: 0.2s ease;
}

.feature-card:hover {
    border-color: #8B70D5;
    transform: translateY(-3px);
}

.feature-icon {
    font-size: 29px;
    margin-bottom: 13px;
}

.feature-title {
    color: #F3F0FF;
    font-weight: 800;
    font-size: 17px;
    margin-bottom: 8px;
}

.feature-text {
    color: #AAA5C4;
    font-size: 13px;
    line-height: 1.6;
}

/* INFORMATION CARDS */

.info-card {
    background: #1D1C2D;
    border: 1px solid #37324D;
    border-radius: 16px;
    padding: 22px;
    box-shadow: 0 7px 22px rgba(0,0,0,0.10);
}

.info-card h3 {
    color: #C4B5FD !important;
}

.info-card p {
    color: #B9B4D0;
}

/* METRICS */

[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        #252139,
        #1C1B2D
    );

    border: 1px solid #494064;
    border-radius: 15px;
    padding: 17px;
    box-shadow: 0 6px 20px rgba(0,0,0,0.12);
}

[data-testid="stMetricLabel"] {
    color: #B9B4D0 !important;
    font-weight: 650;
}

[data-testid="stMetricValue"] {
    color: #F3F0FF !important;
    font-weight: 850;
}

/* BUTTONS */

div.stButton > button {
    background: linear-gradient(
        100deg,
        #7654D5,
        #9B7CFF
    );

    color: white;
    border: 1px solid #A78BFA;
    border-radius: 10px;
    min-height: 44px;
    font-weight: 750;
    transition: 0.2s ease;
}

div.stButton > button:hover {
    background: linear-gradient(
        100deg,
        #6240BB,
        #8061E5
    );

    color: white;
    border-color: #C4B5FD;
    box-shadow: 0 5px 20px rgba(139, 108, 235, 0.25);
}

div.stDownloadButton > button {
    background: #242139;
    color: #C4B5FD;
    border: 1px solid #68539D;
    border-radius: 10px;
    min-height: 42px;
    font-weight: 700;
}

div.stDownloadButton > button:hover {
    background: #30294A;
    color: white;
    border-color: #A78BFA;
}

/* INPUTS */

[data-testid="stFileUploader"] {
    background: #1D1C2D;
    border: 2px dashed #7662A9;
    border-radius: 16px;
    padding: 15px;
}

[data-testid="stFileUploader"] * {
    color: #EDEAFF;
}

[data-testid="stSelectbox"] > div > div {
    background: #242139;
    border-radius: 10px;
}

[data-baseweb="select"] > div {
    background: #242139;
    border-color: #554A76;
    color: #F3F0FF;
}

[data-baseweb="popover"] {
    background: #242139;
}

.stTextInput input {
    background: #242139;
    color: #F3F0FF;
    border-radius: 10px;
}

/* TABLES */

[data-testid="stDataFrame"] {
    background: #1D1C2D;
    border: 1px solid #39334F;
    border-radius: 12px;
    overflow: hidden;
}

/* STATUS */

.status-card {
    background: rgba(35, 160, 130, 0.12);
    border: 1px solid rgba(65, 205, 165, 0.35);
    border-radius: 11px;
    padding: 12px;
    color: #72E0B8;
    font-size: 13px;
    font-weight: 750;
}

.status-dot {
    color: #53D6A5;
    font-size: 15px;
}

/* REPORT EXPLANATION */

.explain-panel {
    background: linear-gradient(
        120deg,
        #252139,
        #20273A
    );

    border: 1px solid #61528C;
    border-left: 5px solid #9B7CFF;
    border-radius: 14px;
    padding: 20px 23px;
    margin-bottom: 20px;
}

.explain-panel h3 {
    margin-top: 0;
    color: #C4B5FD !important;
}

.explain-panel li {
    color: #C5C0D8;
    margin-bottom: 7px;
}

/* PROGRESS */

.stProgress > div > div > div > div {
    background: linear-gradient(
        90deg,
        #8B5CF6,
        #45D9E8
    );
}

/* ALERTS */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* DIVIDERS */

hr {
    border-color: #37324D;
}

/* FOOTER */

.footer {
    border-top: 1px solid #37324D;
    padding: 24px 5px;
    margin-top: 40px;
    text-align: center;
    color: #9691AF;
    font-size: 12px;
}

/* MOBILE */

@media (max-width: 768px) {

    .hero-split {
        flex-direction: column;
        padding: 25px;
        gap: 15px;
    }

    .hero h1 {
        font-size: 42px !important;
    }

    .hero-image {
        flex: 1;
        width: 100%;
        justify-content: center;
    }

    .hero-image img {
        height: 250px;
        max-width: 250px;
    }

    .topbar-title {
        font-size: 17px;
    }
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# COMMON UI COMPONENTS
# ============================================================

def page_header(title):

    render_html(f"""
    <div class="topbar">
        <div class="topbar-title">{title}</div>
        <div class="prototype-tag">⚗ RESEARCH PROTOTYPE</div>
    </div>
    """)


def section_label(text):

    render_html(f"""
    <div class="section-kicker">{text}</div>
    """)


def page_footer():

    render_html("""
    <div class="footer">
        <b>RESISTSCAN</b> &nbsp;·&nbsp;
        NCBI AMRFinderPlus &nbsp;·&nbsp;
        Genomic Intelligence Platform
        <br><br>
        Research prototype only. Not intended for clinical diagnosis.
    </div>
    """)


def safe_display_dataframe(dataframe):

    df = dataframe.copy()

    seen = {}
    columns = []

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

                if getattr(missing, "ndim", 0) == 0 and bool(missing):
                    values.append("")
                    continue

            except (TypeError, ValueError):
                pass

            values.append(str(value))

        safe_data[column] = values

    return pd.DataFrame(safe_data, dtype="object")


# ============================================================
# HERO COMPONENT
# ============================================================

def render_hero():

    if DNA_BASE64:

        image_html = f"""
        <div class="hero-image">
            <img
                src="data:image/png;base64,{DNA_BASE64}"
                alt="3D DNA double helix"
            />
        </div>
        """

    else:

        image_html = """
        <div class="hero-image">
            <div style="
                color:#67DCEB;
                font-size:100px;
                text-align:center;
                opacity:0.6;
            ">🧬</div>
        </div>
        """

    hero_html = f"""
    <div class="hero hero-split">

        <div class="hero-content">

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
                <div class="hero-pill">⚙ Organism Screening</div>
            </div>

        </div>

        {image_html}

    </div>
    """

    render_html(hero_html)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    render_html("""
    <div style="padding:8px 4px 20px 4px">
        <div class="brand-logo">🧬 RESIST<span>SCAN</span></div>
        <div class="brand-subtitle">GENOMIC ANALYSIS PLATFORM</div>
    </div>
    """)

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

    render_html("""
    <div class="status-card">
        <span class="status-dot">●</span>
        &nbsp; Interface Ready
    </div>
    """)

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

    render_hero()

    st.write("")

    section_label("PLATFORM CAPABILITIES")
    st.subheader("Your genomic analysis workspace")

    c1, c2, c3 = st.columns(3)

    with c1:
        render_html("""
        <div class="feature-card">
            <div class="feature-icon">🧬</div>
            <div class="feature-title">Genome Screening</div>
            <div class="feature-text">
                Upload bacterial genomic sequences
                in FASTA format for analysis.
            </div>
        </div>
        """)

    with c2:
        render_html("""
        <div class="feature-card">
            <div class="feature-icon">🔬</div>
            <div class="feature-title">Candidate AMR Markers</div>
            <div class="feature-text">
                Identify resistance-associated genes
                and applicable point-mutation markers.
            </div>
        </div>
        """)

    with c3:
        render_html("""
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">Research Reports</div>
            <div class="feature-text">
                Explore genomic findings and download
                structured analysis reports.
            </div>
        </div>
        """)

    st.write("")

    section_label("ANALYSIS WORKFLOW")
    st.subheader("From genome to insights")

    w1, w2, w3 = st.columns(3)

    with w1:
        render_html("""
        <div class="info-card">
            <h3>01 · Upload</h3>
            <p>Choose your bacterial FASTA genome file.</p>
        </div>
        """)

    with w2:
        render_html("""
        <div class="info-card">
            <h3>02 · Analyze</h3>
            <p>Screen the genome using NCBI AMRFinderPlus.</p>
        </div>
        """)

    with w3:
        render_html("""
        <div class="info-card">
            <h3>03 · Explore</h3>
            <p>Review candidate markers and download reports.</p>
        </div>
        """)

    st.write("")

    render_html("""
    <div class="explain-panel">
        <h3>Research-focused genomic screening</h3>
        ResistScan is designed to make antimicrobial resistance
        marker screening easier to explore and understand.
        Its findings are genetic evidence and must not be treated
        as clinical antibiotic susceptibility results.
    </div>
    """)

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

    render_html("""
    <div class="info-card">
        <h3>🧬 Genome screening</h3>
        <p>
        Submit a FASTA file to screen for known antimicrobial
        resistance genes and applicable point mutations.
        </p>
    </div>
    """)

    st.write("")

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

        render_html("""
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
        """)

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

        # SUMMARY COLUMN NORMALIZATION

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
                    template="plotly_dark",
                    title="Candidate marker distribution",
                    color_discrete_sequence=[
                        "#A78BFA",
                        "#45D9E8",
                        "#7C6FEA"
                    ]
                )

                fig.update_layout(
                    paper_bgcolor="#1D1C2D",
                    plot_bgcolor="#1D1C2D",
                    font_color="#EDEAFF",
                    title_font_color="#C4B5FD",
                    margin=dict(
                        l=15,
                        r=15,
                        t=55,
                        b=15
                    ),
                    xaxis=dict(
                        gridcolor="#39334F",
                        zerolinecolor="#39334F"
                    ),
                    yaxis=dict(
                        gridcolor="#39334F",
                        zerolinecolor="#39334F"
                    ),
                    legend=dict(
                        bgcolor="#1D1C2D"
                    )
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

        render_html("""
        <div class="info-card">
            <h3>No analysis loaded</h3>
            <p>
            Upload a bacterial FASTA genome and run an analysis
            before viewing the results.
            </p>
        </div>
        """)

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

    render_hero()

    st.write("")

    st.subheader("Platform capabilities")

    c1, c2 = st.columns(2)

    with c1:
        render_html("""
        <div class="info-card">
            <h3>🧬 Genome screening</h3>
            <p>
            Upload bacterial genomic sequences in FASTA format
            and run AMRFinderPlus analysis.
            </p>
        </div>
        """)

    with c2:
        render_html("""
        <div class="info-card">
            <h3>🔬 Resistance markers</h3>
            <p>
            Explore candidate acquired resistance genes and
            applicable point-mutation findings.
            </p>
        </div>
        """)

    st.write("")

    c3, c4 = st.columns(2)

    with c3:
        render_html("""
        <div class="info-card">
            <h3>📊 Data exploration</h3>
            <p>
            Review genome statistics, marker tables and
            antibiotic class associations.
            </p>
        </div>
        """)

    with c4:
        render_html("""
        <div class="info-card">
            <h3>📄 Report generation</h3>
            <p>
            Export gene matches, mutation results and
            complete HTML reports.
            </p>
        </div>
        """)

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
        "is required."
    )

    page_footer()
