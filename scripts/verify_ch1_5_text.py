#!/usr/bin/env python3
"""Compare v0.9 lines 1–1880 with the book's active inputs. Standard library only."""

import argparse
from collections import Counter
import difflib
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BACKUP = Path("/home/marki/.gemini/antigravity/brain/"
              "171382b2-717a-4083-b92e-ad37a7119535/scratch/飞行力学_v0.9_backup.tex")
SECTIONS = [
    ("frontmatter", 38, 55), ("symbols", 61, 98),
    ("ch01_centroid", 99, 595), ("ch02_rigid_body", 596, 795),
    ("ch03_flight_performance", 796, 1340),
    ("ch04_longitudinal_static", 1341, 1609), ("ch05_lateral_static", 1610, 1880),
]
# Active paths retain their original names. Only these assets have archived originals.
REDRAWN = {
    "fig05_01_vertical_tail_sideslip.png": (1320, 930),
    "fig05_03_swept_wing_sideslip.png": (1380, 960),
    "fig05_04_fuselage_sideslip.png": (1350, 900),
    "fig05_08_vertical_tail_roll.png": (2220, 930),
    "fig05_10_dihedral_sideslip.png": (1380, 930),
    "fig05_11_swept_wing_roll.png": (1380, 960),
    "fig05_14_wing_body_roll.png": (1380, 900),
}
GRAPHIC = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^{}]+)\}")
ENV = re.compile(r"\\(begin|end)\{([^{}]+)\}")
LABEL = re.compile(r"\\label\{([^{}]+)\}")
REF = re.compile(r"\\(?:ref|eqref|pageref)\{([^{}]+)\}")
INPUT = re.compile(r"\\input\{([^{}]+)\}")
# In this manuscript every display uses $$, equation or align, and inline math uses $.
MATH = re.compile(r"\\begin\{(equation\*?|align\*?)\}.*?\\end\{\1\}"
                  r"|\$\$.*?\$\$|(?<!\\)\$(?:\\.|[^$])*?\$", re.S)
COMMENT = re.compile(r"(?<!\\)((?:\\\\)*)%[^\n]*")


def uncomment(source):
    return COMMENT.sub(r"\1", source)


def compact(source):
    return re.sub(r"\s+", "", source)


def protected_text(section, source):
    """Keep the original landing heading and resume at the next peer or parent heading."""
    if section != "ch03_flight_performance":
        return source
    source = uncomment(source)
    heading = r"\subsection{降落性能}"
    if source.count(heading) != 1:
        raise ValueError("Expected one landing-performance heading")
    before, _, body = source.partition(heading)
    boundary = re.search(r"\\(?:chapter|section|subsection)\*?\s*\{", body)
    if not boundary or not body[boundary.start():].startswith(r"\section{续航性能}"):
        raise ValueError("Unexpected end of the landing-performance block")
    return before + heading + body[boundary.start():]


