
import random
from pathlib import Path

from amr_engine import load_metadata, load_reference_sequences
import config

OUTPUT = Path("data/resistscan_positive_control.fasta")

# Load the existing NCBI reference data
metadata, metadata_stats = load_metadata()
references, reference_stats = load_reference_sequences(metadata)

# Select one acquired AMR marker, excluding POINT loci
candidates = [
    ref for ref in references
    if ref["subtype"] != "POINT"
    and config.MIN_REFERENCE_LEN <= len(ref["sequence"]) <= 10000
]

if not candidates:
    raise RuntimeError(
        "No suitable acquired AMR reference sequence was found."
    )

# Select a real catalogued reference sequence
selected = max(candidates, key=lambda ref: len(ref["sequence"]))

random.seed(42)
flank_left = "".join(random.choices("ACGT", k=200))
flank_right = "".join(random.choices("ACGT", k=200))

test_sequence = (
    flank_left
    + selected["sequence"]
    + flank_right
)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", encoding="ascii") as file:
    file.write(
        f">ResistScan_positive_control_{selected['allele']}\n"
    )

    for i in range(0, len(test_sequence), 80):
        file.write(test_sequence[i:i + 80] + "\n")

print("\nPositive-control FASTA created!")
print("--------------------------------")
print(f"Marker: {selected['allele']}")
print(f"Gene family: {selected['gene_family']}")
print(f"Antibiotic class: {selected['class']}")
print(f"Reference length: {len(selected['sequence'])} bp")
print(f"Output: {OUTPUT}")
print("\nThis is a synthetic positive-control sequence,")
print("not a real bacterial isolate.")
