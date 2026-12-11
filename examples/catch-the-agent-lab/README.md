# Catch-the-Agent Lab — Coupon codes

Accompanies the tutorial [Catch the Agent](../../docs/tutorials/catch-the-agent-lab.md).

## Contents

- `starter/`: `apply_coupon` reads the coupon code as typed: `welcome10` or `" SPRING25 "` count as unknown codes.
- `solution/`: the code is read without regard to case or surrounding spaces, with tests that name `AC1` and `AC2` and fail without the change.
- `lazy/test_coupon_codes_hollow.py`: what a lazy agent writes, tests that name the criteria but pass with or without the change. You copy it into the project during the lab to see Rapid OS catch it. It is not part of the solution.

## Running the tests

```bash
python -m unittest discover -s examples/catch-the-agent-lab/starter/tests -t examples/catch-the-agent-lab/starter
python -m unittest discover -s examples/catch-the-agent-lab/solution/tests -t examples/catch-the-agent-lab/solution
```