def canonical(source, old_paths):
    """Erase only known presentation constructs. Keep math, text groups and table cells."""
    source = uncomment(source)
    # Read each text/diagram pair in the original wrapfigure source order.
    paired = (r"\\noindent\\begin\{minipage\}\[c\]\{0\.6[4-8]\\linewidth\}(.*?)"
              r"\\end\{minipage\}\\hfill\s*"
              r"\\begin\{minipage\}\[c\]\{0\.(?:3[0-3]|29)\\linewidth\}(.*?)"
              r"\\end\{minipage\}\\par")
    source = re.sub(paired, r"\2\n\1", source, flags=re.S)
    # Ignore only the spacing and grouping commands used by the layout edits.
    # Literal groups in prose, captions, tables and mathematics remain significant.
    for command in (r"\vspace{0.35\baselineskip}", r"\enlargethispage{\baselineskip}",
                    r"\hspace*{2em}", r"\par\smallskip\begingroup\centering",
                    r"\par\endgroup\smallskip", r"\par\endgroup", r"\begingroup",
                    r"\endgroup", r"\begin{minipage}{\linewidth}"):
        source = source.replace(command, "")
    source = re.sub(r"(?m)^\\setlength\{\\(?:above|below)display(?:short)?skip\}"
                    r"\{[02]pt plus 1pt(?: minus 1pt)?\}$", "", source)
    source = source.replace(r"\setlength{\jot}{2pt}", "").replace(r"\setlength{\intextsep}{3pt}", "")
    source = source.replace(r"\end{minipage}\par", r"\end{minipage}")
    source = GRAPHIC.sub(lambda m: r"\includegraphics{" + old_paths.get(m[1], m[1]) + "}", source)
    source = source.replace(r"\captionof{figure}", r"\caption")
    # The two formerly misplaced float labels are checked separately against their captions.
    source = re.sub(r"\\label\{(?:c_f|deltaeplot)\}", "", source)
    source = re.sub(r"(\\begin\{(?:definition|theorem|proposition)\})\[([^\]]*)\]", r"\1{\2}", source)
    source = re.sub(r"(\\begin\{(?:note|remark|assumption)\})\\textbf(\{[^{}]*\})\\quad", r"\1\2", source)
    # Move the misplaced remark boundary in the reference copy to its intended location.
    source = re.sub(r"(达到此高度的快升速度的因素。)(\s*\\paragraph\*\{上升经过水平距离\}.*?)"
                    r"\\end\{remark\}", r"\1\\end{remark}\2", source, flags=re.S)
    source = re.sub(r"(?:\\\\\s*){4}(?=\\begin\{definition\}\{飞机的典型速度\})", "", source)
    source = re.sub(r"\\begin\{wrapfigure\}\[\d+\]\{r\}\{[\d.]+\\textwidth\}", "", source)
    source = re.sub(r"\\begin\{minipage\}(?:\[[bct]\])?\{[\d.]+\\(?:text|line)width\}", "", source)
    source = re.sub(r"\\begin\{(?:table|figure)\}(?:\[[!htbpH]+\])?", "", source)
    source = re.sub(r"\\begin\{tabularx\}\{\\linewidth\}\{[lcX]+\}"
                    r"|\\begin\{tabular\}\{[cXlr|]+\}", "", source)
    source = re.sub(r"\\begin\{center\}|\\end\{(?:center|figure|wrapfigure|minipage|table|tabularx?)\}", "", source)
    source = re.sub(r"\\(?:noindent|centering|hfill|toprule|midrule|bottomrule|hline|newpage)\b", "", source)
    return compact(source)


def compare(name, old, new):
    if old == new:
        return True
    # Split at syntax/punctuation boundaries for a localized, untruncated unified diff.
    def lines(s):
        return re.findall(r"\\[A-Za-z@]+|[{}&$]|[^\\{}&$。？！\n]+|.", s)
    print("\n".join(difflib.unified_diff(lines(old), lines(new), "backup/" + name,
                                         "project/" + name, lineterm="")))
    return False


