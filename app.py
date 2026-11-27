
import streamlit as st
import re

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="ResistScan | AMR Intelligence",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------
# CUSTOM DESIGN
# ---------------------------------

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
    margin-bottom: 10px;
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
    min-height: 115px;
}

.metric-title {
    color: #8FA7BC;
    font-size: 13px;
}

.metric-value {
    color: #EAF5FF;
    font-size: 23px;
    font-weight: 700;
    margin-top: 10px;
}

.section-label {
    color: #39D6BE;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.5px;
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


# ---------------------------------
# SIDEBAR
# ---------------------------------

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
        ]
    )

    st.divider()

    st.markdown("### PROJECT STATUS")

    st.markdown("🟢 Interface: Active")
    st.markdown("🟡 CARD integration: Pending")
    st.markdown("🟡 AI integration: Pending")

    st.divider()

    st.caption("BIOFORGE HACKATHON 2026")
    st.caption("Team: Byte-me-Biology")


# ---------------------------------
# DASHBOARD
# ---------------------------------

if page == "Dashboard":

    st.markdown("""
    <div class="hero">
        <div class="eyebrow">ANTIMICROBIAL RESISTANCE INTELLIGENCE</div>
        <h1>Understand resistance.<br>Make data clearer.</h1>
        <p>
        An AI-assisted platform designed to identify
        known antimicrobial resistance genes and
        translate complex biological findings into
        understandable insights.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Platform Overview")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-title">BIOLOGICAL DATABASE</div>
            <div class="metric-value">CARD</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-title">ANALYSIS ENGINE</div>
            <div class="metric-value">RGI</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-title">AI EXPLANATIONS</div>
            <div class="metric-value">Planned</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown("### Explore ResistScan")

    c1, c2 = st.columns(2)

    with c1:
        st.markdown("""
        <div class="info-card">
            <h3>🧬 Gene Identification</h3>
            <p>Identify known antimicrobial resistance
            genes from bacterial genetic information.</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="info-card">
            <h3>🧠 AI Interpretation</h3>
            <p>Convert complex biological findings
            into simple, understandable explanations.</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    if st.button("Start New Analysis →", use_container_width=True):
        st.session_state["navigation"] = "New Analysis"
        st.rerun()


# ---------------------------------
# NEW ANALYSIS
# ---------------------------------

elif page == "New Analysis":

    st.markdown("## 🧬 New Resistance Analysis")

    st.write(
        "Provide bacterial genetic information "
        "to prepare it for resistance analysis."
    )

    input_type = st.radio(
        "Choose your input type",
        [
            "DNA Sequence (FASTA)",
            "Resistance Gene List"
        ],
        horizontal=True
    )

    uploaded_file = st.file_uploader(
        "Upload biological data",
        type=["fasta", "fa", "fna", "txt", "csv"]
    )

    pasted_data = st.text_area(
        "Or paste your data here",
        height=180,
        placeholder=(
            ">sample_sequence\n"
            "ATGCGTACGTAGCTAGCTAG..."
            if input_type == "DNA Sequence (FASTA)"
            else "blaTEM, mecA, vanA..."
        )
    )

    if st.button("Validate Input →", use_container_width=True):

        data = pasted_data.strip()

        if uploaded_file is not None:
            try:
                file_data = uploaded_file.getvalue().decode("utf-8")
                data = file_data.strip()
            except UnicodeDecodeError:
                data = ""

        if not data:
            st.error("Please upload a file or enter data.")

        elif input_type == "DNA Sequence (FASTA)":

            lines = data.splitlines()
            sequence_lines = [
                line.strip()
                for line in lines
                if line.strip() and not line.strip().startswith(">")
            ]

            sequence = "".join(sequence_lines).upper()

            valid_dna = bool(sequence) and all(
                char in "ACGTRYSWKMBDHVN" for char in sequence
            )

            has_header = any(
                line.strip().startswith(">")
                for line in lines
            )

            if not valid_dna:
                st.error("Invalid DNA sequence. Check the nucleotide characters.")

            elif uploaded_file is not None and not has_header:
                st.error("Uploaded DNA files must contain a FASTA header starting with >.")

            else:
                st.success("DNA sequence format validation successful!")

                st.metric("Sequence Length", f"{len(sequence):,} bp")

                st.info(
                    "Input validated successfully. "
                    "Resistance gene identification is not yet connected."
                )

        else:

            genes = [
                gene.strip()
                for gene in re.split(r"[,;\n]+", data)
                if gene.strip()
            ]

            if not genes:
                st.error("Please enter at least one gene.")

            elif any(not re.fullmatch(r"[A-Za-z0-9_.-]+", g) for g in genes):
                st.error("Check your gene list. Some entries contain invalid characters.")

            else:
                st.success("Gene list format validation successful!")

                st.write("### Submitted genes")

                st.write(", ".join(genes))

                st.info(
                    "Input validated successfully. "
                    "CARD-based gene interpretation is coming next."
                )

    st.divider()

    st.warning(
        "This version only validates input formats. "
        "It does not identify resistance genes or recommend antibiotics yet."
    )


# ---------------------------------
# ABOUT PAGE
# ---------------------------------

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

    st.markdown("### Our Technology")

    st.markdown("""
    - **Python:** Core programming language.
    - **Streamlit:** Interactive web interface.
    - **CARD:** Antibiotic resistance reference database.
    - **RGI:** Resistance Gene Identifier.
    - **AI:** Natural-language interpretation of analysis results.
    """)

    st.divider()

    st.markdown("### Important Disclaimer")

    st.write("""
    ResistScan is intended as a research and decision-support
    tool. It does not replace laboratory culture and
    antimicrobial susceptibility testing.
    """)


# ---------------------------------
# FOOTER
# ---------------------------------

st.markdown("""
<div class="footer">
    RESISTSCAN | BIOFORGE HACKATHON 2026
    <br><br>
    Making antimicrobial resistance information easier to understand.
</div>
""", unsafe_allow_html=True)
