"""Executable checks for the historical v1.1 dialect, not v2 syntax."""

import pytest

from facet_lang import FacetError, canonize


def test_empty_lines_between_facets():
    doc = """@vars
  name: "Alex"

@user
  prompt: "Hello, {{name}}!"

@assistant
  response: "Hi there!"
"""
    value = canonize(doc, resolve_mode="all")
    assert value["user"]["prompt"] == "Hello, Alex!"
    assert value["assistant"]["response"] == "Hi there!"


def test_multiline_fence_blocks():
    doc = """@user
  code:
    ```python
    def hello(name):
        return f"Hello, {name}!"

    print(hello("World"))
    ``` |> dedent |> trim
  inline_code: ```print("test")``` |> trim
"""
    user = canonize(doc)["user"]
    assert "def hello" in user["code"]
    assert 'print(hello("World"))' in user["code"]
    assert user["inline_code"] == 'print("test")'


def test_complex_conditions():
    doc = """@vars
  user_level: "expert"
  environment: "production"
  features: ["advanced", "debug"]
@section(if="user_level == 'expert' and environment == 'production'")
  title: "Expert Production Settings"
@debug_info(if="'debug' in features")
  enabled: true
@simple(if="user_level == 'expert'")
  note: "String comparison"
"""
    assert set(canonize(doc, resolve_mode="all")) == {"section", "debug_info", "simple"}
    with pytest.raises(FacetError, match="F702"):
        canonize(doc.replace("== 'expert'", "== expert"), resolve_mode="all")


def test_smart_imports(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    samples = tmp_path / "samples"
    samples.mkdir()
    (samples / "shared.facet").write_text(
        '@shared\n  common_setting: "shared_value"\n@vars\n  greeting: "Hello!"\n',
        encoding="utf-8",
    )
    doc = """@import "samples/shared.facet"
@vars
  name: "Alex"
@user
  prompt: "{{name}}: {{greeting}}"
"""
    result = canonize(doc, resolve_mode="all")
    assert result["shared"]["common_setting"] == "shared_value"
    assert result["user"]["prompt"] == "Alex: Hello!"
    with pytest.raises(FacetError, match="F402A"):
        canonize(doc.replace("{{greeting}}", "{{shared.common_setting}}"), resolve_mode="all")


def test_all_together():
    doc = """@vars
  name: "Alice"
  level: "expert"
  code_langs: ["python", "javascript"]

@system(if="level == 'expert'")
  role: "Advanced AI Assistant"

@user
  greeting: "Hello {{name}}!"

  code_example:
    ```python
    def greet(name):
        return f"Hello, {name}!"

    print(greet("{{name}}"))
    ``` |> dedent |> trim

  features:
    - "Advanced mode enabled" (if="level == 'expert'")
    - "Python support" (if="'python' in code_langs")
    - "Basic mode" (if="level == 'beginner'")

@output
  format: "structured"
"""
    result = canonize(doc, resolve_mode="all")
    assert result["system"]["role"] == "Advanced AI Assistant"
    assert result["user"]["greeting"] == "Hello Alice!"
    assert 'print(greet("{{name}}"))' in result["user"]["code_example"]
    assert result["user"]["features"] == ["Advanced mode enabled", "Python support"]
    assert result["output"]["format"] == "structured"


def test_fence_cannot_share_its_value_block_with_another_field():
    with pytest.raises(FacetError, match="F001"):
        canonize('@user\n  code:\n    ```text\n    a\n    ```\n\n    extra: "x"\n')


@pytest.mark.parametrize("blank", ["\n", "  \n", "\n\n"])
def test_blank_lines_preserve_the_next_indent(blank):
    prefix = '@user\n  first: "one"\n' + blank
    assert canonize(prefix + '  second: "two"\n')["user"]["second"] == "two"
    with pytest.raises(FacetError, match="F002"):
        canonize(prefix + '   second: "two"\n')


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
