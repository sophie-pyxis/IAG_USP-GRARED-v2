"""Build docs/index.html, one page that opens with no server and no internet.

What it does: joins the figures, the simulator, the explained code and the results in one file.
Who calls it: tools/build_docs.py, which fills in a `Page` for this repository.
What it returns: the HTML text; the caller writes it to docs/index.html.

    Page(...) -> render() -> <head> style + sections + script -> docs/index.html
                    |
                    +-- explain.read() gives each code line its reason
"""

# Lets annotations name types that are defined later in the file.
from __future__ import annotations

# A dataclass gives the page a typed list of its parts.
from dataclasses import dataclass, field

# Every text is escaped, or a "<" in the code would become a tag.
from html import escape

# Paths work the same on Windows, macOS and Linux.
from pathlib import Path

# The same reader that guards the comments also feeds the page.
from explain import read

# The repository is the folder above tools/.
ROOT = Path(__file__).resolve().parents[1]
# Styles live in their own file, so an editor can colour them.
STYLE = Path(__file__).with_name("page.css")
# Behaviour of the page, in plain JavaScript.
SCRIPT = Path(__file__).with_name("page.js")


# The content of the page is data, so all repositories share one template.
@dataclass
class Page:
    """Everything that changes from one repository to the next."""

    # Name shown at the top and in the browser tab.
    title: str
    # The problem and the answer in two or three sentences.
    lead: str
    # Address of the repository, for the link at the top.
    repo: str
    # File name of the opening scene in docs/img, without the extension.
    hero: str
    # Headline numbers: value, meaning, and where the value comes from.
    numbers: list[tuple[str, str, str]]
    # Figures in reading order: file name without extension, and caption.
    figures: list[tuple[str, str]]
    # Source files to show with their explanations, as paths from the root.
    code: list[str]
    # Result tables: caption, header row and data rows.
    results: list[tuple[str, list[str], list[list[str]]]]
    # What the project does not do or could not test.
    limits: list[str]
    # Decisions: number, choice, reason and link to the record.
    decisions: list[tuple[str, str, str, str]]
    # Title over the simulator.
    simulator_title: str = "Try it"
    # Pictures from the author's articles: file, caption, article address.
    pictures: list[tuple[str, str, str]] = field(default_factory=list)


# Every section has the same shape, so the reader always knows where to look.
def _section(name: str, title: str, body: str) -> str:
    """Wrap a part of the page in a section with a heading."""
    # The id is the target of the menu link.
    return f'<section id="{name}"><h2>{escape(title)}</h2>{body}</section>'


# Figures are placed inside the page, not linked, so the motion switch can reach them.
def _figure(name: str, caption: str) -> str:
    """Return one figure with its caption."""
    # The file was written by tools/figures.py a moment ago.
    drawing = (ROOT / "docs" / "img" / f"{name}.svg").read_text(encoding="utf-8")
    # tabindex lets a keyboard user scroll a wide figure on a small screen.
    frame = f'<div class="scroll" tabindex="0" role="group" aria-label="{escape(caption, quote=True)}">{drawing}</div>'
    # The caption says what to take from the figure.
    return f"<figure>{frame}<figcaption>{escape(caption)}</figcaption></figure>"


# Code is shown line by line, with the reason ready for the pointer or the keyboard.
def _code(name: str) -> str:
    """Return one source file as a list of explained lines."""
    # Collect one list item per line.
    items: list[str] = []
    # The reader skips comments, so the page shows only code.
    for line in read(ROOT / name):
        # The reason travels in an attribute, as plain text.
        why = escape(line.why, quote=True)
        # Each line can take the focus, so the mouse is not needed.
        items.append(f'<li tabindex="-1" data-why="{why}" value="{line.number}"><code>{escape(line.code)}</code></li>')
    # Files start closed to keep the page short.
    return f'<details><summary>{escape(name)}</summary><ol class="code">{"".join(items)}</ol></details>'


