# Existing-Project Lab — Warehouse inventory

Accompanies the tutorial [Adopt Rapid OS in an Existing Project](../../docs/tutorials/existing-project-lab.md).

## Contents

- `starter/`: a small inventory app with its own tests and no Rapid OS files. `ISSUE.md` reports a real bug: an order larger than the stock leaves it negative. The tests pass because none covers that case.
- `solution/`: `Inventory.remove` refuses an order larger than the stock with `InsufficientStockError` (a `ValueError`), and `tests/test_issue_42_negative_stock.py` reproduces the issue. The rest of the code is unchanged.

## Running the tests

```bash
python -m unittest discover -s examples/existing-project-lab/starter/tests -t examples/existing-project-lab/starter
python -m unittest discover -s examples/existing-project-lab/solution/tests -t examples/existing-project-lab/solution
```
