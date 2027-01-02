#!/usr/bin/env python3
"""Compare a single historical prompt projection with a v2 Pure request."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from facet_lang import canonize


def main():
    if len(sys.argv) != 2 or not (binary := shutil.which(sys.argv[1])):
        raise SystemExit("usage: python check.py PATH_TO_FACET_FCT")
    binary = str(Path(binary).resolve())
    here = Path(__file__).resolve().parent
    original = (here / "legacy.facet").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "request.facet"
        inputs = Path(work) / "inputs.json"
        shutil.copyfile(here / "request.facet", source)

        def run(query):
            inputs.write_text(json.dumps({"query": query}), encoding="utf-8")
            return subprocess.run(
                [binary, "run", "--input", str(source), "--runtime-input", str(inputs),
                 "--pure", "--format", "json"],
                cwd=work, capture_output=True, encoding="utf-8", timeout=30,
            )

        for query in ("Is A1 in stock?", "Есть ли A1?", 'Check "A1"\nthen B2'):
            old = canonize(original, host_vars={"query": query})
            expected = [
                {"role": "system", "content": "Answer from the catalog."},
                {"role": "user", "content": query},
            ]
            if [old[role]["prompt"] for role in ("system", "user")] != [expected[0]["content"], query]:
                raise SystemExit("Legacy prompt projection changed")
            result = run(query)
            result.check_returncode()
            new = json.loads(result.stdout)
            if new["messages"] != expected or new["tools"] != []:
                raise SystemExit("Unexpected v2 messages or tools")
            if new["metadata"]["facet_version"] != "2.1.3" or new["metadata"]["mode"] != "pure":
                raise SystemExit("Expected the production language in Pure mode")

        rejected = run(42)
        if not rejected.returncode or "F453" not in rejected.stderr or rejected.stdout.strip():
            raise SystemExit("Expected F453 and no request for a non-string input")
    print("3 prompt projections matched; invalid v2 input rejected (F453).")


if __name__ == "__main__":
    main()
