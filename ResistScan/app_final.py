
import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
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
# DESIGN SYSTEM
# ============================================================

st.markdown("""
<style>

.stApp {
    background:
        radial-gradient(
            circle at 85% 5%,
            rgba(104,72,180,0.16),
            transparent 28%
        ),
        #11111B;
    color: #F3F0FF;
}

[data-testid="stHeader"] {
    background: #11111B;
}

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #191827,
        #151522
    );
    border-right: 1px solid #302C47;
}

[data-testid="stSidebar"] * {
    color: #F3F0FF !important;
}

h1, h2, h3, h4 {
    color: #F3F0FF !important;
    font-weight: 750 !important;
}

p, label {
    color: #C4C0D8;
}

.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stHeader"] {
    background: rgba(17,17,27,0.95);
}

/* TOP BAR */

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 4px 4px 20px;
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
    background: rgba(124,92,210,0.12);
}

/* BRAND */

.brand-logo {
    font-size: 27px;
    font-weight: 900;
    letter-spacing: -1px;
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
    margin-top: 5px;
}

/* HERO */

.hero {
    border-radius: 23px;
    border: 1px solid #514477;
    background:
        radial-gradient(
            circle at 85% 45%,
            rgba(125,92,220,0.30),
            transparent 35%
        ),
        linear-gradient(
            115deg,
            #211D36 0%,
            #1B1B31 55%,
            #172C3E 100%
        );
    box-shadow: 0 15px 45px rgba(0,0,0,0.22);
    min-height: 420px;
    padding: 30px 35px;
    display: flex;
    align-items: center;
}

.hero-content {
    padding: 15px 5px;
}

.hero-kicker {
    color: #67DCEB;
    font-size: 11px;
    letter-spacing: 3px;
    font-weight: 800;
    margin-bottom: 16px;
}

.hero-title {
    font-size: clamp(42px,5vw,68px);
    line-height: 1.05;
    margin: 0;
    letter-spacing: -2px;
    font-weight: 900;
    color: #F3F0FF;
}

.hero-title span {
    color: #A78BFA;
}

.hero-description {
    max-width: 590px;
    font-size: 16px;
    line-height: 1.7;
    color: #C4C0D8;
    margin-top: 18px;
}

.hero-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 25px;
}

.hero-pill {
    padding: 9px 14px;
    border-radius: 30px;
    background: rgba(167,139,250,0.10);
    border: 1px solid rgba(167,139,250,0.35);
    color: #D9D0FF;
    font-size: 12px;
    font-weight: 700;
}

/* SECTION LABELS */

.kicker {
    color: #67DCEB;
    letter-spacing: 2.5px;
    font-size: 10px;
    font-weight: 800;
}

/* CARDS */

.card {
    background: linear-gradient(
        145deg,
        #211F32,
        #1B1A2A
    );
    border: 1px solid #39334F;
    border-radius: 17px;
    padding: 22px;
    min-height: 160px;
}

.card h2 {
    color: #A78BFA;
}

.card h3 {
    color: #F3F0FF;
}

.card p {
    color: #AAA5C4;
    font-size: 13px;
    line-height: 1.6;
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
}

div.stButton > button:hover {
    background: linear-gradient(
        100deg,
        #6240BB,
        #8061E5
    );
    color: white;
    border-color: #C4B5FD;
}

div.stDownloadButton > button {
    background: #242139;
    color: #C4B5FD;
    border: 1px solid #68539D;
    border-radius: 10px;
    min-height: 42px;
    font-weight: 700;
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
}

[data-testid="stMetricLabel"] {
    color: #B9B4D0 !important;
}

[data-testid="stMetricValue"] {
    color: #F3F0FF !important;
    font-weight: 850;
}

/* UPLOADER */

[data-testid="stFileUploader"] {
    background: #1D1C2D;
    border: 2px dashed #7662A9;
    border-radius: 16px;
    padding: 15px;
}

[data-testid="stFileUploader"] * {
    color: #EDEAFF;
}

/* SELECT */

[data-baseweb="select"] > div {
    background: #242139;
    border-color: #554A76;
    color: #F3F0FF;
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
    color: #C4B5FD;
}

.explain-panel li {
    color: #C5C0D8;
    margin-bottom: 7px;
}

/* STATUS */

.status-card {
    background: rgba(35,160,130,0.12);
    border: 1px solid rgba(65,205,165,0.35);
    border-radius: 11px;
    padding: 12px;
    color: #72E0B8;
    font-size: 13px;
    font-weight: 750;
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
    .hero {
        padding: 20px;
    }

    .hero-title {
        font-size: 42px;
    }

    .topbar-title {
        font-size: 17px;
    }
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# THREE.JS 3D DNA MODEL
# ============================================================

def dna_animation():

    dna_html = r"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">

        <style>
            html, body {
                margin: 0;
                padding: 0;
                width: 100%;
                height: 100%;
                overflow: hidden;
                background: transparent;
            }

            #dna-container {
                width: 100%;
                height: 430px;
                background: transparent;
            }

            canvas {
                display: block;
                outline: none;
            }
        </style>
    </head>

    <body>

        <div id="dna-container"></div>

        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>

        <script>

        const container = document.getElementById("dna-container");

        if (typeof THREE === "undefined") {

            container.innerHTML =
                "<p style='color:#67DCEB;text-align:center;padding-top:150px;font-family:Arial'>3D model could not load. Check internet access.</p>";

        } else {

            // SCENE

            const scene = new THREE.Scene();

            const camera = new THREE.PerspectiveCamera(
                40,
                container.clientWidth / container.clientHeight,
                0.1,
                100
            );

            camera.position.set(0, 0, 13);

            const renderer = new THREE.WebGLRenderer({
                alpha: true,
                antialias: true
            });

            renderer.setPixelRatio(
                Math.min(window.devicePixelRatio, 2)
            );

            renderer.setSize(
                container.clientWidth,
                container.clientHeight
            );

            container.appendChild(renderer.domElement);

            // LIGHTING

            scene.add(
                new THREE.AmbientLight(0xffffff, 1.2)
            );

            const blueLight = new THREE.PointLight(
                0x36bfff,
                3,
                30
            );

            blueLight.position.set(4, 4, 6);
            scene.add(blueLight);

            const violetLight = new THREE.PointLight(
                0x9865ff,
                2,
                30
            );

            violetLight.position.set(-4, -3, 4);
            scene.add(violetLight);

            const frontLight = new THREE.PointLight(
                0xffffff,
                1.5,
                25
            );

            frontLight.position.set(0, 2, 8);
            scene.add(frontLight);

            // DNA GROUP

            const dna = new THREE.Group();
            scene.add(dna);

            // MATERIALS

            const blueMaterial = new THREE.MeshStandardMaterial({
                color: 0x16bfff,
                metalness: 0.65,
                roughness: 0.22,
                emissive: 0x064c83,
                emissiveIntensity: 0.5
            });

            const pinkMaterial = new THREE.MeshStandardMaterial({
                color: 0xf12c91,
                metalness: 0.55,
                roughness: 0.25,
                emissive: 0x690b42,
                emissiveIntensity: 0.4
            });

            const rungMaterials = [
                new THREE.MeshStandardMaterial({
                    color: 0x7cecff,
                    metalness: 0.5,
                    roughness: 0.25
                }),

                new THREE.MeshStandardMaterial({
                    color: 0xa78bfa,
                    metalness: 0.5,
                    roughness: 0.25
                })
            ];

            // HELIX DIMENSIONS

            const turns = 4;
            const modelHeight = 8;
            const radius = 1.35;
            const segments = 500;

            // CREATE ONE HELICAL STRAND

            function createStrand(offset, material) {

                const points = [];

                for (let i = 0; i <= segments; i++) {

                    const t = i / segments;

                    const angle =
                        t * Math.PI * 2 * turns + offset;

                    const x = radius * Math.cos(angle);
                    const y = modelHeight * (t - 0.5);
                    const z = radius * Math.sin(angle);

                    points.push(
                        new THREE.Vector3(x, y, z)
                    );
                }

                const curve = new THREE.CatmullRomCurve3(
                    points
                );

                const geometry = new THREE.TubeGeometry(
                    curve,
                    segments,
                    0.085,
                    10,
                    false
                );

                const strand = new THREE.Mesh(
                    geometry,
                    material
                );

                dna.add(strand);
            }

            // TWO INTERTWINED STRANDS

            createStrand(0, blueMaterial);
            createStrand(Math.PI, pinkMaterial);

            // BASE PAIRS

            const rungGeometry =
                new THREE.CylinderGeometry(
                    0.035,
                    0.035,
                    1,
                    10
                );

            const sphereGeometry =
                new THREE.SphereGeometry(
                    0.095,
                    16,
                    16
                );

            function addRung(pointA, pointB, material) {

                const direction =
                    new THREE.Vector3().subVectors(
                        pointB,
                        pointA
                    );

                const midpoint =
                    new THREE.Vector3().addVectors(
                        pointA,
                        pointB
                    ).multiplyScalar(0.5);

                const rung = new THREE.Mesh(
                    rungGeometry,
                    material
                );

                rung.position.copy(midpoint);

                rung.scale.y = direction.length();

                rung.quaternion.setFromUnitVectors(
                    new THREE.Vector3(0, 1, 0),
                    direction.clone().normalize()
                );

                dna.add(rung);

                // First endpoint

                const endA = new THREE.Mesh(
                    sphereGeometry,
                    blueMaterial
                );

                endA.position.copy(pointA);
                dna.add(endA);

                // Second endpoint

                const endB = new THREE.Mesh(
                    sphereGeometry,
                    pinkMaterial
                );

                endB.position.copy(pointB);
                dna.add(endB);
            }

            const rungCount = 42;

            for (let i = 0; i < rungCount; i++) {

                const t = i / (rungCount - 1);

                const angle =
                    t * Math.PI * 2 * turns;

                const y =
                    modelHeight * (t - 0.5);

                const pointA = new THREE.Vector3(
                    radius * Math.cos(angle),
                    y,
                    radius * Math.sin(angle)
                );

                const pointB = new THREE.Vector3(
                    radius * Math.cos(angle + Math.PI),
                    y,
                    radius * Math.sin(angle + Math.PI)
                );

                addRung(
                    pointA,
                    pointB,
                    rungMaterials[i % 2]
                );
            }

            // MODEL POSITION

            dna.rotation.z = 0.12;

            // ANIMATION

            function animate() {

                requestAnimationFrame(animate);

                // Continuous 360-degree rotation

                dna.rotation.y += 0.008;

                // Gentle secondary movement

                dna.rotation.x =
                    Math.sin(Date.now() * 0.0004) * 0.12;

                renderer.render(scene, camera);
            }

            animate();

            // RESPONSIVE RESIZE

            window.addEventListener("resize", () => {

                const width = container.clientWidth;
                const height = container.clientHeight;

                camera.aspect = width / height;
                camera.updateProjectionMatrix();

                renderer.setSize(width, height);
            });

        }

        </script>

    </body>
    </html>
    """

    components.html(
        dna_html,
        height=440,
        scrolling=False
    )


# ============================================================
# COMMON UI
# ============================================================

def page_header(title):

    st.markdown(f"""
    <div class="topbar">
        <div class="topbar-title">{title}</div>
        <div class="prototype-tag">
            ⚗ RESEARCH PROTOTYPE
        </div>
    </div>
    """, unsafe_allow_html=True)


def page_footer():

    st.markdown("""
    <div class="footer">
        <b>RESISTSCAN</b> · NCBI AMRFinderPlus
        · Genomic Intelligence Platform

        <br><br>

        Research prototype only.
        Not intended for clinical diagnosis.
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
        col.metric(label, f"{value:,}")

    genes = report["gene_results"]
    points = report["point_results"]

    summary = report["antibiotic_summary"].copy()

    summary = summary.rename(columns={
        "antibiotic_class": "Antibiotic class",
        "class": "Antibiotic class",
        "subclass": "Subclass",
        "supporting_markers": "Supporting markers",
        "highest_confidence": "Highest confidence",
        "marker_count": "Marker count"
    })

    st.markdown("""
    <div class="explain-panel">
        <h3>Understanding your report</h3>

        This report summarizes the results of screening
        your uploaded bacterial genome for known
        antimicrobial resistance markers.

        <ul>
            <li>
                <b>Gene matches:</b> Candidate resistance-associated
                genes identified in the genome.
            </li>

            <li>
                <b>Mutation loci:</b> Genetic loci associated
                with known resistance mechanisms.
            </li>

            <li>
                <b>Antibiotic classes:</b> Antibiotic groups
                linked to detected candidate markers.
            </li>
        </ul>

        These findings are genetic evidence, not confirmation
        of clinical antibiotic susceptibility. Laboratory
        testing is required for clinical decisions.
    </div>
    """, unsafe_allow_html=True)

    # ANTIBIOTIC SUMMARY

    st.divider()

    st.subheader("Antibiotic classes potentially affected")

    if not summary.empty:

        st.dataframe(
            summary,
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
                font_color="#EDEAFF",
                title_font_color="#C4B5FD"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    else:

        st.info("No antibiotic classes were flagged.")

    # GENE RESULTS

    st.divider()

    st.subheader("Candidate resistance gene markers")

    if not genes.empty:

        st.dataframe(
            genes,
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

    # POINT MUTATIONS

    st.divider()

    st.subheader("Point-mutation resistance loci")

    if not points.empty:

        st.dataframe(
            points,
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

    # HTML REPORT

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


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("""
    <div style="padding:8px 4px 20px">
        <div class="brand-logo">
            🧬 RESIST<span>SCAN</span>
        </div>

        <div class="brand-subtitle">
            GENOMIC ANALYSIS PLATFORM
        </div>
    </div>
    """, unsafe_allow_html=True)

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

    st.markdown("""
    <div class="status-card">
        ● &nbsp; Interface Ready
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.report is not None:
        st.success("Analysis available")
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

    page_header("Genomic Intelligence Dashboard")

    left, right = st.columns(
        [1.45, 1],
        vertical_alignment="center"
    )

    with left:

        st.markdown("""
        <div class="hero">
            <div class="hero-content">

                <div class="hero-kicker">
                    GENOMIC ANALYSIS PLATFORM
                </div>

                <h1 class="hero-title">
                    RESIST<span>SCAN</span>
                </h1>

                <div class="hero-description">
                    Analyze bacterial genome sequences and identify
                    candidate antimicrobial resistance markers using
                    NCBI AMRFinderPlus.
                </div>

                <div class="hero-pills">
                    <div class="hero-pill">
                        🧬 AMR Detection
                    </div>

                    <div class="hero-pill">
                        ▤ FASTA Analysis
                    </div>

                    <div class="hero-pill">
                        ⚙ Organism Screening
                    </div>
                </div>

            </div>
        </div>
        """, unsafe_allow_html=True)

    with right:

        dna_animation()

    st.write("")

    st.markdown(
        '<div class="kicker">PLATFORM CAPABILITIES</div>',
        unsafe_allow_html=True
    )

    st.title("Your genomic analysis workspace")

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("""
        <div class="card">
            <h2>🧬</h2>
            <h3>Genome Screening</h3>
            <p>
                Upload bacterial genome sequences
                in FASTA format for analysis.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c2:

        st.markdown("""
        <div class="card">
            <h2>🔬</h2>
            <h3>Candidate AMR Markers</h3>
            <p>
                Explore candidate acquired resistance genes
                and applicable point-mutation findings.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c3:

        st.markdown("""
        <div class="card">
            <h2>📄</h2>
            <h3>Research Reports</h3>
            <p>
                Review genomic findings and download
                analysis reports.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown("""
    <div class="explain-panel">
        <h3>Research-focused genomic screening</h3>

        ResistScan helps explore antimicrobial resistance
        markers in bacterial genome sequences.

        Its results represent candidate genetic evidence
        and must not be interpreted as clinical
        antibiotic susceptibility results.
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

    st.markdown(
        '<div class="kicker">01 / INPUT</div>',
        unsafe_allow_html=True
    )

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

    page_footer()


# ============================================================
# ABOUT PAGE
# ============================================================

elif st.session_state.page == "About":

    page_header("About ResistScan")

    st.markdown(
        '<div class="kicker">03 / PROJECT</div>',
        unsafe_allow_html=True
    )

    st.title("About the platform")

    st.write(
        "ResistScan is a research prototype that screens "
        "bacterial genomic FASTA sequences using "
        "NCBI AMRFinderPlus."
    )

    st.subheader("Main features")

    c1, c2 = st.columns(2)

    with c1:

        st.markdown("""
        <div class="card">
            <h3>🧬 Genome screening</h3>
            <p>
                Upload bacterial genome sequences
                in FASTA format.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c2:

        st.markdown("""
        <div class="card">
            <h3>🔬 Resistance markers</h3>
            <p>
                Explore candidate acquired resistance genes
                and applicable point mutations.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    c3, c4 = st.columns(2)

    with c3:

        st.markdown("""
        <div class="card">
            <h3>📊 Data exploration</h3>
            <p>
                Review genome statistics, marker tables
                and antibiotic class associations.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with c4:

        st.markdown("""
        <div class="card">
            <h3>📄 Research reports</h3>
            <p>
                Export gene matches, mutation results
                and complete HTML reports.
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
    - **3D visualization:** Three.js
    - **Input format:** FASTA
    """)

    st.warning(
        "ResistScan is not a clinical diagnostic tool. "
        "Detection of a genetic marker does not establish "
        "phenotypic antibiotic resistance or predict treatment "
        "outcome. Appropriate laboratory validation is required."
    )

    page_footer()


# ============================================================
# END OF APPLICATION
# ============================================================
