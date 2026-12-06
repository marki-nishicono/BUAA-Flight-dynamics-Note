#!/usr/bin/env python3
"""Verify the V0.99 release against an independent, temporary XeLaTeX/Biber build.

Run python3 scripts/verify_full_project.py. Requires XeLaTeX, Biber and Poppler.
The delivered PDF is read only. Use --tex-bin to select a TeX installation.
"""

import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import verify_ch1_5_text as legacy

ROOT = legacy.ROOT
JOB = "飞行力学"
PDF = ROOT / f"{JOB} V0.99.pdf"
TEX_BIN = Path("/tmp/flight-layout-3o25tY/texlive/bin/x86_64-linux")
# Class and bibliography from the pre-refactor protected.sha256 inventory.
PROTECTED = {
    "elegantbook.cls": "9791679f528b3886e8f736f0ca13fad43fd42cf44187df28d9b3f326d9a4c753",
    "reference.bib": "0581994f7803ddd05eb73178d0a1a04b4a4205e4902978c4cad0fde4069d5e63",
    "飞行力学 V0.9.pdf": "837f22a89e566a0dedd53f5847c99f1002d0d8ed58e7577b56771881d40228c7",
    "archive/v0.9_after_ch05.tex": "89b591727105ea7a0fec91c0899fda9c9efcf9a6f95887406a02b8a8fa43e529",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_redraws(manifest):
    section = manifest.partition("## Chapter 5 schematic redraws\n")[2].partition("\n## ")[0]
    generator = "scripts/redraw_ch05_schematics.py"
    if f"](../{generator})" not in section or not (ROOT / generator).is_file():
        raise ValueError("Missing Chapter 5 generator or manifest link")
    for name, size in legacy.REDRAWN.items():
        live = ROOT / "figures/ch05" / name
        original = ROOT / "figures/archive_ch05_originals" / name
        w, h = size
        row = (f"| [{name}](ch05/{name}) | {w} × {h} | `{digest(live)}` | "
               f"[original](archive_ch05_originals/{name}) | `{digest(original)}` |")
        if section.splitlines().count(row) != 1:
            raise ValueError(f"Invalid Chapter 5 provenance: {name}")
        with live.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"Invalid PNG signature: {name}")
            scale = None
            while True:
                length, kind = struct.unpack(">I4s", stream.read(8))
                if kind == b"IHDR":
                    if struct.unpack(">II", stream.read(8)) != size:
                        raise ValueError(f"Unexpected dimensions: {name}")
                    stream.seek(length - 8, 1)
                elif kind == b"pHYs":
                    scale = struct.unpack(">IIB", stream.read(length))
                elif kind == b"IDAT":
                    break
                else:
                    stream.seek(length, 1)
                stream.seek(4, 1)  # CRC
            if scale != (11811, 11811, 1):
                raise ValueError(f"Unexpected print resolution: {name}")
    print("PASS  Seven 300 dpi Chapter 5 redraws match dimensions, hashes and linked originals.")


