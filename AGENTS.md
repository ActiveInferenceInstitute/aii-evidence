# Working on aii-evidence

The package owns the offline index. Producers own their scientific methods. Keep the CLI data-only. Never execute a command or load a module named in a claim. Preserve the distinctions between a necessary premise, a citation, an unavailable input and a reviewed contradiction.

For [overlap reports](docs/records.md#find-shared-premises-across-two-results),
keep source locators, digests and premise IDs separate. Exercise the
[comparison tests](tests/test_overlap.py) with shared, absent, challenged
and citation-only inputs. Independence requires scientific review.

## Check a change

From the project root run the following with Python 3.11 and 3.15 in separate uv environments.

```sh
uv lock --check
uv sync --frozen
uv run --frozen ruff check
uv run --frozen ruff format --check
uv run --frozen mypy src
uv run --frozen pytest --cov=aii_evidence --cov-fail-under=80
uv build --wheel
```

Install the wheel in a clean environment and compare two offline index builds. Run the [pinned replay](docs/replay.md) for changes to the example. Update the [record guide](docs/records.md) and add a negative control for every changed rule. Do not publish private records, personal review details or raw restricted logs.
