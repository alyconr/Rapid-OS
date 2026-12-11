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


STOPWORDS = frozenset(
    "a an and are can do for get how i in is it me my of on or please the to want what where you your".split()
)


def words(text: str) -> set[str]:
    """Lowercase words without punctuation, stopwords or a plural `s`."""
    cleaned = "".join(ch if ch.isalnum() else " " for ch in text.lower())
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in cleaned.split() if w not in STOPWORDS}


def match(question: str, faq: dict[str, str], min_overlap: int = 1) -> str | None:
    """The FAQ question whose question and answer share the most words with `question`, or None.

    A word of the FAQ question counts twice: it says what the entry is about.
    """
    asked = words(question)
    best, best_score = None, 0
    for entry, answer in faq.items():
        score = 2 * len(asked & words(entry)) + len(asked & words(answer))
        if score > best_score:
            best, best_score = entry, score
    return best if best_score >= 2 * min_overlap else None


def score(faq: dict[str, str] | None = None, samples: list[tuple[str, str]] | None = None) -> tuple[int, int]:
    """How many sample questions get the expected answer: (hits, total)."""
    faq = load_faq() if faq is None else faq
    samples = load_samples() if samples is None else samples
    hits = sum(1 for asked, expected in samples if (match(asked, faq) or "") == expected)
    return hits, len(samples)


if __name__ == "__main__":
    hits, total = score()
    print(f"{hits}/{total} sample questions answered as expected")
