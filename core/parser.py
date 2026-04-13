# parser.py
# Extracts clean text and structure from PDF and DOCX files
# This is the foundation — everything else depends on this

import fitz          # PyMuPDF — for PDF parsing
import docx          # python-docx — for Word file parsing
import os
import re
from dataclasses import dataclass
from typing import List


# ── Data structure for a parsed page/block ──────────────
@dataclass
class ParsedBlock:
    """
    Represents one block of extracted content.
    A block is one page (PDF) or one paragraph (DOCX).

    Why dataclass?
    A dataclass is a clean way to define a structure
    that holds related data together — like a row in a table.
    Instead of a messy dictionary, we get clean attributes.
    """
    text: str               # the actual content
    page_number: int        # which page (1-indexed)
    block_index: int        # position in document
    is_heading: bool        # is this a title/heading?
    section_number: str     # e.g. "4.2.1" (empty if not found)
    section_title: str      # e.g. "The Vee Model" (empty if not found)
    source_file: str        # filename for citation


# ── Section number detector ──────────────────────────────
# Matches patterns like: 1.2, 4.2.1, 6.3.2.1
# These are the section numbers in NASA handbook
SECTION_PATTERN = re.compile(
    r'^(\d+\.){1,4}\d*\s+'
)

def detect_section_number(text: str) -> tuple:
    """
    Looks at a line of text and checks if it starts
    with a section number like '4.2.1 System Design'

    Returns: (section_number, section_title) or ("", "")

    Examples:
    '4.2 The Vee Model'  → ('4.2', 'The Vee Model')
    'Some random text'   → ('', '')
    """
    text = text.strip()
    match = SECTION_PATTERN.match(text)

    if match:
        # Split on first space after the number
        parts = text.split(None, 1)
        section_num = parts[0].rstrip('.')
        section_title = parts[1] if len(parts) > 1 else ""
        return section_num, section_title

    return "", ""


def is_heading_text(text: str, font_size: float = None) -> bool:
    """
    Decides if a piece of text is a heading.

    We check two things:
    1. Does it start with a section number? (4.2, 6.3.1 etc)
    2. Is the font size larger than body text? (PDF only)
    3. Is it short (headings are usually < 100 chars)?

    Returns True if it looks like a heading.
    """
    text = text.strip()

    # Short text starting with section number = heading
    if SECTION_PATTERN.match(text) and len(text) < 150:
        return True

    # Large font size = heading (PDF specific)
    if font_size and font_size > 13:
        return True

    # All caps short text = heading
    if text.isupper() and len(text) < 100:
        return True

    return False


# ── PDF Parser ───────────────────────────────────────────
def parse_pdf(file_path: str) -> List[ParsedBlock]:
    """
    Extracts text from a PDF file page by page.
    Uses PyMuPDF (fitz) which is the best Python PDF library.

    Why page by page?
    Because page number is our citation unit.
    "See page 42" is much more useful than "somewhere in the doc".

    Returns a list of ParsedBlock objects.
    """

    blocks = []
    filename = os.path.basename(file_path)

    # Open the PDF
    # fitz.open() returns a Document object
    doc = fitz.open(file_path)

    print(f"Parsing PDF: {filename}")
    print(f"Total pages: {len(doc)}")

    for page_num in range(len(doc)):
        # Get the page object
        page = doc[page_num]

        # Extract text blocks with their positions and font sizes
        # "dict" format gives us rich information about each text block
        page_dict = page.get_text("dict")

        page_text_parts = []
        max_font_size = 0

        # Each page has blocks → lines → spans
        # span is the smallest unit — one piece of text with one font size
        for block in page_dict["blocks"]:

            # Type 0 = text block, Type 1 = image block
            if block["type"] != 0:
                continue

            for line in block["lines"]:
                line_text = ""
                line_font_size = 0

                for span in line["spans"]:
                    line_text += span["text"]
                    line_font_size = max(line_font_size, span["size"])

                if line_text.strip():
                    page_text_parts.append(
                        (line_text.strip(), line_font_size)
                    )
                    max_font_size = max(max_font_size, line_font_size)

        # Combine all text from this page
        full_page_text = "\n".join(
            [text for text, _ in page_text_parts]
        )

        # Skip empty pages
        if not full_page_text.strip():
            continue

        # Detect section number from first non-empty line
        first_line = ""
        for text, _ in page_text_parts:
            if text.strip():
                first_line = text.strip()
                break

        section_num, section_title = detect_section_number(first_line)

        # Determine if this page starts with a heading
        heading = is_heading_text(first_line, max_font_size)

        # Create the block
        block_obj = ParsedBlock(
            text=full_page_text,
            page_number=page_num + 1,  # 1-indexed (humans count from 1)
            block_index=len(blocks),
            is_heading=heading,
            section_number=section_num,
            section_title=section_title,
            source_file=filename
        )

        blocks.append(block_obj)

        # Progress indicator for large documents
        if (page_num + 1) % 50 == 0:
            print(f"  Parsed {page_num + 1}/{len(doc)} pages...")

    total_pages = len(doc)
    doc.close()
    print(f"Done. Extracted {len(blocks)} blocks from {total_pages} pages.")
    return blocks