# Tables keep numbers in columns, where they are easy to compare.
def _table(caption: str, header: list[str], rows: list[list[str]]) -> str:
    """Return a table with a caption and a header row."""
    # scope tells a screen reader what each header belongs to.
    head = "".join(f'<th scope="col">{escape(cell)}</th>' for cell in header)
    # One row per record.
    body = "".join("<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>" for row in rows)
    # The wrapper scrolls on a phone instead of stretching the page.
    return (
        # The caption is read before the cells.
        f'<div class="scroll" tabindex="0" role="group" aria-label="{escape(caption, quote=True)}"><table>'
        # Header and body complete the table.
        f"<caption>{escape(caption)}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


# The only public function of the module.
def render(page: Page) -> str:
    """Return the whole page as one HTML text."""
    # The opening scene has no caption: the lead explains it.
    scene = (ROOT / "docs" / "img" / f"{page.hero}.svg").read_text(encoding="utf-8")
    # One card per headline number.
    cards = "".join(
        # The source sits under the number, so nobody has to trust it blindly.
        f"<li><strong>{escape(value)}</strong><span>{escape(meaning)}</span><small>{escape(source)}</small></li>"
        # The order is the order of importance.
        for value, meaning, source in page.numbers
    )
    # The simulator belongs to the repository, not to the template.
    folder = ROOT / "docs" / "site"
    # The markup holds the controls and the place for the answer.
    simulator = (folder / "simulator.html").read_text(encoding="utf-8")
    # The behaviour reads the controls and writes the answer.
    behaviour = (folder / "simulator.js").read_text(encoding="utf-8")
    # The reason of the selected line appears in this panel.
    panel = (
        # aria-live makes a screen reader announce each new reason.
        '<p class="why" role="status" aria-live="polite">Open a file, then point at a line or use the arrow keys.</p>'
    )
    # One row per decision, with a link to the full record.
    decisions = "".join(
        # The link text is the number, and the choice comes right after it.
        f'<li><a href="{escape(link, quote=True)}">{escape(number)}</a> <b>{escape(choice)}</b> {escape(reason)}</li>'
        # Same order as the files.
        for number, choice, reason, link in page.decisions
    )
    # One item per limit.
    limits = "".join(f"<li>{escape(limit)}</li>" for limit in page.limits)
    # Pictures are optional.
    pictures = "".join(
        # Lazy loading keeps the first view fast.
        f'<figure><img loading="lazy" src="{escape(file, quote=True)}" alt="{escape(caption, quote=True)}">'
        # The caption links to the article where the picture was published.
        f'<figcaption>{escape(caption)} <a href="{escape(link, quote=True)}">Read the article</a></figcaption></figure>'
        # Same order as in the specification.
        for file, caption, link in page.pictures
    )
    # The sections in reading order: name, title and body.
    sections = [
        # Numbers first, for a reader with one minute.
        ("summary", "Summary", f'<ul class="cards">{cards}</ul>'),
        # Then the pictures of the design.
        ("design", "How it works", "".join(_figure(name, caption) for name, caption in page.figures) + pictures),
        # Then the part to play with.
        ("simulator", page.simulator_title, simulator),
        # Then the code, for engineers.
        ("code", "The code, line by line", panel + "".join(_code(name) for name in page.code)),
        # Results with their tables.
        ("results", "Results", "".join(_table(*result) for result in page.results)),
        # Decisions with their reasons.
        ("decisions", "Decisions", f'<ul class="list">{decisions}</ul>'),
        # Limits close the page, in plain sight.
        ("limits", "Limits", f'<ul class="list">{limits}</ul>'),
    ]
    # The menu is built from the same list, so it cannot go out of date.
    menu = "".join(f'<a href="#{name}">{escape(title)}</a>' for name, title, _ in sections)
    # All sections in one text.
    body = "".join(_section(*section) for section in sections)
    # The final page, in blocks.
    return (
        # New lines between the blocks keep the file readable.
        "\n".join(
            # Each item is one block of the file.
            [
                # The language tells a screen reader how to speak.
                '<!doctype html><html lang="en-GB"><head><meta charset="utf-8">',
                # Without this line a phone would show a tiny desktop page.
                '<meta name="viewport" content="width=device-width,initial-scale=1">',
                # The description is used by search engines and link previews.
                f'<title>{escape(page.title)}</title><meta name="description" content="{escape(page.lead, quote=True)}">',
                # Styles are inside the page, so it opens with no internet.
                f"<style>{STYLE.read_text(encoding='utf-8')}</style></head><body>",
                # Keyboard users can jump over the menu.
                '<a class="skip" href="#summary">Skip to the content</a><div class="progress" aria-hidden="true"></div>',
                # The menu and the switch that stops all motion.
                f'<nav aria-label="Sections">{menu}<button type="button" id="motion" aria-pressed="false">Stop motion</button></nav>',
                # Title, lead and scene.
                f'<header><h1>{escape(page.title)}</h1><p>{escape(page.lead)}</p><a href="{escape(page.repo, quote=True)}">Open the repository</a>{scene}</header>',
                # The sections, in the order of the menu.
                f"<main>{body}</main>",
                # The notice of this repository, in one line.
                "<footer>A research project that began at the Laboratory of Potential Methods, IAG-USP. Rebuilt by Sophie Pyxis.</footer>",
                # Shared behaviour first, then the simulator.
                f"<script>{SCRIPT.read_text(encoding='utf-8')}</script><script>{behaviour}</script></body></html>",
            ]
        )
        # Text files end with a new line.
        + "\n"
    )
