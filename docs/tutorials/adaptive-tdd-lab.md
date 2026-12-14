# Selective TDD in a prototype

Use a Git repository initialized as a [prototype](../guides/prototype.md). Ask `/rapid-explore` to preview a stock reservation. Expect a one-line recommendation and confirm `tdd`. To try the same exercise from a terminal instead, run

```bash
rapid explore start "reserve 3 of 12 leaves 9" --testing tdd
rapid explore status --json
rapid next --json
```

1. Derive the expected 9 from the hypothesis. Create `test_stock.py` with an assertion that `available(12, 3) == 9`. Run the test and inspect why it fails. Implement the smallest rule in `stock.py` and rerun. Try an invalid reservation next.
2. Check `rapid next --json`. Expect `test_stock.py` in `action.observed_test_files`. Remove that new test temporarily in this exercise. With changed code, `code_without_tests` appears. Restore the file. A missing test command has its own warning. Warnings never block the session.
3. Record `rapid note learning "The preview leaves 9 units"`. Run `rapid explore end --outcome validated` and `rapid prototype summary`. Compare `DEMO.md` with what actually ran. Files cannot prove red → green.
4. Before graduation, remove disposable tests. When the person runs `rapid prototype graduate`, review the inherited tests in `GRADUATION.md` before the first governed feature establishes the test baseline.

For a visual experiment expect `off`. Direct CLI calls default to `off`. Explicit `--testing adaptive` asks for `tdd` or `off` in a terminal. For automation pass the final choice.
