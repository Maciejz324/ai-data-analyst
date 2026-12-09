import os

import pandas as pd
import pytest

from src.code_execution import execute_code


@pytest.fixture(scope="module")
def frame():
    return pd.DataFrame({"grupa": ["a", "b", "a", "b"], "x": [1.0, 2.0, 3.0, None], "n": [1, 2, 3, 4]})


def test_scalar_series_dataframe_and_json(frame):
    scalar = execute_code("result = df['x'].mean()", frame)
    assert scalar.ok and scalar.kind == "scalar" and scalar.value == 2.0
    series = execute_code("result = df.groupby('grupa')['n'].sum()", frame)
    assert series.kind == "series" and series.value.to_dict() == {"a": 4, "b": 6}
    table = execute_code("result = df[df['n'] > 2]", frame)
    assert table.kind == "dataframe" and table.rows == 2 and list(table.value.columns) == ["grupa", "x", "n"]
    mapping = execute_code("print('log')\nresult = {'max': np.int64(4), 3: [1, float('nan')]}", frame)
    assert mapping.kind == "json" and mapping.value == {"max": 4, "3": [1, None]} and mapping.stdout == "log\n"


def test_figure_and_truncation(frame):
    chart = execute_code("fig = px.bar(df, x='grupa', y='n')\nresult = None", frame)
    assert chart.ok and chart.kind == "none" and '"type":"bar"' in chart.figure_json
    big = execute_code("result = pd.Series(range(500))", frame)
    assert big.truncated and big.rows == 500 and len(big.value) == 200


def test_input_frame_is_not_modified(frame):
    before = frame.copy()
    assert execute_code("df['x'] = 0\nresult = df['x'].sum()", frame).value == 0
    pd.testing.assert_frame_equal(frame, before)


def test_errors_are_reported_not_raised(frame):
    rejected = execute_code("import os\nresult = os.getcwd()", frame)
    assert not rejected.ok and rejected.stage == "walidacja"
    missing = execute_code("result = df['brak'].sum()", frame)
    assert not missing.ok and missing.stage == "wykonanie" and "KeyError" in missing.error and "linia 1" in missing.error
    assert "BŁĄD" in missing.as_text()


def test_timeout(frame):
    result = execute_code("while True:\n    pass\nresult = 1", frame, timeout=2)
    assert not result.ok and "limit czasu" in result.error


def test_child_does_not_see_parent_secrets(frame, monkeypatch):
    """Nawet gdyby walidacja przepuściła dostęp do środowiska, klucza API tam nie ma."""
    from src import code_execution

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-tajny")
    assert "OPENAI_API_KEY" not in code_execution._child_environment()


@pytest.mark.skipif(os.name != "posix", reason="limity zasobów tylko na POSIX")
def test_memory_limit(frame):
    result = execute_code("x = [0] * (10 ** 10)\nresult = 1", frame)
    assert not result.ok and "MemoryError" in result.error
