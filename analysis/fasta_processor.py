
import re

# Valid DNA nucleotide symbols (including ambiguity codes)
VALID_DNA = set("ACGTRYSWKMBDHVN")


def parse_fasta(file_content):
    """
    Read FASTA-formatted text and extract DNA sequences.
    Supports multiple sequences in one file.
    """

    records = []
    current_header = None
    current_sequence = []

    for line_number, line in enumerate(file_content.splitlines(), start=1):
        line = line.strip()

        if not line:
            continue

        if line.startswith(">"):
            # Save the previous sequence
            if current_header is not None:
                sequence = "".join(current_sequence).upper()
                records.append({
                    "header": current_header,
                    "sequence": sequence
                })

            current_header = line[1:].strip()

            if not current_header:
                raise ValueError(
                    f"Missing FASTA header at line {line_number}"
                )

            current_sequence = []

        else:
            if current_header is None:
                raise ValueError(
                    "FASTA sequence must begin with a header starting with '>'."
                )

            # Remove spaces within sequence lines
            sequence_part = re.sub(r"\s+", "", line).upper()

            if not all(base in VALID_DNA for base in sequence_part):
                raise ValueError(
                    f"Invalid DNA characters at line {line_number}"
                )

            current_sequence.append(sequence_part)

    # Save the final sequence
    if current_header is not None:
        sequence = "".join(current_sequence).upper()
        records.append({
            "header": current_header,
            "sequence": sequence
        })

    if not records:
        raise ValueError("No FASTA sequences found.")

    for record in records:
        if not record["sequence"]:
            raise ValueError(
                f"Empty sequence: {record['header']}"
            )

    return records


def calculate_gc_content(sequence):
    """
    Calculate GC percentage using only unambiguous A, C, G and T bases.
    """

    sequence = sequence.upper()
    valid_bases = [
        base for base in sequence
        if base in "ACGT"
    ]

    if not valid_bases:
        return None

    gc_count = sum(
        base in "GC" for base in valid_bases
    )

    return round(
        (gc_count / len(valid_bases)) * 100, 2
    )


def analyze_fasta(file_content):
    """
    Process FASTA data and generate basic sequence statistics.
    """

    records = parse_fasta(file_content)

    results = []

    for record in records:
        sequence = record["sequence"]

        results.append({
            "header": record["header"],
            "length": len(sequence),
            "gc_content": calculate_gc_content(sequence),
            "sequence": sequence
        })

    return results
