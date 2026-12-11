"""Answer support questions from the help center FAQ (data/faq.md).

The hypothesis to explore: matching the words of a question against the FAQ answers most sample questions
(data/questions.txt) without a language model.
"""

from __future__ import annotations

from pathlib import Path

DATA = Path(__file__).parent / "data"


def load_faq(path: Path = DATA / "faq.md") -> dict[str, str]:
    """The FAQ as {question: answer}, read from the `## question` headings of the Markdown file."""
    entries: dict[str, str] = {}
    question = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            question = line[3:].strip()
            entries[question] = ""
        elif question and line.strip():
            entries[question] = (entries[question] + " " + line.strip()).strip()
    return entries


def load_samples(path: Path = DATA / "questions.txt") -> list[tuple[str, str]]:
    """Sample questions with the FAQ question that should answer them ("" when none should)."""
    samples = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            asked, _, expected = line.partition("|")
            samples.append((asked.strip(), expected.strip()))
    return samples


def match(question: str, faq: dict[str, str]) -> str | None:
    """The FAQ question that answers `question`, or None. Not written yet: this is what the exploration builds."""
    return None
