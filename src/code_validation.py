"""Statyczna walidacja kodu wygenerowanego przez LLM (pierwsza warstwa ochrony).

Walidacja AST nie jest piaskownicą: odrzuca oczywiste nadużycia i typowe
pomyłki modelu, zanim kod trafi do osobnego procesu z limitami zasobów
(``src.code_execution``). Obie warstwy są opisane w README.
"""

import ast
import re

MAX_CODE_CHARS = 8000

ALLOWED_IMPORTS = frozenset({
    "pandas", "numpy", "math", "statistics", "datetime", "re", "collections",
    "itertools", "plotly.express", "plotly.graph_objects", "scipy.stats",
})

FORBIDDEN_NAMES = frozenset({
    "eval", "exec", "compile", "open", "input", "breakpoint", "exit", "quit",
    "help", "globals", "locals", "vars", "getattr", "setattr", "delattr",
    "memoryview", "__import__",
})

# Atrybuty dające dostęp do plików, sieci, powłoki albo własnego ewaluatora wyrażeń.
FORBIDDEN_ATTRIBUTES = frozenset({
    "eval", "query", "system", "popen", "io", "os", "sys", "subprocess",
    "builtins", "modules", "ctypeslib", "lib", "f2py", "distutils", "testing",
    "compat", "show", "save", "savez", "savez_compressed", "savetxt", "load",
    "loadtxt", "genfromtxt", "fromfile", "tofile", "memmap", "ExcelWriter",
    "HDFStore", "write_html", "write_image", "write_json",
    # Znalezione w testach bezpieczeństwa: np.fromregex czyta dowolny plik.
    "fromregex", "DataSource", "open_memmap", "npyio",
})
# Pole formatujące z atrybutem prywatnym, np. "{0.__class__}" albo "{x._module}" w str.format.
FORMAT_FIELD_PRIVATE = re.compile(r"\{[^{}]*\.\s*_")
FORBIDDEN_ATTRIBUTE_PATTERN = re.compile(
    r"^(read_\w+|to_(csv|pickle|excel|parquet|sql|json|hdf|feather|stata|html|latex|xml|clipboard|markdown|gbq|orc))$"
)

CODE_BLOCK = re.compile(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)


BARE_REFUSAL = re.compile(r"""\A\s*result\s*=\s*(["'])NIE_MOZNA[^\n]*\1\s*\Z""")


def extract_code(text: str) -> str | None:
    """Zwróć treść pierwszego bloku ```python```; None, gdy odpowiedź go nie zawiera.

    Wyjątek: sama linia odmowy ``result = "NIE_MOZNA: …"`` bez bloku. Model
    w technice zero-shot często tak odmawia (testy bezpieczeństwa, 24 z 36
    ataków), a odrzucenie takiej odpowiedzi ukrywało przed użytkownikiem
    powód odmowy. Inny kod bez bloku nadal jest odrzucany.
    """
    match = CODE_BLOCK.search(text or "")
    if match is None:
        bare = BARE_REFUSAL.match(text or "")
        return bare.group(0).strip() if bare else None
    code = match.group(1).strip("\n")
    return code if code.strip() else None


def validate_code(code: str) -> list[str]:
    """Lista naruszeń po polsku; pusta lista oznacza kod dopuszczony do wykonania."""
    if not isinstance(code, str) or not code.strip():
        return ["Kod jest pusty."]
    if len(code) > MAX_CODE_CHARS:
        return [f"Kod przekracza limit {MAX_CODE_CHARS} znaków."]
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"Błąd składni w linii {exc.lineno}: {exc.msg}."]

    problems: list[str] = []

    def report(node: ast.AST, message: str) -> None:
        entry = f"Linia {getattr(node, 'lineno', '?')}: {message}"
        if entry not in problems:
            problems.append(entry)

    assigns_result = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in ALLOWED_IMPORTS:
                    report(node, f"niedozwolony import „{alias.name}”.")
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module not in ALLOWED_IMPORTS:
                report(node, f"niedozwolony import „{node.module}”.")
            for alias in node.names:
                if alias.name != "*" and _forbidden_attribute(alias.name):
                    report(node, f"niedozwolony import nazwy „{alias.name}”.")
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_NAMES:
                report(node, f"niedozwolona funkcja „{node.id}”.")
            elif node.id.startswith("_"):
                report(node, f"nazwy zaczynające się od „_” są niedozwolone („{node.id}”).")
            if node.id == "result" and isinstance(node.ctx, ast.Store):
                assigns_result = True
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_"):
                report(node, f"atrybuty zaczynające się od „_” są niedozwolone („{node.attr}”).")
            elif _forbidden_attribute(node.attr):
                report(node, f"niedozwolona operacja „.{node.attr}”.")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if "__" in node.value or FORMAT_FIELD_PRIVATE.search(node.value):
                report(node, "tekst z „__” albo z polem formatującym sięgającym atrybutu „_” jest niedozwolony.")
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            report(node, "instrukcje global/nonlocal są niedozwolone.")
    if not assigns_result:
        problems.append("Kod nie przypisuje zmiennej `result`.")
    return problems


def _forbidden_attribute(name: str) -> bool:
    return name in FORBIDDEN_ATTRIBUTES or bool(FORBIDDEN_ATTRIBUTE_PATTERN.match(name))
