
import streamlit as st

from analysis.fasta_processor import analyze_fasta


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="ResistScan | AMR Intelligence",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #09111F;
    color: #E5EDF7;
}

[data-testid="stSidebar"] {
    background: #101B2B;
    border-right: 1px solid #23344B;
}

.hero {
    background: linear-gradient(120deg, #122B3C, #102033);
    border: 1px solid #24445A;
    padding: 35px;
    border-radius: 18px;
    margin-bottom: 25px;
}

.hero h1 {
    font-size: 40px;
    color: #F0F7FF;
}

.hero p {
    color: #A8BDCF;
    font-size: 16px;
}

.eyebrow {
    color: #38D6BD;
    font-weight: 700;
    letter-spacing: 2px;
    font-size: 12px;
}

.metric-card {
    background: #111F30;
    border: 1px solid #263B50;
    border-radius: 14px;
    padding: 20px;
    min-height: 110px;
}

.info-card {
    background: #111F30;
    border: 1px solid #263B50;
    border-radius: 14px;
    padding: 20px;
    min-height: 145px;
}

.footer {
    text-align: center;
    color: #8295A8;
    font-size: 12px;
    padding: 25px;
}

.stButton > button {
    background: #16B9A4;
    color: #071923;
    border: none;
    border-radius: 9px;
    font-weight: 700;
    min-height: 45px;
}

.stButton > button:hover {
    background: #35DCC3;
    color: #071923;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.markdown("## 🧬 ResistScan")

    st.caption("ANTIMICROBIAL RESISTANCE PLATFORM")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "New Analysis",
            "About ResistScan"
        ],
        key="navigation"
    )

    st.divider()

    st.markdown("### PROJECT STATUS")

    st.markdown("🟢 Dashboard: Active")
    st.markdown("🟢 FASTA Processing: Active")
    st.markdown("🟡 CARD Integration: Pending")
    st.markdown("🟡 AI Integration: Pending")

    st.divider()

    st.caption("BIOFORGE HACKATHON 2026")
    st.caption("TEAM: BYTE-ME-BIOLOGY")


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.markdown("""
    <div class="hero">

        <div class="eyebrow">
            ANTIMICROBIAL RESISTANCE INTELLIGENCE
        </div>

        <h1>
            Understand resistance.<br>
            Make data clearer.
        </h1>

        <p>
            An AI-assisted platform designed to identify
            known antimicrobial resistance genes and
            translate complex biological findings into
            understandable insights.
        </p>

    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Platform Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="metric-card">
            <p>BIOLOGICAL DATABASE</p>
            <h2>CARD</h2>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="metric-card">
            <p>ANALYSIS ENGINE</p>
            <h2>RGI</h2>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="metric-card">
            <p>AI EXPLANATIONS</p>
            <h2>Planned</h2>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown("### Explore ResistScan")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div class="info-card">
            <h3>🧬 Gene Identification</h3>
            <p>
            Identify known antimicrobial resistance
            genes from bacterial genetic information.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="info-card">
            <h3>🧠 AI Interpretation</h3>
            <p>
            Convert complex biological findings
            into simple, understandable explanations.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    if st.button(
        "Start New Analysis →",
        use_container_width=True
    ):
        st.session_state["navigation"] = "New Analysis"
        st.rerun()


# ==========================================
# NEW ANALYSIS
# ==========================================

elif page == "New Analysis":

    st.markdown("## 🧬 New Resistance Analysis")

    st.write(
        "Upload bacterial genetic information or "
        "provide a list of resistance genes."
    )

    input_type = st.radio(
        "Choose your input type",
        [
            "DNA Sequence (FASTA)",
            "Resistance Gene List"
        ],
        horizontal=True
    )

    st.divider()

    # --------------------------------------
    # DNA INPUT
    # --------------------------------------

    if input_type == "DNA Sequence (FASTA)":

        st.markdown("### Upload DNA Sequence")

        uploaded_file = st.file_uploader(
            "Upload a FASTA file",
            type=["fasta", "fa", "fna", "txt"],
            key="fasta_upload"
        )

        pasted_data = st.text_area(
            "Or paste FASTA sequence here",
            height=180,
            placeholder=(
                ">sample_bacteria\n"
                "ATGCGTACGTAGCTAGCTAGCTAGCTAG"
            )
        )

        if st.button(
            "Process DNA Sequence →",
            use_container_width=True
        ):

            data = pasted_data.strip()

            if uploaded_file is not None:

                try:
                    data = uploaded_file.getvalue().decode("utf-8")

                except UnicodeDecodeError:
                    st.error(
                        "Unable to read the uploaded file. "
                        "Please upload a valid text FASTA file."
                    )
                    data = ""

            if not data.strip():

                st.error(
                    "Please upload a FASTA file "
                    "or paste a DNA sequence."
                )

            else:

                try:

                    results = analyze_fasta(data)

                    st.success(
                        "FASTA processing completed successfully!"
                    )

                    st.markdown("### 🧬 Sequence Analysis Results")

                    total_sequences = len(results)

                    total_bases = sum(
                        result["length"] for result in results
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        st.metric(
                            "Total Sequences",
                            total_sequences
                        )

                    with col2:
                        st.metric(
                            "Total Base Pairs",
                            f"{total_bases:,}"
                        )

                    st.divider()

                    for index, result in enumerate(
                        results,
                        start=1
                    ):

                        with st.expander(
                            f"Sequence {index}: {result['header']}",
                            expanded=True
                        ):

                            col1, col2 = st.columns(2)

                            with col1:

                                st.metric(
                                    "Sequence Length",
                                    f"{result['length']:,} bp"
                                )

                            with col2:

                                gc = result["gc_content"]

                                st.metric(
                                    "GC Content",
                                    f"{gc}%"
                                    if gc is not None
                                    else "Unavailable"
                                )

                            st.text_area(
                                "Processed DNA Sequence",
                                result["sequence"],
                                height=100,
                                disabled=True,
                                key=f"sequence_{index}"
                            )

                    st.divider()

                    st.info(
                        "DNA processing is complete. "
                        "Resistance gene identification using "
                        "CARD/RGI has not yet been integrated."
                    )

                except ValueError as error:

                    st.error(
                        f"FASTA processing failed: {error}"
                    )

                except Exception as error:

                    st.error(
                        f"Unexpected processing error: {error}"
                    )


    # --------------------------------------
    # GENE LIST INPUT
    # --------------------------------------

    else:

        st.markdown("### Resistance Gene Input")

        gene_data = st.text_area(
            "Enter gene names",
            height=150,
            placeholder=(
                "blaTEM\n"
                "mecA\n"
                "vanA"
            )
        )

        if st.button(
            "Validate Gene List →",
            use_container_width=True
        ):

            if not gene_data.strip():

                st.error(
                    "Please enter at least one gene."
                )

            else:

                import re

                genes = [
                    gene.strip()
                    for gene in re.split(
                        r"[,;\n]+",
                        gene_data
                    )
                    if gene.strip()
                ]

                valid_genes = [
                    gene for gene in genes
                    if re.fullmatch(
                        r"[A-Za-z0-9_.-]+",
                        gene
                    )
                ]

                invalid_genes = [
                    gene for gene in genes
                    if gene not in valid_genes
                ]

                if invalid_genes:

                    st.error(
                        "Invalid gene entries: "
                        + ", ".join(invalid_genes)
                    )

                elif valid_genes:

                    st.success(
                        "Gene list format validation successful!"
                    )

                    st.markdown("### Submitted Genes")

                    for gene in valid_genes:
                        st.write(f"🧬 {gene}")

                    st.info(
                        "These gene names have only been "
                        "validated as input. CARD-based "
                        "interpretation is not yet connected."
                    )


# ==========================================
# ABOUT RESISTSCAN
# ==========================================

elif page == "About ResistScan":

    st.markdown("## About ResistScan")

    st.write("""
    ResistScan is an AI-assisted antimicrobial resistance
    interpretation platform.

    It aims to identify known resistance genes using
    the Comprehensive Antibiotic Resistance Database (CARD).

    The platform will translate technical biological
    findings into simple explanations and visual summaries.
    """)

    st.markdown("### Technology Stack")

    st.markdown("""
    - **Python:** Core programming language.
    - **Streamlit:** Interactive web interface.
    - **FASTA Processor:** DNA sequence processing.
    - **CARD:** Antibiotic resistance reference database.
    - **RGI:** Resistance Gene Identifier.
    - **AI:** Natural-language interpretation of analysis results.
    """)

    st.divider()

    st.markdown("### Important Disclaimer")

    st.write("""
    ResistScan is a research and decision-support prototype.

    It does not replace laboratory culture and
    antimicrobial susceptibility testing.

    Genetic predictions alone cannot establish
    clinical antibiotic susceptibility.
    """)


# ==========================================
# FOOTER
# ==========================================

st.markdown("""
<div class="footer">

    RESISTSCAN | BIOFORGE HACKATHON 2026

    <br><br>

    Making antimicrobial resistance information easier to understand.

</div>
""", unsafe_allow_html=True)
