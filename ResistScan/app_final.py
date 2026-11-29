import math
import tempfile
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from amr_engine import analyze_fasta
from report_utils import build_html_report


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="ResistScan",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# DATAFRAME SAFETY HELPER
# ------------------------------------------------------------
# Streamlit renders st.dataframe() by converting the DataFrame
# to a PyArrow table under the hood. If any column mixes Python
# types (e.g. strings mixed with None/NaN, or a list/float
# sitting inside an otherwise text column), PyArrow raises a
# ValueError deep inside pyarrow.lib.Table.from_pandas — exactly
# the crash seen on the "Antibiotic classes potentially
# affected" table. This coerces problem columns to clean
# strings so the table always renders. It does not change any
# layout, styling, or the data used for CSV downloads.
# ============================================================

def _stringify_cell(value):

    if value is None:
        return ""

    if isinstance(value, float) and math.isnan(value):
        return ""

    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(v) for v in value)

    return str(value)


def make_arrow_safe(df: pd.DataFrame) -> pd.DataFrame:

    if df is None or len(df) == 0:
        return df

    safe_df = df.copy()

    # Guard against duplicate column labels. If two source columns get
    # renamed to the same name upstream, safe_df[col] below would
    # return a DataFrame instead of a Series (DataFrame has no .dtype
    # attribute, only .dtypes), which raises an AttributeError. Keep
    # only the first occurrence of each duplicated name.
    if safe_df.columns.duplicated().any():
        safe_df = safe_df.loc[:, ~safe_df.columns.duplicated(keep="first")]

    for col in safe_df.columns:

        dtype = safe_df[col].dtype

        if dtype == "object" or str(dtype) == "category":

            safe_df[col] = safe_df[col].apply(_stringify_cell)

        elif str(dtype).startswith("datetime64"):

            safe_df[col] = safe_df[col].astype(str)

    return safe_df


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
# THEME
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #11111B;
        color: #F3F0FF;
    }

    [data-testid="stSidebar"] {
        background-color: #191827;
    }

    h1, h2, h3 {
        color: #F3F0FF;
    }

    p, label {
        color: #C4C0D8;
    }

    [data-testid="stMetric"] {
        background-color: #252139;
        border: 1px solid #494064;
        border-radius: 12px;
        padding: 15px;
    }

    [data-testid="stMetricValue"] {
        color: #F3F0FF;
    }

    [data-testid="stMetricLabel"] {
        color: #B9B4D0;
    }

    div.stButton > button {
        background-color: #7654D5;
        color: white;
        border: 1px solid #A78BFA;
        border-radius: 9px;
        min-height: 42px;
        font-weight: 700;
    }

    div.stButton > button:hover {
        background-color: #6240BB;
        color: white;
        border-color: #C4B5FD;
    }

    div.stDownloadButton > button {
        background-color: #242139;
        color: #C4B5FD;
        border: 1px solid #68539D;
        border-radius: 9px;
    }

    [data-testid="stFileUploader"] {
        background-color: #1D1C2D;
        border: 1px dashed #7662A9;
        border-radius: 12px;
        padding: 12px;
    }

    hr {
        border-color: #39334F;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# COMMON PAGE ELEMENTS
# ============================================================

def page_header(title):

    st.title(title)

    st.caption(
        "RESISTSCAN  |  GENOMIC ANALYSIS PLATFORM"
    )

    st.divider()


def page_footer():

    st.divider()

    st.caption(
        "RESISTSCAN · NCBI AMRFinderPlus · Research prototype only"
    )


# ============================================================
# INTERACTIVE 3D DNA DOUBLE HELIX
# ============================================================

def create_dna_helix():

    turns = 4
    height = 9
    radius = 1.4
    steps = 300

    x_blue, y_blue, z_blue = [], [], []
    x_pink, y_pink, z_pink = [], [], []

    # Generate DNA strands

    for i in range(steps + 1):

        t = i / steps
        angle = 2 * math.pi * turns * t
        y = height * (t - 0.5)

        x_blue.append(radius * math.cos(angle))
        y_blue.append(y)
        z_blue.append(radius * math.sin(angle))

        x_pink.append(radius * math.cos(angle + math.pi))
        y_pink.append(y)
        z_pink.append(radius * math.sin(angle + math.pi))

    fig = go.Figure()

    # First strand

    fig.add_trace(
        go.Scatter3d(
            x=x_blue,
            y=y_blue,
            z=z_blue,
            mode="lines",
            line=dict(
                color="#22D3EE",
                width=9
            ),
            name="DNA strand 1",
            hoverinfo="skip"
        )
    )

    # Second strand

    fig.add_trace(
        go.Scatter3d(
            x=x_pink,
            y=y_pink,
            z=z_pink,
            mode="lines",
            line=dict(
                color="#EC4899",
                width=9
            ),
            name="DNA strand 2",
            hoverinfo="skip"
        )
    )

    # Base pairs

    rung_x, rung_y, rung_z = [], [], []

    rung_count = 45

    for i in range(rung_count):

        t = i / (rung_count - 1)

        angle = 2 * math.pi * turns * t
        y = height * (t - 0.5)

        x1 = radius * math.cos(angle)
        z1 = radius * math.sin(angle)

        x2 = radius * math.cos(angle + math.pi)
        z2 = radius * math.sin(angle + math.pi)

        rung_x.extend([x1, x2, None])
        rung_y.extend([y, y, None])
        rung_z.extend([z1, z2, None])

    fig.add_trace(
        go.Scatter3d(
            x=rung_x,
            y=rung_y,
            z=rung_z,
            mode="lines",
            line=dict(
                color="#E0D7FF",
                width=4
            ),
            name="Base pairs",
            hoverinfo="skip"
        )
    )

    # Strand particles

    fig.add_trace(
        go.Scatter3d(
            x=x_blue[::8],
            y=y_blue[::8],
            z=z_blue[::8],
            mode="markers",
            marker=dict(
                size=3,
                color="#67E8F9"
            ),
            showlegend=False,
            hoverinfo="skip"
        )
    )

    fig.add_trace(
        go.Scatter3d(
            x=x_pink[::8],
            y=y_pink[::8],
            z=z_pink[::8],
            mode="markers",
            marker=dict(
                size=3,
                color="#F9A8D4"
            ),
            showlegend=False,
            hoverinfo="skip"
        )
    )

    # Camera rotation frames

    frame_count = 72
    frames = []

    for i in range(frame_count):

        angle = 2 * math.pi * i / frame_count

        camera_eye = dict(
            x=1.8 * math.cos(angle),
            y=0.3,
            z=1.8 * math.sin(angle)
        )

        frames.append(
            go.Frame(
                name=str(i),
                layout=go.Layout(
                    scene=dict(
                        camera=dict(
                            eye=camera_eye
                        )
                    )
                )
            )
        )

    fig.frames = frames

    # Chart layout

    fig.update_layout(
        height=500,

        paper_bgcolor="#11111B",
        plot_bgcolor="#11111B",

        margin=dict(
            l=0,
            r=0,
            t=10,
            b=45
        ),

        font=dict(
            color="#EDEAFF"
        ),

        legend=dict(
            orientation="h",
            y=-0.02,
            x=0.1
        ),

        scene=dict(
            bgcolor="#11111B",

            xaxis=dict(
                visible=False,
                range=[-2.5, 2.5]
            ),

            yaxis=dict(
                visible=False,
                range=[-5.5, 5.5]
            ),

            zaxis=dict(
                visible=False,
                range=[-2.5, 2.5]
            ),

            aspectmode="manual",

            aspectratio=dict(
                x=0.7,
                y=1.8,
                z=0.7
            ),

            camera=dict(
                eye=dict(
                    x=1.8,
                    y=0.3,
                    z=0
                )
            )
        ),

        # Animation buttons

        updatemenus=[
            dict(
                type="buttons",
                showactive=False,

                x=0.5,
                y=-0.15,

                xanchor="center",
                yanchor="top",

                buttons=[

                    dict(
                        label="▶ Spin DNA",
                        method="animate",

                        args=[
                            None,
                            {
                                "frame": {
                                    "duration": 65,
                                    "redraw": True
                                },
                                "transition": {
                                    "duration": 0
                                },
                                "fromcurrent": True,
                                "mode": "immediate"
                            }
                        ]
                    ),

                    dict(
                        label="⏸ Pause",
                        method="animate",

                        args=[
                            [None],
                            {
                                "frame": {
                                    "duration": 0,
                                    "redraw": False
                                },
                                "transition": {
                                    "duration": 0
                                },
                                "mode": "immediate"
                            }
                        ]
                    )
                ]
            )
        ]
    )

    return fig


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

        col.metric(
            label,
            f"{value:,}"
        )

    genes = report["gene_results"]
    points = report["point_results"]

    summary = report["antibiotic_summary"].copy()

    summary = summary.rename(
        columns={
            "antibiotic_class": "Antibiotic class",
            "class": "Antibiotic class",
            "subclass": "Subclass",
            "supporting_markers": "Supporting markers",
            "highest_confidence": "Highest confidence",
            "marker_count": "Marker count"
        }
    )

    # The rename above maps both "antibiotic_class" and "class" onto
    # "Antibiotic class". If the report ever supplies both source
    # columns, summary would end up with two columns sharing that
    # name, and summary["Antibiotic class"] would then return a
    # DataFrame instead of a Series everywhere below (st.dataframe,
    # px.bar, the required_columns check) — causing the AttributeError
    # seen when make_arrow_safe tried to read .dtype. Keep just the
    # first occurrence of any duplicated column name.
    if summary.columns.duplicated().any():
        summary = summary.loc[:, ~summary.columns.duplicated(keep="first")]

    st.divider()

    st.subheader("Antibiotic classes potentially affected")

    if not summary.empty:

        st.dataframe(
            make_arrow_safe(summary),
            use_container_width=True,
            hide_index=True
        )

        required_columns = {
            "Antibiotic class",
            "Marker count",
            "Highest confidence"
        }

        if required_columns.issubset(summary.columns):

            fig = px.bar(
                summary,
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
                font_color="#EDEAFF"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    else:

        st.info(
            "No antibiotic classes were flagged."
        )

    # Gene matches

    st.divider()

    st.subheader("Candidate resistance gene markers")

    if not genes.empty:

        st.dataframe(
            make_arrow_safe(genes),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download gene matches CSV",
            genes.to_csv(index=False).encode("utf-8"),
            "resistscan_genes.csv",
            "text/csv"
        )

    else:

        st.info(
            "No reportable acquired gene markers were found."
        )

    # Point mutations

    st.divider()

    st.subheader("Point-mutation resistance loci")

    if not points.empty:

        st.dataframe(
            make_arrow_safe(points),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download mutation results CSV",
            points.to_csv(index=False).encode("utf-8"),
            "resistscan_mutations.csv",
            "text/csv"
        )

    else:

        st.info(
            "No reportable point-mutation loci were found."
        )

    # Full report

    st.divider()

    st.subheader("Download full report")

    html_report = build_html_report(
        report,
        filename
    )

    st.download_button(
        "Download HTML report",
        html_report.encode("utf-8"),
        "resistscan_report.html",
        "text/html",
        use_container_width=True
    )

    # Diagnostics

    with st.expander("Technical diagnostics"):

        st.json(
            report.get("diagnostics", {})
        )

    if report.get("warnings"):

        with st.expander("Important interpretation notes"):

            for warning in report["warnings"]:

                st.warning(warning)

    st.info(
        "Genetic marker detection does not establish "
        "phenotypic antibiotic resistance. Laboratory "
        "validation is required for clinical interpretation."
    )


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("🧬 RESISTSCAN")

    st.caption(
        "GENOMIC ANALYSIS PLATFORM"
    )

    st.divider()

    st.subheader("NAVIGATION")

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

    st.subheader("ENGINE STATUS")

    st.success("Interface Ready")

    if st.session_state.report is not None:

        st.info("Analysis available")

    else:

        st.caption("No analysis loaded")

    st.divider()

    st.caption("ANALYSIS ENGINE")

    st.write("NCBI AMRFinderPlus")

    st.caption(
        "Research prototype — not for clinical use."
    )


# ============================================================
# HOME PAGE
# ============================================================

if st.session_state.page == "Home":

    page_header("Genomic Intelligence Dashboard")

    left, right = st.columns([1.2, 1])

    with left:

        st.markdown(
            "### GENOMIC ANALYSIS PLATFORM"
        )

        st.title("RESISTSCAN")

        st.subheader(
            "Explore antimicrobial resistance markers."
        )

        st.write(
            "Analyze bacterial genome sequences and identify "
            "candidate antimicrobial resistance markers using "
            "NCBI AMRFinderPlus."
        )

        st.write("")

        st.markdown("**Platform capabilities**")

        st.write("🧬  FASTA genome screening")

        st.write("🔬  Candidate resistance gene detection")

        st.write("⚙️  Organism-dependent mutation screening")

        st.write("📊  Results visualization and reports")

        st.write("")

        st.button(
            "Start Genome Analysis →",
            use_container_width=True,
            on_click=navigate,
            args=("Analysis",)
        )

    with right:

        st.plotly_chart(
            create_dna_helix(),
            use_container_width=True,
            config={
                "displayModeBar": False,
                "scrollZoom": False
            }
        )

        st.caption(
            "Interactive 3D DNA double helix · Drag to rotate or use Spin DNA"
        )

    st.divider()

    st.subheader("Platform capabilities")

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("### 🧬 Genome Screening")

        st.write(
            "Upload bacterial genome sequences "
            "in FASTA format."
        )

    with c2:

        st.markdown("### 🔬 Marker Detection")

        st.write(
            "Explore candidate resistance genes "
            "and applicable mutation loci."
        )

    with c3:

        st.markdown("### 📄 Research Reports")

        st.write(
            "Review results and download "
            "analysis reports."
        )

    st.divider()

    st.subheader("Research-focused genomic screening")

    st.write(
        "ResistScan is a research prototype designed "
        "to explore candidate antimicrobial resistance "
        "markers in bacterial genome sequences."
    )

    st.warning(
        "This platform is not a clinical diagnostic tool. "
        "Its findings must not be used alone to select "
        "antibiotic treatment."
    )

    page_footer()


# ============================================================
# ANALYSIS PAGE
# ============================================================

elif st.session_state.page == "Analysis":

    page_header("Genome Analysis Workspace")

    st.subheader("01 / INPUT")

    st.title("Analyze a bacterial genome")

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
            "Choose the organism matching your uploaded genome. "
            "An incorrect organism selection may affect "
            "organism-dependent screening."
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

    st.divider()

    st.subheader("Upload genome FASTA")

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

        st.divider()

        if st.button(
            "🚀 Run AMR Analysis",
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

                    temp.write(
                        uploaded.getvalue()
                    )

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
                    "View Results →",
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

    page_footer()


# ============================================================
# RESULTS PAGE
# ============================================================

elif st.session_state.page == "Results":

    page_header("Genomic Analysis Results")

    st.subheader("02 / RESULTS")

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

    page_footer()


# ============================================================
# ABOUT PAGE
# ============================================================

elif st.session_state.page == "About":

    page_header("About ResistScan")

    st.subheader("03 / PROJECT")

    st.title("About the platform")

    st.write(
        "ResistScan is a research prototype that screens "
        "bacterial genomic FASTA sequences using "
        "NCBI AMRFinderPlus."
    )

    st.divider()

    st.subheader("Main features")

    c1, c2 = st.columns(2)

    with c1:

        st.markdown("### 🧬 Genome screening")

        st.write(
            "Upload bacterial genome sequences "
            "in FASTA format."
        )

    with c2:

        st.markdown("### 🔬 Resistance markers")

        st.write(
            "Explore candidate acquired resistance genes "
            "and applicable point mutations."
        )

    c3, c4 = st.columns(2)

    with c3:

        st.markdown("### 📊 Data exploration")

        st.write(
            "Review genome statistics, marker tables "
            "and antibiotic class associations."
        )

    with c4:

        st.markdown("### 📄 Research reports")

        st.write(
            "Export gene matches, mutation results "
            "and complete HTML reports."
        )

    st.divider()

    st.subheader("Technology")

    st.markdown("""
    - **Analysis engine:** NCBI AMRFinderPlus
    - **Application framework:** Streamlit
    - **Data processing:** Python and Pandas
    - **Visualization:** Plotly
    - **3D visualization:** Plotly 3D
    - **Input format:** FASTA
    """)

    st.warning(
        "ResistScan is not a clinical diagnostic tool. "
        "Detection of a genetic marker does not establish "
        "phenotypic antibiotic resistance or predict treatment "
        "outcome. Appropriate laboratory validation is required."
    )

    page_footer()
