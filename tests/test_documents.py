"""Prove that the documents say what the code measures, in both languages.

What it does: measures, draws and builds everything again and compares it with the committed files.
Who calls it: pytest, on every push.
What it returns: nothing; a stale number, a missing translation or a dead link stops the CI.

    study()       -> docs/results.json     build() -> figures and pages, en-GB and pt-BR
    README tables -> results.json          pages   -> load nothing from outside
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Finds tables, links and addresses in the documents.
import re

# Paths work the same on all systems.
from pathlib import Path

# One test per document or language.
import pytest

# The languages of the page.
import words

# The drawings and the page.
from build_docs import build, results

# The measurements behind every number.
from study import study

# The repository is the folder above tests/.
ROOT = Path(__file__).resolve().parents[1]
# The page that people read first.
README = (ROOT / "README.md").read_text(encoding="utf-8")
# Documents in English; third-party texts are not among them.
ENGLISH = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")), *sorted((ROOT / "docs" / "adr").glob("*.md"))]
# The same documents in Portuguese.
PORTUGUESE = [ROOT / "README.pt-BR.md", *sorted((ROOT / "docs" / "pt-BR").rglob("*.md"))]
# Both pages, as files on the disk.
PAGES = [ROOT / "docs" / "index.html", ROOT / "docs" / "pt" / "index.html"]


# Lists and dictionaries hold numbers at many levels.
def numbers(value: object) -> list[object]:
    """Return all values of a nested result in a fixed order."""
    # Sorted names make both sides line up.
    if isinstance(value, dict):
        # The name goes first, so a renamed field is seen.
        return [item for name in sorted(value) for item in [name, *numbers(value[name])]]
    # Lists keep their order.
    if isinstance(value, list):
        # One flat list for the comparison.
        return [item for part in value for item in numbers(part)]
    # A number, a text or nothing.
    return [value]


# The file must be what the code measures today.
def test_the_results_file_is_not_stale() -> None:
    """Every number of docs/results.json is measured again."""
    # Measured now, and stored.
    now, stored = numbers(study()), numbers(results())
    # The same fields in the same places.
    assert len(now) == len(stored)
    # Pair by pair.
    for fresh, old in zip(now, stored, strict=True):
        # Another processor may round the fourth decimal in the other direction.
        assert fresh == (pytest.approx(old, abs=1.01e-4) if isinstance(old, float | int) else old)


# Figures and pages are committed, because GitHub cannot run Python.
@pytest.mark.parametrize("code", words.LANGUAGES)
def test_figures_and_page_are_not_stale(code: str) -> None:
    """Every SVG and both pages are what the code gives today, and every text is translated."""
    # Pages and figures as they are on the disk, before build() can write.
    folder = ROOT / "docs"
    # All committed drawings and pages of both languages.
    before = {path: path.read_text(encoding="utf-8") for path in [*folder.rglob("*.svg"), *PAGES]}
    # Everything inside the block uses this language.
    with words.language(code):
        # The texts of this language, made now.
        fresh = build(results())
    # A new figure that nobody committed is missing here.
    assert {path: before.get(path) for path in fresh} == fresh
    # An English sentence on the Portuguese page would be listed here.
    assert words.missing == []


# The first table of the README is the main result.
def test_the_results_table_of_the_readme_equals_the_results_file() -> None:
    """The same mistakes, in the same order, with the same three decimals."""
    # Rows between the header of that table and the next blank line.
    table = README.split("| Mistake | Error, mGal |\n|---|---|\n")[1].split("\n\n")[0]
    # The rows that the results file gives.
    expected = [f"| {row['mistake']} | {row['error']:.3f} |" for row in results()["mistakes"]]
    # Text against text, because people read text.
    assert table.splitlines() == expected


# The other numbers stand in sentences, so each sentence is looked up.
def test_the_other_numbers_of_the_readme_come_from_the_results_file() -> None:
    """Tide, scatter, pairs, density and the end of the table are the measured ones."""
    # All measured numbers.
    found = results()
    # Measured sources, without the density.
    names = ["reading", "altitude_bouguer", "calibration", "base", "latitude", "tide", "instrument_height"]
    # Root of the sum of squares.
    measured = sum(found["budget"][name] ** 2 for name in names) ** 0.5
    # Short names for the two parts that appear most.
    tide, loop = found["tide"], found["loop"]
    # Sentences that must be in the README, letter by letter.
    sentences = [
        # The proof of the tide.
        f"{tide['typical']} mGal typically and {tide['largest']} mGal at most, at {tide['points']}",
        # The scatter of the readings.
        f"{loop['reading_sigma']} mGal, measured at {loop['pairs']} places",
        # The budget at the summit.
        f"±{measured:.2f} mGal from all measurements, and ±{found['budget']['density']} mGal",
        # The defect at the end of the table.
        f"up to {found['beyond_table'][0]['error']:.2f} mGal off at reading 7050",
        # The rule of the field.
        f"is worth {found['constants']['per_metre']:.3f} mGal",
        # The trap of the subject.
        f"the base still closes at {found['wrong_clock_closure']:.3f}",
    ]
    # The message lists the sentences that are not true any more.
    assert [sentence for sentence in sentences if sentence not in README] == []


# The table of decision 0005 is the evidence for a changed behaviour.
def test_the_old_and_new_numbers_of_decision_0005_are_measured() -> None:
    """Fourteen meters, each with its old and its likely number."""
    # The record as text.
    record = (ROOT / "docs" / "adr" / "0005-end-of-the-calibration-table.md").read_text(encoding="utf-8")
    # One row per meter.
    for row in results()["beyond_table"]:
        # The exact row of the table.
        assert f"| {row['meter']} | {row['old']:.2f} | {row['likely']:.2f} | {row['error']:.2f} | refused |" in record


# A translation that loses a number is worse than none.
@pytest.mark.parametrize("english", ENGLISH, ids=lambda path: path.stem)
def test_both_languages_of_a_document_hold_the_same_numbers(english: Path) -> None:
    """Every document has a Portuguese version with the same numbers and the same number of headings."""
    # The README has its own name, the others their own folder.
    name = english.relative_to(ROOT / "docs") if english.parent != ROOT else Path()
    # Where the translation must be.
    other = ROOT / "docs" / "pt-BR" / name if name.parts else ROOT / "README.pt-BR.md"

    # Separators change with the language, digits do not.
    def digits(path: Path) -> list[str]:
        """Return the digit groups of a document, sorted, without links."""
        # Addresses differ between the languages.
        text = re.sub(r"\]\([^)]*\)", "]", path.read_text(encoding="utf-8"))
        # Sorted, because the order of words differs.
        return sorted(re.findall(r"\d+", text))

    # The same numbers in both.
    assert digits(other) == digits(english)

    # A lost section would also be a lost idea.
    def headings(path: Path) -> int:
        """Return the number of headings of a document."""
        # Headings start with one or more hashes.
        return len(re.findall(r"^#+ ", path.read_text(encoding="utf-8"), re.MULTILINE))

    # The same sections in both.
    assert headings(other) == headings(english)


# A reader without internet must see the whole page.
@pytest.mark.parametrize("path", PAGES, ids=["en-GB", "pt-BR"])
def test_the_page_loads_nothing_from_outside(path: Path) -> None:
    """No script, style, font, picture or frame has a web address."""
    # The committed page.
    page = path.read_text(encoding="utf-8")
    # Addresses in src are always loaded; href is loaded only in a link tag.
    assert not re.search(r"<(?:script|img|iframe|source|video|audio)[^>]+src=[\"']?(?:https?:)?//", page)
    # Style sheets and icons would come through this tag.
    assert not re.search(r"<link\b", page)
    # Fonts and pictures can hide in a style.
    assert not re.search(r"@import|url\([\"']?(?:https?:)?//", page)


# A broken link is a small lie.
@pytest.mark.parametrize("path", [*ENGLISH, *PORTUGUESE], ids=lambda path: f"{path.parent.name}-{path.stem}")
def test_every_local_link_leads_to_a_file(path: Path) -> None:
    """Links inside the repository point to files that exist."""
    # All targets of links and pictures.
    for target in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
        # Web addresses are checked by a person, with the date in references.md.
        if not target.startswith("http"):
            # Relative to the document that holds the link.
            assert (path.parent / target).exists(), target
