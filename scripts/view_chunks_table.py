# scripts/view_chunks_table.py

import json
from pathlib import Path


def render_table(rows: list, headers: list, col_widths: list):
    """Renders a clean ASCII table in the terminal."""
    border = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
    header_str = "|" + "|".join(f" {h:<{col_widths[i]}} " for i, h in enumerate(headers)) + "|"
    
    print(border)
    print(header_str)
    print(border.replace("-", "="))

    for row in rows:
        row_str = "|" + "|".join(f" {str(val):<{col_widths[i]}} " for i, val in enumerate(row)) + "|"
        print(row_str)

    print(border)


def display_chunks_table(output_dir: str = "output", max_rows: int = 15):
    out_path = Path(output_dir)
    chunks_files = list(out_path.glob("*_chunks.json"))

    if not chunks_files:
        print(f"No '*_chunks.json' files found in '{out_path.resolve()}'.")
        return

    for file_path in chunks_files:
        print(f"\nTABLE VIEW: {file_path.name}")
        with open(file_path, "r", encoding="utf-8") as f:
            chunks = json.load(f)

        if not chunks:
            print("  (Empty file)")
            continue

        headers = ["#", "Chunk ID", "Page", "Words", "Snippet Preview"]
        col_widths = [4, 28, 6, 7, 50]

        table_rows = []
        for i, chunk in enumerate(chunks[:max_rows], 1):
            chunk_id = chunk.get("chunk_id", f"c{i}")
            if len(chunk_id) > 28:
                chunk_id = "..." + chunk_id[-25:]

            page = str(chunk.get("page_number", "-"))
            words = str(chunk.get("word_count", "-"))
            
            # Sanitize content for one-line display
            raw_content = chunk.get("content", "").replace("\n", " ").strip()
            snippet = (raw_content[:47] + "...") if len(raw_content) > 50 else raw_content

            table_rows.append([i, chunk_id, page, words, snippet])

        render_table(table_rows, headers, col_widths)
        print(f"Showing {min(len(chunks), max_rows)} of {len(chunks)} total chunks.")


if __name__ == "__main__":
    # Adjust max_rows if you want to display more rows
    display_chunks_table(max_rows=15)