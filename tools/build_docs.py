#!/usr/bin/env python3
"""Markdown kaynaklarından PDF dokümanları üretir.

Kullanım:
    .venv/bin/python tools/build_docs.py            # tüm dokümanlar
    .venv/bin/python tools/build_docs.py SRS        # adında "SRS" geçenler

Akış: diagrams/*.dot -> SVG (Graphviz), *.md -> HTML (python-markdown) -> PDF (Chrome headless).
Her klasörün kaynakları <klasör>/src altında, PDF'leri klasörün kendisindedir.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doc_tables  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Her NN_Klasör/src altındaki Markdown kaynakları NN_Klasör/ altına PDF olarak üretilir.
TARGETS = sorted(p.parent for p in ROOT.glob("[0-9][0-9]_*/src"))
CSS = Path(__file__).resolve().parent / "doc.css"
# macOS varsayılanı; Windows/Linux'ta CHROME ortam değişkeniyle Chrome/Chromium yolu verilir.
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><title>{title}</title>
<style>{css}</style></head>
<body><div class="running-title">{title}</div>{body}</body></html>"""


def build_diagrams(src: Path) -> None:
    for dot in sorted((src / "diagrams").glob("*.dot")):
        svg = dot.with_suffix(".svg")
        if not svg.exists() or svg.stat().st_mtime < dot.stat().st_mtime:
            subprocess.run(["dot", "-Tsvg", str(dot), "-o", str(svg)], check=True)
            print(f"  diagram: {svg.relative_to(ROOT)}")


def expand(text: str) -> str:
    """{{AD}} yer tutucularını doc_tables içindeki aynı adlı fonksiyonun çıktısıyla değiştirir."""
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: getattr(doc_tables, m.group(1))(), text)


def build_pdf(md_file: Path, out: Path) -> Path:
    text = expand(md_file.read_text(encoding="utf-8"))
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "toc", "attr_list", "md_in_html", "sane_lists"],
        extension_configs={"toc": {"toc_depth": "2-3", "title": "İçindekiler"}},
    )
    title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), md_file.stem)
    html = HTML_TEMPLATE.format(title=title, css=CSS.read_text(encoding="utf-8"), body=body)

    # HTML, göreli görsel yolları (diagrams/...) çözülebilsin diye kaynak klasöre yazılır.
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=md_file.parent, delete=False, encoding="utf-8") as tmp:
        tmp.write(html)
        tmp_path = Path(tmp.name)
    # Önceki sürümler ve inceleme öncesi taslaklar (ör. SRS_v0.1, SRS_v1.1_taslak)
    # inceleme kanıtı olarak ayrı klasörde tutulur.
    out_dir = out / "Review_Evidence" if "_v" in md_file.stem else out
    out_dir.mkdir(exist_ok=True)
    pdf = out_dir / f"{md_file.stem}.pdf"
    try:
        subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
             "--allow-file-access-from-files", f"--print-to-pdf={pdf}", tmp_path.as_uri()],
            check=True, capture_output=True,
        )
    finally:
        tmp_path.unlink(missing_ok=True)
    return pdf


def main() -> None:
    filters = sys.argv[1:]
    for out in TARGETS:
        src = out / "src"
        build_diagrams(src)
        for md_file in sorted(src.glob("*.md")):
            if filters and not any(f in md_file.stem for f in filters):
                continue
            print(f"  pdf: {build_pdf(md_file, out).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
