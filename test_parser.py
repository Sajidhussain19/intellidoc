# test_parser.py
from parser import parse_document, get_document_summary_stats

# Test with NASA handbook
# Make sure you have it in the data/ folder
file_path = "data/nasa_handbook.pdf"

print("Starting parse test...")
blocks = parse_document(file_path)

# Show stats
stats = get_document_summary_stats(blocks)
print("\nDocument Stats:")
print(f"  Pages:    {stats['total_pages']}")
print(f"  Blocks:   {stats['total_blocks']}")
print(f"  Headings: {stats['total_headings']}")
print(f"  Sections: {stats['total_sections']}")
print(f"  Words:    {stats['total_words']:,}")

# Show first 5 blocks
print("\nFirst 5 blocks:")
for block in blocks[:5]:
    print(f"\n  Block {block.block_index}")
    print(f"  Page:    {block.page_number}")
    print(f"  Heading: {block.is_heading}")
    print(f"  Section: {block.section_number}")
    print(f"  Title:   {block.section_title}")
    print(f"  Text:    {block.text[:100]}...")

# Show first 5 detected headings
print("\nFirst 5 headings found:")
headings = [b for b in blocks if b.is_heading]
for h in headings[:5]:
    print(f"  Page {h.page_number}: [{h.section_number}] {h.text[:80]}")