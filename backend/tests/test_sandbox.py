"""Sandbox isolation tests (real compiler)."""
from __future__ import annotations

from app.sandbox import Limits, check_source, get_language, get_sandbox

NL = "\\n"  # a C newline escape inside generated sources


def _run(src: str, stdin: str = "", limits: Limits | None = None):
    sb = get_sandbox()
    with sb.build(get_language("c"), src, Limits(time_s=30)) as prog:
        assert prog.compile.ok, prog.compile.output
        return sb.run(prog, stdin, limits or Limits(time_s=2, memory_mb=64, max_output_bytes=16 * 1024))


def test_echo_stdin():
    r = _run('#include <stdio.h>\nint main(void){int a;scanf("%d",&a);printf("%d' + NL + '",a*a);return 0;}', "12")
    assert r.status == "ok" and r.stdout == "144\n"


def test_infinite_loop_is_killed():
    r = _run("int main(void){volatile int x=0; for(;;) x++;}")
    assert r.status == "timeout"


def test_output_flood_is_capped():
    r = _run('#include <stdio.h>\nint main(void){for(;;) printf("spam' + NL + '");}')
    assert r.status == "output_limit"
    assert len(r.stdout) <= 16 * 1024


def test_memory_limit():
    src = ("#include <stdlib.h>\n#include <string.h>\nint main(void){for(int i=0;i<64;i++){char*p=malloc(8<<20);"
           "if(!p) return 3; memset(p,1,8<<20);} return 0;}")
    r = _run(src)
    assert r.status in ("runtime_error", "memory_limit")  # malloc fails or the process is killed


def test_cannot_spawn_processes_even_if_policy_bypassed():
    # system() is normally rejected by the static policy; here we call the sandbox directly.
    r = _run('#include <stdlib.h>\nint main(void){ return system("echo pwned") == 0 ? 7 : 0; }')
    assert "pwned" not in r.stdout
    assert r.exit_code != 7


def test_policy_ignores_comments_and_strings():
    ok = '#include <stdio.h>\n// system("x")\nint main(void){ printf("remove(file)"); return 0; }'
    assert check_source("c", ok) == []
    bad = '#include <stdio.h>\nint main(void){ FILE*f = fopen("x","w"); remove("y"); return 0; }'
    problems = check_source("c", bad)
    assert any("fopen" in p for p in problems) and any("remove" in p for p in problems)
    assert check_source("c", "#include <sys/socket.h>\nint main(void){return 0;}")
