"""Tutor / intelligent hint system.

`TutorProvider` is the extension point for a future AI tutor (e.g. an LLM that reads the
student's code and the grading report). The default `RuleBasedTutor` turns cryptic
compiler messages and common beginner mistakes into plain-language advice."""
from __future__ import annotations

import re
from abc import ABC, abstractmethod


class TutorProvider(ABC):
    @abstractmethod
    def tips(self, code: str, compile_output: str = "", status: str = "", results: list[dict] | None = None) -> list[str]:
        ...


_COMPILER_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"expected (?:',' or )?';'"), "A semicolon `;` is probably missing at the end of the line just **before** the one reported."),
    (re.compile(r"'(\w+)' undeclared"), "`{0}` is used but never declared. Check its spelling (C is case-sensitive) and declare it before use, e.g. `int {0};`."),
    (re.compile(r"implicit declaration of function '(\w+)'"), "The function `{0}` is unknown here. Did you forget an `#include` (stdio.h for printf/scanf, string.h for strlen, math.h for sqrt, ctype.h for toupper) or misspell its name? Or define it **above** main."),
    (re.compile(r"format '%d' expects argument of type 'int \*'"), "`scanf` needs the **address** of the variable: write `&x`, not `x`."),
    (re.compile(r"format '%f' expects argument of type 'float \*', but argument \d+ has type 'double \*'"), "To read a `double` with scanf, use `%lf` instead of `%f`."),
    (re.compile(r"format '%(l?f|c|s)' expects argument of type '\w+ \*', but argument \d+ has type '(?!\w+ \*)"), "`scanf` needs addresses: put `&` before the variable name (except for char arrays)."),
    (re.compile(r"suggest parentheses around assignment used as truth value"), "You wrote `=` (assignment) inside a condition. To **compare**, use `==`."),
    (re.compile(r"control reaches end of non-void function"), "A function that returns a value must end with a `return` statement on every path."),
    (re.compile(r"expected declaration or statement at end of input"), "A closing brace `}` is missing. Check that every `{` has its `}` (auto-indent helps spot it)."),
    (re.compile(r"expected '\)' before"), "A closing parenthesis `)` is probably missing."),
    (re.compile(r"conflicting types for '(\w+)'"), "`{0}` is declared twice with different types: make the prototype and the definition identical."),
    (re.compile(r"too few arguments to function '(\w+)'"), "You call `{0}` with fewer arguments than it expects."),
    (re.compile(r"too many arguments to function '(\w+)'"), "You call `{0}` with more arguments than it expects."),
    (re.compile(r"missing terminating \" character"), "A string literal is not closed: each `\"` needs a matching `\"` on the same line."),
    (re.compile(r"stray '\\(\d+)' in program"), "Your code contains an invisible/special character (often from copy-pasting). Retype the line."),
    (re.compile(r"assignment to expression with array type"), "You can't assign a whole array/string with `=`. Use a loop or `strcpy`."),
    (re.compile(r"comparison between pointer and integer"), "You are comparing a pointer (or string) with a number/char. Use single quotes for chars (`'a'`) and `strcmp` for strings."),
    (re.compile(r"unused variable '(\w+)'"), "Variable `{0}` is declared but never used (just a warning)."),
    (re.compile(r"'(\w+)' is used uninitialized"), "`{0}` is used before receiving a value: initialise it (e.g. `= 0`)."),
    (re.compile(r"undefined reference to `?WinMain|undefined reference to `?main"), "Your program has no `main` function (or it is misspelled)."),
    (re.compile(r"not allowed in the sandbox|is not allowed in exercises"), "For security, exercises can't use files, processes or the network. Read from the keyboard (scanf/fgets) and print with printf."),
]

_STATUS_TIPS = {
    "timeout": "Time limit exceeded: check that every loop's condition eventually becomes false, and that you don't wait for more input than the test provides.",
    "runtime_error": "Your program crashed. Common causes: reading/writing outside an array, dereferencing an uninitialised pointer, dividing by zero, or `scanf` without `&`.",
    "output_limit": "Your program printed far too much - probably a `printf` inside an infinite loop.",
    "memory_limit": "Your program used too much memory. Are you allocating inside a loop or declaring a giant array?",
}


class RuleBasedTutor(TutorProvider):
    def tips(self, code: str, compile_output: str = "", status: str = "", results: list[dict] | None = None) -> list[str]:
        out: list[str] = []
        for pattern, advice in _COMPILER_RULES:
            m = pattern.search(compile_output or "")
            if m:
                out.append(advice.format(*m.groups()))
        if status in _STATUS_TIPS:
            out.append(_STATUS_TIPS[status])
        failed = [r for r in (results or []) if not r.get("passed")]
        if failed and any(r.get("status") == "wrong_answer" for r in failed):
            if re.search(r"printf\s*\(\s*\"[^\"]*\"\s*\)", code or "") and "%" not in (code or ""):
                out.append("Your printf calls print fixed text only - make sure you print the computed values with `%d`, `%f`...")
            out.append("Compare your output with the expected one character by character: spaces, capital letters and line breaks matter.")
            src = code or ""
            if re.search(r"\b\w+\s*/\s*\d+\b", src) and ("double" in src or "float" in src):
                out.append("Watch out for integer division: `5 / 2` is `2`. Use `5.0 / 2` or a cast `(double)`.")
        return list(dict.fromkeys(out))[:5]


tutor: TutorProvider = RuleBasedTutor()