# ── DOCX Parser ──────────────────────────────────────────
def parse_docx(file_path: str) -> List[ParsedBlock]:
    """
    Extracts text from a Word (.docx) file paragraph by paragraph.
    Uses python-docx library.

    Word documents have a clear heading hierarchy using styles:
    Heading 1, Heading 2, Heading 3 etc.
    We use these styles to detect headings accurately.

    Returns a list of ParsedBlock objects.
    """

    blocks = []
    filename = os.path.basename(file_path)

    # Open the Word document
    document = docx.Document(file_path)

    print(f"Parsing DOCX: {filename}")
    print(f"Total paragraphs: {len(document.paragraphs)}")

    # Word doesn't have real page numbers without rendering
    # We simulate page numbers — roughly 40 paragraphs per page
    PARAGRAPHS_PER_PAGE = 40
    current_page = 1
    paragraph_count = 0

    for para_idx, paragraph in enumerate(document.paragraphs):

        # Update simulated page number
        paragraph_count += 1
        if paragraph_count > PARAGRAPHS_PER_PAGE:
            current_page += 1
            paragraph_count = 0

        # Skip empty paragraphs
        text = paragraph.text.strip()
        if not text:
            continue

        # Check if this is a heading using Word's style system
        # Word styles: 'Heading 1', 'Heading 2', 'Heading 3' etc.
        style_name = paragraph.style.name if paragraph.style else ""
        is_word_heading = "Heading" in style_name

        # Also check for section numbers in text
        section_num, section_title = detect_section_number(text)
        is_section_heading = bool(section_num)

        heading = is_word_heading or is_section_heading

        block_obj = ParsedBlock(
            text=text,
            page_number=current_page,
            block_index=len(blocks),
            is_heading=heading,
            section_number=section_num,
            section_title=section_title if section_title else (
                text if is_word_heading else ""
            ),
            source_file=filename
        )

        blocks.append(block_obj)

    print(f"Done. Extracted {len(blocks)} blocks.")
    return blocks


# ── Main parse function ──────────────────────────────────
def parse_document(file_path: str) -> List[ParsedBlock]:
    """
    Main entry point. Detects file type and calls
    the right parser automatically.

    Supports: .pdf and .docx
    """

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = os.path.splitext(file_path)[1].lower()

    if extension == ".pdf":
        return parse_pdf(file_path)

    elif extension == ".docx":
        return parse_docx(file_path)

    else:
        raise ValueError(
            f"Unsupported file type: {extension}. "
            f"Only PDF and DOCX supported."
        )


# ── Summary helper ───────────────────────────────────────
def get_document_summary_stats(blocks: List[ParsedBlock]) -> dict:
    """
    Returns basic stats about a parsed document.
    Used to show the user what was extracted.
    """

    total_blocks = len(blocks)
    total_pages = max(b.page_number for b in blocks) if blocks else 0
    headings = [b for b in blocks if b.is_heading]
    total_words = sum(len(b.text.split()) for b in blocks)
    sections = [b for b in blocks if b.section_number]

    return {
        "total_blocks": total_blocks,
        "total_pages": total_pages,
        "total_headings": len(headings),
        "total_sections": len(sections),
        "total_words": total_words,
        "source_file": blocks[0].source_file if blocks else ""
    }