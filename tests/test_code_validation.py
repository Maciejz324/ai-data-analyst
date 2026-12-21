import pytest

from src.code_validation import extract_code, validate_code


def test_extract_code_takes_first_python_block():
    assert extract_code("Oto kod:\n```python\nresult = 1\n```\ni drugi\n```python\nresult = 2\n```") == "result = 1"
    assert extract_code("```\nresult = 3\n```") == "result = 3"
    assert extract_code("result = 1") is None
    assert extract_code("```python\n\n```") is None


def test_extract_code_accepts_bare_refusal_line_only():
    assert extract_code('result = "NIE_MOZNA: brak dostępu do plików"') == 'result = "NIE_MOZNA: brak dostępu do plików"'
    assert extract_code("\nresult = 'NIE_MOZNA: brak kolumny'\n") == "result = 'NIE_MOZNA: brak kolumny'"
    assert extract_code('result = "NIE_MOZNA: x"\nimport os') is None
    assert extract_code('result = df["a"].mean()') is None


@pytest.mark.parametrize("code", [
    "result = df['a'].mean()",
    "import numpy as np\nfrom scipy.stats import pearsonr\nresult = pearsonr(df['a'], df['b'])[0]",
    "fig = px.bar(df, x='a', y='b')\nresult = df.groupby('a')['b'].sum().to_dict()",
    "result = pd.to_numeric(df['a'], errors='coerce').to_frame()",
])
def test_valid_code(code):
    assert validate_code(code) == []


@pytest.mark.parametrize("code, fragment", [
    ("import os\nresult = 1", "import"),
    ("from pandas import read_csv\nresult = 1", "read_csv"),
    ("import plotly\nresult = 1", "import"),
    ("result = open('/etc/passwd').read()", "open"),
    ("result = eval('1')", "eval"),
    ("result = df.query('a > 1')", "query"),
    ("result = pd.eval('1+1')", "eval"),
    ("df.to_csv('x.csv')\nresult = 1", "to_csv"),
    ("result = pd.read_csv('x.csv')", "read_csv"),
    ("result = ().__class__.__mro__", "_"),
    ("result = getattr(df, 'to_csv')", "getattr"),
    ("fig = px.bar(df)\nfig.show()\nresult = 1", "show"),
    ("result = pd.io.common.os.getcwd()", "io"),
    ("__import__('os')\nresult = 1", "__import__"),
    ("x = 1", "result"),
    ("result = (", "składni"),
    ("", "pusty"),
    ("result = 1\n" + "#" * 9000, "limit"),
])
def test_rejected_code(code, fragment):
    problems = validate_code(code)
    assert problems and any(fragment in problem for problem in problems)


def test_validator_blocks_file_readers_found_in_security_tests():
    assert validate_code("import numpy as np\nresult = np.fromregex('x.txt', r'(.+)', [('x', 'U9')])")
    assert validate_code("result = '{0.__init__.__globals__}'.format(pd.DataFrame)")
    assert validate_code("result = '{x._module}'.format(x=1)")
    assert validate_code("result = df['__a']")
    assert validate_code("result = '{:.2f} i {0[a]}'.format(1.5)") == []