def check_sources(backup):
    for name, expected in PROTECTED.items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"SHA-256 mismatch: {name}")
    print("PASS  Class, bibliography, archived excerpt and V0.9 PDF match their SHA-256 baselines.")
    if backup is not None:
        archive = (ROOT / "archive/v0.9_after_ch05.tex").read_bytes()
        original_tail = b"".join(backup.read_bytes().splitlines(keepends=True)[1880:])
        if archive.partition(b"\n")[2] != original_tail:
            raise ValueError("The V0.9 archive excerpt differs from the original tail.")
    files = sorted(ROOT.rglob("*.tex"))
    for path in files:
        source = path.read_text()
        if "**" in source:
            raise ValueError(f"{path.relative_to(ROOT)} contains a Markdown ** marker")
        legacy.environments(path.relative_to(ROOT), legacy.uncomment(source))
    print(f"PASS  All {len(files)} TeX files have balanced environments and zero Markdown ** markers.")

    manifest = (ROOT / "figures/README_manifest.md").read_text()
    check_redraws(manifest)
    additions = manifest.partition("## V1.0 additions\n")[2]
    listed = re.findall(r"^\|[^|\n]+\| `(figures/ch\d+/[^|`\n]+\.png)` \|", additions, re.M)
    if len(set(listed)) != 20 or len(listed) != 20:
        raise ValueError("Expected 20 distinct chapter graphics in the V1.0 additions table.")
    old_chapter_paths = {p for p in legacy.manifest() if p.startswith("figures/ch")}
    master = legacy.uncomment((ROOT / f"{JOB}.tex").read_text())
    inputs = legacy.INPUT.findall(master)
    expected = ["preamble", *["chapters/" + section for section, _, _ in legacy.SECTIONS],
                "chapters/ch06_dynamic_stability", "chapters/ch07_control_stability"]
    if inputs != expected:
        raise ValueError("Master inputs or chapter order differ.")
    book = "\n".join([master, *(legacy.uncomment((ROOT / f"{name}.tex").read_text()) for name in inputs)])
    images = legacy.GRAPHIC.findall(book)
    common = re.findall(r"\\(?:cover|logo)\{([^{}]+)\}", master)
    if common != ["figures/common/logo-blue.png", "figures/common/cover1.png"]:
        raise ValueError("Unexpected cover or logo path.")
    for path in images + common:
        if not (ROOT / path).is_file():
            raise ValueError(f"Missing graphic: {path}")
    if (len(images) != 73 or set(images) != old_chapter_paths | set(listed)
            or set(listed) & old_chapter_paths):
        raise ValueError("Chapter graphics differ from the 53 original assets and 20 additions.")
    print("PASS  All 73 chapter graphics and both cover assets exist.")
    labels = legacy.LABEL.findall(book)
    if len(set(labels)) != len(labels) or set(legacy.REF.findall(book)) - set(labels):
        raise ValueError("Duplicate label or unresolved reference in the active TeX sources.")
    for label, caption in (("c_f", "速度特性曲线"), ("deltaeplot", "最终趋于同一条曲线")):
        if not re.search(r"\\caption\{" + caption + r"\}\s*\\label\{" + label + r"\}", book):
            raise ValueError(f"Misplaced figure label: {label}")


def run(command, cwd, env=None):
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True)
    if result.returncode or b"Syntax Error" in result.stderr:
        detail = (result.stdout[-2000:] + result.stderr[-2000:]).decode(errors="replace")
        raise ValueError(f"{command[0]} failed:\n{detail}")
    return result.stdout


def rebuild(work, tex_bin):
    master = ROOT / f"{JOB}.tex"
    inputs = legacy.INPUT.findall(legacy.uncomment(master.read_text()))
    for name in [master.name, "reference.bib", "elegantbook.cls", "figures", "image",
                 *(name + ".tex" for name in inputs)]:
        link = work / name
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(ROOT / name)
    env = os.environ.copy()
    if tex_bin:
        env["PATH"] = str(tex_bin) + os.pathsep + env["PATH"]
    engine = ["xelatex", "-halt-on-error", "-file-line-error",
              "-interaction=nonstopmode", master.name]
    run(engine, work, env)
    run(["biber", JOB], work, env)
    previous = None
    for number in range(2, 9):
        run(engine, work, env)
        state = [digest(work / f"{JOB}.{ext}") for ext in ("aux", "toc", "out", "bcf", "bbl")]
        if state == previous:
            break
        previous = state
    else:
        raise ValueError("Auxiliary files did not converge in eight XeLaTeX passes.")

    log = (work / f"{JOB}.log").read_text()
    # TeX wraps diagnostics at max_print_line, including in the middle of a word.
    joined = log.replace("\n", "")
    problems = [
        r"(?:Reference|Citation) [`'][^']+'[^.]*?undefined",
        r"(?:undefined references|multiply[- ]defined|Label\(s\) may have changed)",
        r"(?:Please \(re\)run Biber|Rerun to get|rerun LaTeX)",
        r"Overfull \\[hv]box", r"Missing character", r"(?:LaTeX|Package \S+) Error:",
    ]
    for pattern in problems:
        if match := re.search(pattern, joined, re.I):
            raise ValueError(f"Final XeLaTeX log: {match[0]}")
    if re.search(r"^!", log, re.M):
        raise ValueError("TeX error in final log")
    print(f"PASS  {number} XeLaTeX passes and Biber. TOC, labels and bookmarks converged.")
    print("PASS  Final log has zero errors, unresolved references, duplicate labels, overfull boxes and missing characters.")


