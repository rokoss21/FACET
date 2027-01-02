# Move one v1.1 prompt to FACET 2.1.3

Start with a request whose intended messages you can write down. This
example preserves two strings and their role order. It does **not** make
the two file formats, hashes or policy guarantees interchangeable.

| v1.1 draft r3 ([source](legacy.facet)) | 2.1.3 ([source](request.facet)) |
|---|---|
| `facet-lang` canonicalizes a dictionary | `facet-fct run --pure` assembles a request with `messages`, `tools` and `metadata` |
| The host reads `system.prompt` and `user.prompt` | Each message block uses `content`; the facet determines the role |
| `{{query}}` substitutes a host variable | A top-level `@vars` entry declares `@input(type="string")`; `$query` references it |
| The host chooses how to handle missing or ill-typed data | Invalid runtime data is rejected with `F453` in this contract |

The example replaces a **whole field**. It does not interpret v1 string
templates as v2 syntax. If you have interpolated text around a variable,
prepare the final string in the host or redesign the messages, then check
the output. Review imports, conditions and tool authorization separately.

## Check the migration

Use Python 3.9+ and the [v0.1.4 binary](https://github.com/rokoss21/facet-compiler/releases/tag/v0.1.4)
for your platform. Run from this repository's root in a POSIX shell.
The two commands are different programs: installing `facet-lang` provides
`facet`, not `facet-fct`. No provider, API key or model is required.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ./facet-lang
facet-fct --version
.venv/bin/python -I migration/check.py facet-fct
```

If the binary is not on PATH, pass its absolute path as the last argument.
The [check](check.py) runs the installed Python canonizer and the real Rust
binary in separate roles. It uses a temporary copy of the v2 source so
that the CLI's execution artifact stays out of the checkout.

The [Linux workflow](../.github/workflows/legacy-migration.yml) checks the
Python package and this comparison with a SHA-256-pinned v0.1.4 binary.
The same fixture also runs against the original Python package at
[`100079e`](https://github.com/rokoss21/FACET/tree/100079e510b919fa619540b52f8eb4a0e6ac36d7/facet-lang).

Expected: `3 prompt projections matched; invalid v2 input rejected (F453).`

The checks cover ASCII, Unicode, quotes and a line break. With
`{"query":"Is A1 in stock?"}`, the expected v2 `messages` are:

```json
[
  {"role":"system","content":"Answer from the catalog."},
  {"role":"user","content":"Is A1 in stock?"}
]
```

The check also verifies an empty tool list, Pure mode and the language
version. Passing `{"query":42}` must fail without a request on stdout.
Do not reuse v1 canonical dictionaries as v2 approvals or evidence.

See the [v1.1 grammar](../FACET_LANGUAGE_SPEC.md) and
[FACET 2.1.3](https://github.com/rokoss21/facet-standard/blob/main/archive/facet-v2.1.3.md)
sections 12, 14 and 18. No preview selector is required.
