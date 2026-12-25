"""Evidence from code keeps its shape and loses its values."""

import importlib.util
from pathlib import Path

import pytest

from shared.findings import FindingData

SCANNER = Path(__file__).resolve().parents[2] / "scanners" / "code-opengrep"
spec = importlib.util.spec_from_file_location("opengrep_converter", SCANNER / "converter.py")
assert spec and spec.loader
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)


@pytest.mark.parametrize(
    "line,path",
    [
        ('db.execute("x" + user, password="hunter2")', "a.py"),
        ("run(x)  # root password is hunter2", "a.py"),
        ("run(x)  // hunter2", "a.js"),
        ("const k = `hunter2", "a.js"),
        ("password: hunter2", "ci.yml"),
        ("DB_PASSWORD=hunter2", ".env"),
    ],
)
def test_values_are_masked(line: str, path: str) -> None:
    assert "hunter2" not in converter.mask_line(line, path)


def test_the_shape_of_the_code_is_kept() -> None:
    assert converter.mask_line('  cur.execute("SELECT " + name)', "a.py") == (
        'cur.execute("••••••" + name)'
    )


def result(line: int) -> dict[str, object]:
    return {
        "check_id": "app.rules.attackfold.python-eval",
        "path": "a.py",
        "start": {"line": line},
        "extra": {"severity": "ERROR", "message": "Bad.", "metadata": {"cwe": "CWE-95"}},
    }


def test_a_finding_still_matches_when_its_line_moves(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("eval(value)\n")
    [first], _, _ = converter.convert({"results": [result(1)]}, str(tmp_path))
    (tmp_path / "a.py").write_text("import x\n\neval(value)\n")
    [second], _, _ = converter.convert({"results": [result(3)]}, str(tmp_path))
    assert first["fingerprint"] == second["fingerprint"]
    found = FindingData.model_validate(second)
    assert (found.rule_id, found.severity, found.line) == ("python-eval", "high", 3)


def test_a_path_outside_the_checkout_is_not_read(tmp_path: Path) -> None:
    (tmp_path / "secret").write_text("hunter2\n")
    (tmp_path / "code").mkdir()
    assert converter.line_of(str(tmp_path / "code"), "../secret", 1) == ""


@pytest.mark.parametrize(
    "line,path",
    [
        ("export PASSWORD=hunter2", "deploy.sh"),
        ("ENV DB_PASSWORD hunter2", "Dockerfile"),
        ("API_KEY=hunter2", ".env.production"),
        ("login(user, password=hunter2)", "a.py"),
    ],
)
def test_unquoted_secrets_are_masked(line: str, path: str) -> None:
    assert "hunter2" not in converter.mask_line(line, path)


def test_a_line_inside_a_long_string_is_not_shown(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text('x = """\nhunter2\n"""\ny = 1\n')
    assert converter.line_of(str(tmp_path), "a.py", 2) == ""
    assert converter.line_of(str(tmp_path), "a.py", 4) == "y = 1\n"


def test_a_message_cannot_quote_the_code() -> None:
    assert "hunter2" not in converter.explain("Found hunter2 here", 'x = "hunter2"')