def manifest():
    mapping = {}
    old_names = set()
    for line in (ROOT / "figures/README_manifest.md").read_text().splitlines():
        if not line.startswith("| `"):
            continue
        old, new, chapter, checksum = (s.strip().strip("`") for s in line.strip("|").split("|"))
        if old in old_names or new in mapping:
            raise ValueError(f"Duplicate manifest path: {line}")
        old_names.add(old)
        mapping[new] = old
        original = ROOT / new
        if new == f"figures/ch05/{original.name}" and original.name in REDRAWN:
            original = ROOT / "figures/archive_ch05_originals" / original.name
        if hashlib.sha256(original.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Image SHA-256 differs: {new}")
    # The pre-move inventory contained 68 files, including 13 unreferenced assets.
    if len(mapping) != 68:
        raise ValueError(f"Incomplete v0.9 asset manifest: {len(mapping)} of 68 paths")
    return mapping


def environments(path, source):
    stack = []
    for token in ENV.finditer(source):
        action, name = token.groups()
        if action == "begin":
            if name in {"figure", "wrapfigure", "table"} and set(stack) & {"definition", "note", "tcolorbox", "theorem", "proposition"}:
                raise ValueError(f"{path}: {name} nested in {stack}")
            stack.append(name)
        elif not stack or stack.pop() != name:
            raise ValueError(f"{path}:{source.count(chr(10), 0, token.start()) + 1}: unexpected end of {name}")
    if stack:
        raise ValueError(f"{path}: unclosed {stack}")


def verify(backup):
    original = backup.read_text().splitlines(keepends=True)[:1880]
    if len(original) != 1880:
        raise ValueError("Reference ends before line 1880")
    master = uncomment((ROOT / "飞行力学.tex").read_text())
    expected = ["preamble"] + ["chapters/" + s[0] for s in SECTIONS]
    expected.extend(["chapters/ch06_dynamic_stability", "chapters/ch07_control_stability"])
    if INPUT.findall(master) != expected:
        raise ValueError("Master inputs or chapter order differ")
    for key in ("title", "subtitle", "author", "institute", "date", "bioinfo"):
        command = re.compile(r"^\\" + key + r"\{.*$", re.M)
        if command.findall(master) != command.findall("".join(original)):
            raise ValueError(f"Metadata changed: {key}")
    paths = manifest()
    clean = True
    formula_count = 0
    for section, start, end in SECTIONS:
        old = "".join(original[start - 1:end])
        new = protected_text(section, (ROOT / "chapters" / (section + ".tex")).read_text())
        text_ok = compare(section, canonical(old, {}), canonical(new, paths))
        # Independently check raw math source, including grouping, alignment and row breaks.
        def formulas(s):
            return [m[0] for m in MATH.finditer(uncomment(s))]
        old_math, new_math = formulas(old), formulas(new)
        math_ok = old_math == new_math
        if not math_ok:
            print("\n".join(difflib.unified_diff(old_math, new_math, "backup/math", "project/math", lineterm="")))
        formula_count += len(old_math)
        clean &= text_ok and math_ok
        print(f"{section}: {'identical' if text_ok and math_ok else 'DIFF'}")
    sources = {"飞行力学.tex": master}
    for name in expected:
        sources[name] = uncomment((ROOT / (name + ".tex")).read_text())
    for path, source in sources.items():
        environments(path, source)
    book = "\n".join(sources.values())
    images = GRAPHIC.findall(book)
    common = re.findall(r"\\(?:cover|logo)\{([^{}]*)\}", master)
    for path in images + common:
        if not (ROOT / path).is_file():
            raise ValueError(f"Missing graphic: {path}")
    if common != ["figures/common/logo-blue.png", "figures/common/cover1.png"]:
        raise ValueError("Cover or logo path differs")
    labels = Counter(LABEL.findall(book))
    old_labels = Counter(LABEL.findall(uncomment("".join(original))))
    # New chapters may introduce labels of their own.
    protected = "\n".join(protected_text(s[0], sources["chapters/" + s[0]]) for s in SECTIONS)
    if old_labels != Counter(LABEL.findall(protected)) or any(n > 1 for n in labels.values()):
        raise ValueError("Missing, added or duplicated label")
    if set(REF.findall(book)) - labels.keys():
        raise ValueError("Unresolved reference")
    for label, caption in (("c_f", "速度特性曲线"), ("deltaeplot", "最终趋于同一条曲线")):
        if not re.search(r"\\caption\{" + caption + r"\}\s*\\label\{" + label + r"\}", protected):
            raise ValueError(f"Misplaced figure label: {label}")
    print(f"Manifest: {len(paths)} SHA-256 matches")
    print(f"Graphics: {len(images)} includegraphics + {len(common)} cover/logo paths exist")
    print(f"Environments: balanced in {len(sources)} active TeX files")
    print(f"References: {len(labels)} distinct labels, 0 unresolved references")
    if clean:
        print(f"PASS: empty normalized diff across 7 modules; {formula_count} math spans identical")
    return 0 if clean else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, default=BACKUP)
    try:
        sys.exit(verify(parser.parse_args().backup))
    except (ValueError, OSError) as error:
        sys.exit(f"FAIL: {error}")
