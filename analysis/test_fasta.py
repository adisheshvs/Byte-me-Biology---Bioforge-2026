
from fasta_processor import analyze_fasta

sample_data = """>sample_bacteria
ATGCGTACGTAGCTAGCTAGCTAGCTAG
"""

results = analyze_fasta(sample_data)

for result in results:
    print("Sequence:", result["header"])
    print("Length:", result["length"])
    print("GC Content:", result["gc_content"], "%")
    print("Sequence:", result["sequence"])
