# Contributing to stellar-risk

Thanks for helping build open risk tooling for Stellar! 🌊

## Drips Stellar Wave

This repository takes part in the [Drips Stellar Wave](https://www.drips.network/wave/stellar) program.

1. Browse issues labelled **`Stellar Wave`** in the Drips Wave app or here on GitHub.
2. **Apply through the Drips Wave app.** Assignments are made there, so please don't start work on an issue you haven't been assigned.
3. Open a PR that references the issue (`Closes #12`) within the Wave window.
4. Once the PR is merged and the issue is closed as completed, your points are credited.

Keep the PR scoped to the issue. If you find something else, open a new issue for it.

## Development setup

```bash
git clone https://github.com/OWNER/stellar-risk.git
cd stellar-risk
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest          # all tests run offline against a fake Horizon
ruff check .    # lint
```

## Pull request checklist

- [ ] It links the issue it resolves
- [ ] It adds tests for new behaviour, and `pytest` passes
- [ ] `ruff check .` is clean
- [ ] Public functions have docstrings
- [ ] README or docs are updated if the CLI or API changed
- [ ] Unit tests make no live network calls (use the `FakeHorizon` fixture in `tests/conftest.py`)

## Code style

- Python 3.10+, type hints on public functions
- Statistical methods should cite their formula or source in the docstring
- Prefer pure functions in `metrics.py` that take a pandas Series and return numbers

## Reporting bugs

Open an issue with the exact command, the full output, and your Python version.