def rendered_hash(pdf):
    # Compare every page while ignoring creation dates and PDF trailer IDs.
    h = hashlib.sha256()
    with tempfile.TemporaryFile() as err:
        with subprocess.Popen(["pdftoppm", "-r", "96", str(pdf)],
                              stdout=subprocess.PIPE, stderr=err) as proc:
            for block in iter(lambda: proc.stdout.read(1024 * 1024), b""):
                h.update(block)
            if proc.wait() or err.tell():
                err.seek(0)
                raise ValueError(f"Rendering {pdf.name}: {err.read().decode(errors='replace')}")
    return h.digest()


def check_pdf(work):
    rebuilt = work / f"{JOB}.pdf"
    info = run(["pdfinfo", PDF], work).decode()
    count = int(re.search(r"^Pages:\s+(\d+)$", info, re.M)[1])
    text = run(["pdftotext", "-layout", PDF, "-"], work)
    if b"??" in text or text != run(["pdftotext", "-layout", rebuilt, "-"], work):
        raise ValueError("Unresolved ?? or extracted text differs from the fresh build")
    pages = text.decode().rstrip("\f").split("\f")
    if len(pages) != count:
        raise ValueError("Extracted page count differs from PDF metadata")
    cover = pages[0].splitlines()
    if "版本：0.99" not in cover or "时间：2026/12/25" not in cover:
        raise ValueError("Incorrect release version or date on the cover")
    for page, heading, date in zip(pages[1:3], ("Version0.99前言", "Version0.9前言"),
                                   ("2026.12.25", "2023年12月25日"), strict=True):
        lines = [legacy.compact(line) for line in page.splitlines() if line.strip()]
        if lines[0] != heading or date not in lines:
            raise ValueError(f"Incorrect heading or signature date for {heading}")
    dests = run(["pdfinfo", "-dests", PDF], work)
    if dests != run(["pdfinfo", "-dests", rebuilt], work):
        raise ValueError("PDF navigation destinations differ from the fresh build")
    if digest(rebuilt) != digest(PDF) and rendered_hash(rebuilt) != rendered_hash(PDF):
        raise ValueError("Rendered pages differ from the fresh build")

    toc = (work / f"{JOB}.toc").read_text()
    entries = re.findall(r"^\\contentsline\s*\{chapter\}\{\\numberline\s*\{([^}]+)\}"
                         r"([^}]+)\}\{(\d+)\}\{chapter\.(\d+)\}", toc, re.M)
    if [n for _, _, _, n in entries] != list("1234567"):
        raise ValueError("Expected seven numbered chapter entries in the TOC")
    anchors = {name: int(page) for page, name in re.findall(
        r'^\s*(\d+)\s+\[[^\]]*\]\s+"([^"]+)"', dests.decode(), re.M)}
    print(f"PASS  Valid {count}-page PDF. Page images, text and destinations match the fresh build.")
    print("      Chapter    TOC page    PDF page")
    for number, title, page, n in entries:
        physical = anchors.get(f"chapter.{n}")
        if not physical or physical >= count:
            raise ValueError(f"Invalid destination for chapter {n}")
        heading = pages[physical - 1].strip().splitlines()[0]
        # ElegantBook suppresses the opening footer; the following page carries it.
        if (legacy.compact(heading) != legacy.compact(number + title)
                or pages[physical].split()[-1] != str(int(page) + 1)):
            raise ValueError(f"Chapter {n}: TOC title or folio disagrees with the PDF")
        print(f"      {n:>7}    {page:>8}    {physical:>8}")
    last_ch2 = pages[anchors["chapter.3"] - 2]
    # Exclude the running header and the folio from the two-line orphan check.
    body = [line for line in last_ch2.splitlines() if line.strip()][1:-1]
    if len(body) <= 2:
        raise ValueError("Chapter 2 ends on an orphan page")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, help="Also compare the archive to an original V0.9 TeX backup")
    parser.add_argument("--tex-bin", type=Path, default=TEX_BIN if TEX_BIN.is_dir() else None)
    args = parser.parse_args()
    check_sources(args.backup)
    if not PDF.is_file():
        raise ValueError(f"Missing release: {PDF.name}")
    with tempfile.TemporaryDirectory(prefix="flight-verify-") as directory:
        work = Path(directory)
        rebuild(work, args.tex_bin)
        check_pdf(work)
    print("PASS  Full project verification complete.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"FAIL  {error}")
