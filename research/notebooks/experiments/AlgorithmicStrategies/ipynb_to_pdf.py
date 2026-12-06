import subprocess
import sys
from pathlib import Path


def convert_ipynb_to_pdf(notebook_path):

    notebook = Path(notebook_path)

    if not notebook.exists():
        print(f"[ERROR] Notebook not found: {notebook}")
        sys.exit(1)

    pdf_file = notebook.with_suffix(".pdf")
    html_file = notebook.with_suffix(".html")

    # overwrite existing files
    if pdf_file.exists():
        print(f"[INFO] Removing existing PDF: {pdf_file}")
        pdf_file.unlink()

    if html_file.exists():
        html_file.unlink()

    print(f"[INFO] Converting notebook → PDF: {notebook}")

    cmd = [
        "jupyter",
        "nbconvert",
        str(notebook),
        "--to",
        "pdf",
        "--log-level=ERROR",
        "--TemplateExporter.exclude_input_prompt=True",
        "--TemplateExporter.exclude_output_prompt=True"
    ]

    try:

        subprocess.run(cmd, check=True)

        if pdf_file.exists():
            print(f"[SUCCESS] PDF created: {pdf_file}")
            return

    except subprocess.CalledProcessError:

        print("[WARNING] Direct PDF conversion failed. Falling back to HTML...")

    # fallback conversion
    subprocess.run([
        "jupyter",
        "nbconvert",
        str(notebook),
        "--to",
        "html",
        "--log-level=ERROR"
    ])

    print(f"[INFO] HTML generated instead: {html_file}")
    print("Open HTML and print → Save as PDF for best formatting.")


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Usage: python ipynb_to_pdf.py notebook.ipynb")
        sys.exit(1)

    convert_ipynb_to_pdf(sys.argv[1])