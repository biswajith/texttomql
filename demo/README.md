# Demo

Sample data and helper scripts for trying the tool on a real dataset: FDIC bank failures.

Run everything from the repository root with `uv run`. The scripts use the same configuration as the main tool (`.env` or environment variables: `MONGODB_URI`, `DATABASE_NAME`, `ANTHROPIC_API_KEY`, ...).

| File | Purpose |
|---|---|
| `setup_data.py` | Load, check or clear the demo data in MongoDB |
| `test_queries.py` | Run sample questions through the tool, or chat interactively |
| `demo.py` | Prints a short guide to the scripts above |
| `download-data.csv` | FDIC bank failures, 572 rows (latin-1 encoded) |
| `tools/` | Importer code used by `setup_data.py` |

## Load the data

```bash
uv run python demo/setup_data.py setup    # import the CSV into the bank_failures collection
uv run python demo/setup_data.py status   # show collections and document counts
uv run python demo/setup_data.py clear    # DROP every collection in DATABASE_NAME (asks y/N)
```

`setup` replaces the contents of `bank_failures` (it deletes existing documents in that collection first). `clear` drops all collections in the configured database, not only the demo one, so point `DATABASE_NAME` at a throwaway database.

Each CSV row becomes one document:

- From the CSV: `bank_name`, `city`, `state`, `certificate_number`, `acquiring_institution`, `closing_date` (a date), `fund_number`.
- Added by the importer: `closure_year`, `closure_month`, `had_acquirer` (false when the acquirer is "No Acquirer"), `state_region` (Northeast, Southeast, Midwest, Southwest, West or Territory), `data_source`, `import_timestamp`.

Rows that cannot be parsed are skipped with a warning in the log.

### Loading into the Podman stack

The MongoDB container does not publish its port by default. To load data from your machine, uncomment the `ports` lines of the `mongodb` service in `compose.yaml` (they bind to `127.0.0.1`), restart the stack, then:

```bash
MONGODB_URI="mongodb://admin:<MONGO_ROOT_PASSWORD>@localhost:27017/?authSource=admin" \
DATABASE_NAME=text_to_mql_db \
uv run python demo/setup_data.py setup
```

Use the root username and password from your `.env`. Re-comment the ports afterwards.

## Try queries

```bash
uv run python demo/test_queries.py all           # all automated checks (default)
uv run python demo/test_queries.py basic
uv run python demo/test_queries.py advanced
uv run python demo/test_queries.py performance
uv run python demo/test_queries.py interactive   # ask your own questions
```

These make real LLM calls, so `ANTHROPIC_API_KEY` must be set (or the key for your `LLM_PROVIDER`). To pass a key explicitly, use the main CLI instead, which has `--llm-api-key`:

```bash
uv run python main.py "Which states have the most bank failures?" --llm-api-key sk-ant-...
```

Questions to try:

- "Show me the last 5 bank failures"
- "Find all bank failures in California"
- "Count bank failures by state"
- "Show me bank failures from 2020 onwards"
- "Find banks that failed without an acquirer"
