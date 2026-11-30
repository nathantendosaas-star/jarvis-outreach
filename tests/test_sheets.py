from engine.sheets import InMemorySheets, SHEETS


def test_schema_and_test_row_round_trip():
    store = InMemorySheets()
    store.ensure_tabs(SHEETS)
    store.append_rows("Runs", [["test-run", "now"]])
    assert store.read_rows("Runs")[0] == SHEETS["Runs"]
    assert store.read_rows("Runs")[1] == ["test-run", "now"]
