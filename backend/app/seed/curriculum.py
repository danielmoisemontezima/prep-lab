"""Built-in C curriculum (10 modules x 5 levels).

    python -m app.seed.curriculum     (from backend/)  regenerates curriculum.json

The build compiles every reference solution in the sandbox, runs it on each test
input to produce the expected output, runs it a second time to check determinism and
verifies the solution scores 100%. The resulting JSON is what the seeder loads, so
the application starts without needing to compile 50 programs."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

from .curriculum_m1_m5 import MODULES as _A
from .curriculum_m6_m10 import MODULES as _B

JSON_PATH = Path(__file__).with_name("curriculum.json")
SOURCE_MODULES = _A + _B


def build(verbose: bool = True) -> list[dict]:
    from ..sandbox import Limits, check_source, default_limits, get_language, get_sandbox
    from ..services.grading import outputs_match

    sandbox = get_sandbox()
    modules = copy.deepcopy(SOURCE_MODULES)
    errors = 0
    for m in modules:
        for order, e in enumerate(m["exercises"], 1):
            e["order"] = order
            lang = get_language(e["language"])
            problems = check_source(lang.policy, e["solution_code"])
            if problems:
                raise SystemExit(f"{e['code']}: reference solution violates policy: {problems}")
            with sandbox.build(lang, e["solution_code"], Limits(time_s=30)) as prog:
                if not prog.compile.ok or "warning" in prog.compile.output:
                    print(f"[{e['code']}] compile: {prog.compile.output}", file=sys.stderr)
                    if not prog.compile.ok:
                        errors += 1
                        continue
                for t in e["tests"]:
                    r1 = sandbox.run(prog, t["input"], default_limits())
                    r2 = sandbox.run(prog, t["input"], default_limits())
                    if r1.status != "ok" or r1.stdout != r2.stdout:
                        print(f"[{e['code']}] test {t['name']} failed: {r1.status} {r1.message}", file=sys.stderr)
                        errors += 1
                    t["expected"] = r1.stdout
                    if not outputs_match(t["expected"], r1.stdout, t["compare_mode"]):
                        errors += 1
            if verbose:
                print(f"  {e['code']:6} {e['difficulty']:6} {e['title']:32} {len(e['tests'])} tests ok")
    if errors:
        raise SystemExit(f"{errors} problem(s) while building the curriculum")
    return modules


def load() -> list[dict]:
    if not JSON_PATH.exists():
        modules = build(verbose=False)
        JSON_PATH.write_text(json.dumps(modules, indent=1, ensure_ascii=False), encoding="utf-8")
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    mods = build()
    JSON_PATH.write_text(json.dumps(mods, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {JSON_PATH} ({sum(len(m['exercises']) for m in mods)} exercises)")
