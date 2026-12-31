# tests/test_document_loader.py

from pathlib import Path
from app.ingestion.document_loader import DocumentLoader


def test_single_file(file_path: str, output_folder: Path):
    loader = DocumentLoader()
    src_path = Path(file_path)

    print(f"\n--> Testing document: {src_path.resolve()}")

    if not src_path.exists():
        print(f"File not found: {src_path}")
        return

    try:
        # Define output JSON destination
        output_json_path = output_folder / f"{src_path.stem}_extracted.json"

        # Extract and save automatically to the output JSON path
        result_dict = loader.load_as_json(
            file_input=str(src_path),
            as_string=False,
            output_path=output_json_path
        )
        meta = result_dict["metadata"]

        print(f"Format:       {meta['file_format'].upper()}")
        print(f"Doc ID:       {meta.get('document_id')}")
        print(f"Size:         {meta['file_size_bytes']} bytes")
        print(f"Total Pages:  {meta['total_pages']}")
        print(f"Total Words:  {meta['total_words']}")
        print(f"Characters:   {meta['total_characters']}")
        print(f"JSON Saved:   {output_json_path.resolve()} (Exists: {output_json_path.exists()})")

    except ValueError as ve:
        print(f"Validation Rejected as expected: {ve}")
    except Exception as e:
        print(f"Failed to process file: {e}")


if __name__ == "__main__":
    output_dir = Path("output")

    test_files = [
        #r"D:\projects\Group-project\ipc.pdf",
         #r"D:\projects\Group-project\ajay.docx",
        r"D:\projects\Group-project\table.png",
        # r"D:\projects\Group-project\notes.txt",
    ]

    for file in test_files:
        test_single_file(file, output_folder=output_dir)