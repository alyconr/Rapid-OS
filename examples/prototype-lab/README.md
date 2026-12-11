# Prototype Lab — FAQ answers without a model

Accompanies the tutorial [From Prototype to MVP](../../docs/tutorials/prototype-lab.md).

## Contents

- `starter/`: a help-center FAQ (`data/faq.md`), ten sample questions with the entry that should answer each one (`data/questions.txt`), and `faq.py`, whose `match` returns nothing yet.
- `solution/`: `match` scores the words a question shares with each FAQ entry. `python faq.py` prints how many sample questions get the expected answer (10 of 10), and `tests/test_match.py` keeps the hypothesis at 8 of 10 or more.

The lab's journal (`JOURNAL.md`), `DEMO.md` and `GRADUATION.md` are written by Rapid OS during the lab, so they are not in `solution/`.

## Running the tests

```bash
python -m unittest discover -s examples/prototype-lab/starter/tests -t examples/prototype-lab/starter
python -m unittest discover -s examples/prototype-lab/solution/tests -t examples/prototype-lab/solution
```
