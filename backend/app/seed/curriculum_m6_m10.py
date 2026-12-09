"""Curriculum content, modules M6-M10."""
from __future__ import annotations

from .format import ex, module, starter

M6 = module("M6", "Functions", "🧩",
            "Split programs into reusable, testable pieces.",
            ["declaration", "parameters", "return values"], [
    ex("M6.1", "Square Function", "easy",
       statement="Write a function `int square(int x)` that returns `x * x`. In `main`, read an integer and print its square using your function.",
       concept="""A **function** has a return type, a name, parameters and a body:

```c
int twice(int x) {      /* definition */
    return 2 * x;
}

int main(void) {
    printf("%d\\n", twice(21));   /* call */
}
```
A function must be **declared before** it is used - define it above `main`, or write a
**prototype** `int twice(int x);` at the top.""",
       objectives=["Define a function", "Pass a parameter", "Return a value"],
       constraints=["-40 000 ≤ x ≤ 40 000"],
       hints=["int square(int x) { return x * x; }", "printf(\"%d\\n\", square(n));"],
       starter="#include <stdio.h>\n\n/* write square() here */\n\nint main(void) {\n    int n;\n    scanf(\"%d\", &n);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

int square(int x) {
    return x * x;
}

int main(void) {
    int n;
    scanf("%d", &n);
    printf("%d\n", square(n));
    return 0;
}
''', inputs=["5", "-3", "0", "40000", "1"]),

    ex("M6.2", "Maximum of Three", "easy",
       statement="""Write `int max2(int a, int b)` returning the larger value, then `int max3(int a, int b, int c)`
that **uses max2**. Read three integers and print the maximum.""",
       concept="""Functions can call other functions. Building small functions and **composing** them is the
heart of good program design: `max3(a, b, c)` is just `max2(max2(a, b), c)`.""",
       objectives=["Compose functions", "Reuse code instead of copying it"],
       constraints=["-10^9 ≤ a, b, c ≤ 10^9"],
       hints=["max2: return a > b ? a : b;", "max3: return max2(max2(a, b), c);"],
       starter="#include <stdio.h>\n\nint max2(int a, int b) {\n    /* TODO */\n}\n\nint max3(int a, int b, int c) {\n    /* TODO */\n}\n\nint main(void) {\n    int a, b, c;\n    scanf(\"%d %d %d\", &a, &b, &c);\n    printf(\"%d\\n\", max3(a, b, c));\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

int max2(int a, int b) { return a > b ? a : b; }
int max3(int a, int b, int c) { return max2(max2(a, b), c); }

int main(void) {
    int a, b, c;
    scanf("%d %d %d", &a, &b, &c);
    printf("%d\n", max3(a, b, c));
    return 0;
}
''', inputs=["3 9 4", "-1 -5 -3", "7 7 7", "1 2 3", "1000000000 -1000000000 0"]),

    ex("M6.3", "Factorial", "medium",
       statement="""Write `long long factorial(int n)` and print `n! = <value>` for the number read.
Recall `0! = 1` and `n! = 1 × 2 × ... × n`.""",
       concept="""Functions can contain loops, local variables and multiple `return` statements.
`n!` grows very fast: `20!` already needs a 64-bit `long long` (`%lld`).

A function can also call **itself** (recursion):
```c
long long fact(int n) { return n <= 1 ? 1 : n * fact(n - 1); }
```""",
       objectives=["Return a long long", "Use a loop or recursion inside a function"],
       constraints=["0 ≤ n ≤ 20"],
       hints=["Start with result = 1 and multiply.", "printf(\"%d! = %lld\\n\", n, factorial(n));"],
       starter="#include <stdio.h>\n\nlong long factorial(int n) {\n    /* TODO */\n}\n\nint main(void) {\n    int n;\n    scanf(\"%d\", &n);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

long long factorial(int n) {
    long long r = 1;
    for (int i = 2; i <= n; i++) r *= i;
    return r;
}

int main(void) {
    int n;
    scanf("%d", &n);
    printf("%d! = %lld\n", n, factorial(n));
    return 0;
}
''', inputs=["5", "0", "1", "10", "20"]),

    ex("M6.4", "Power Function", "medium",
       statement="""Write `double power(double base, int exp)` **without** using `pow()`. The exponent may be negative
(`2^-2 = 0.25`). Read a base and an exponent and print the result with 4 decimals.""",
       concept="""Parameters are **copies** of the arguments: modifying `exp` inside the function does not change
the caller's variable. That makes it safe to write `if (exp < 0) { base = 1 / base; exp = -exp; }`.""",
       objectives=["Handle special cases in a function", "Understand pass-by-value"],
       constraints=["-100 ≤ base ≤ 100", "-10 ≤ exp ≤ 10", "base ≠ 0 when exp < 0"],
       hints=["x^-n = 1 / x^n", "Any number to the power 0 is 1."],
       starter="#include <stdio.h>\n\ndouble power(double base, int exp) {\n    /* TODO */\n}\n\nint main(void) {\n    double b;\n    int e;\n    scanf(\"%lf %d\", &b, &e);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

double power(double base, int exp) {
    double r = 1.0;
    if (exp < 0) { base = 1.0 / base; exp = -exp; }
    for (int i = 0; i < exp; i++) r *= base;
    return r;
}

int main(void) {
    double b;
    int e;
    scanf("%lf %d", &b, &e);
    printf("%.4f\n", power(b, e));
    return 0;
}
''', inputs=["2 10", "2 -2", "5 0", "-3 3", "1.5 2", "10 -3"], compare="numeric"),

    ex("M6.5", "GCD and LCM", "hard",
       statement="""Write `int gcd(int a, int b)` (Euclid's algorithm) and `long long lcm(int a, int b)` that uses `gcd`.
Read two positive integers and display:

```
GCD: <value>
LCM: <value>
```""",
       concept="""**Euclid's algorithm**: `gcd(a, b) = gcd(b, a % b)` and `gcd(a, 0) = a`.

```c
while (b != 0) { int t = a % b; a = b; b = t; }
```
Then `lcm(a, b) = a / gcd(a, b) * b` - dividing **first** avoids overflow.""",
       objectives=["Implement a classic algorithm", "Build one function on top of another", "Avoid overflow"],
       constraints=["1 ≤ a, b ≤ 10^9"],
       hints=["Use a while loop for gcd.", "lcm can exceed int: return long long.", "Compute (long long)a / gcd(a, b) * b."],
       starter="#include <stdio.h>\n\nint gcd(int a, int b) {\n    /* TODO */\n}\n\nlong long lcm(int a, int b) {\n    /* TODO */\n}\n\nint main(void) {\n    int a, b;\n    scanf(\"%d %d\", &a, &b);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

int gcd(int a, int b) {
    while (b != 0) { int t = a % b; a = b; b = t; }
    return a;
}

long long lcm(int a, int b) {
    return (long long)a / gcd(a, b) * b;
}

int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("GCD: %d\n", gcd(a, b));
    printf("LCM: %lld\n", lcm(a, b));
    return 0;
}
''', inputs=["12 18", "7 13", "100 100", "1 999999937", "1000000000 999999999"],
       failure_hints=["", "", "", "", "The LCM overflows an int: use long long."]),
])

M7 = module("M7", "Arrays", "📊",
            "Store and process collections of values.",
            ["1D arrays", "iteration"], [
    ex("M7.1", "Reverse an Array", "easy",
       statement="Read `n` then `n` integers. Display them in reverse order on one line, separated by spaces.",
       concept="""An **array** stores several values of the same type in consecutive memory cells:

```c
int a[100];          /* 100 ints: a[0] ... a[99] */
for (int i = 0; i < n; i++) scanf("%d", &a[i]);
```
Indexes start at **0** and end at **size - 1**. Accessing outside is undefined behaviour!""",
       objectives=["Declare an array", "Fill it with a loop", "Traverse it backwards"],
       constraints=["1 ≤ n ≤ 100"],
       hints=["for (int i = n - 1; i >= 0; i--)"],
       starter=starter("    int n, a[100];\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, a[100];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) scanf("%d", &a[i]);
    for (int i = n - 1; i >= 0; i--) {
        printf("%d", a[i]);
        if (i > 0) printf(" ");
    }
    printf("\n");
    return 0;
}
''', inputs=["5\n1 2 3 4 5", "1\n42", "3\n-1 0 1", "6\n9 9 8 8 7 7"]),

    ex("M7.2", "Sum and Average", "easy",
       statement="Read `n` then `n` integers. Display `Sum: <s>` and `Average: <a>` (2 decimals).",
       concept="""Traversing an array with an accumulator is the most common array pattern.
Remember: `sum / n` with two ints is an integer division - cast: `(double)sum / n`.""",
       objectives=["Accumulate over an array", "Compute an average correctly"],
       constraints=["1 ≤ n ≤ 1000", "-10^6 ≤ values ≤ 10^6"],
       hints=["long long sum = 0;", "printf(\"Average: %.2f\\n\", (double)sum / n);"],
       starter=starter("    int n, a[1000];\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, a[1000];
    long long sum = 0;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) { scanf("%d", &a[i]); sum += a[i]; }
    printf("Sum: %lld\n", sum);
    printf("Average: %.2f\n", (double)sum / n);
    return 0;
}
''', inputs=["4\n1 2 3 4", "3\n10 20 25", "1\n-7", "5\n1000000 1000000 1000000 1000000 1000000", "3\n-1 -2 2"],
       compare="numeric"),

    ex("M7.3", "Minimum and Maximum", "medium",
       statement="""Read `n` then `n` integers. Display the minimum and maximum with the index of their
**first** occurrence:

```
Min: <value> at index <i>
Max: <value> at index <j>
```""",
       concept="""To find an extreme value, start with the **first element** as the current best (not 0! all values
may be negative) and update it while traversing. Remember the index too.""",
       objectives=["Search an array", "Track both a value and a position"],
       constraints=["1 ≤ n ≤ 1000", "|values| ≤ 10^9"],
       hints=["int min = a[0], imin = 0;", "Use strict comparison (<) to keep the first occurrence."],
       starter=starter("    int n, a[1000];\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, a[1000];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) scanf("%d", &a[i]);
    int imin = 0, imax = 0;
    for (int i = 1; i < n; i++) {
        if (a[i] < a[imin]) imin = i;
        if (a[i] > a[imax]) imax = i;
    }
    printf("Min: %d at index %d\n", a[imin], imin);
    printf("Max: %d at index %d\n", a[imax], imax);
    return 0;
}
''', inputs=["5\n4 2 9 2 7", "1\n5", "4\n-5 -2 -9 -1", "6\n3 3 3 3 3 3", "5\n0 -1000000000 1000000000 5 1000000000"],
       failure_hints=["", "", "All values negative: don't start min/max at 0.", "Ties: keep the FIRST occurrence.", ""]),

    ex("M7.4", "Second Largest", "medium",
       statement="Read `n` then `n` integers. Display the second largest **distinct** value, or `None` if it does not exist.",
       concept="""Some problems need to remember **two** best values during a single traversal.
Think carefully about duplicates and about how to represent "no value yet" (a flag variable helps).""",
       objectives=["Maintain several running values", "Handle duplicates and missing answers"],
       constraints=["1 ≤ n ≤ 1000", "|values| ≤ 10^9"],
       hints=["Track largest and second; update both when a new maximum appears.",
              "Ignore values equal to the current largest.", "Use a flag has_second instead of a magic value."],
       starter=starter("    int n, a[1000];\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, a[1000];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) scanf("%d", &a[i]);
    int first = a[0], second = 0, has_second = 0;
    for (int i = 1; i < n; i++) {
        if (a[i] > first) { second = first; has_second = 1; first = a[i]; }
        else if (a[i] < first && (!has_second || a[i] > second)) { second = a[i]; has_second = 1; }
    }
    if (has_second) printf("%d\n", second);
    else printf("None\n");
    return 0;
}
''', inputs=["5\n4 9 2 9 7", "3\n5 5 5", "1\n8", "4\n-3 -1 -2 -1", "5\n1 2 3 4 5"]),

    ex("M7.5", "Bubble Sort", "hard",
       statement="""Read `n` then `n` integers. Sort them in **ascending** order with bubble sort and display the sorted
array on one line, then `Swaps: <k>` where `k` is the number of swaps performed.""",
       concept="""**Bubble sort** repeatedly walks through the array and swaps neighbours that are in the wrong order.
After pass `i`, the `i` largest elements are at the end:

```c
for (i = 0; i < n - 1; i++)
    for (j = 0; j < n - 1 - i; j++)
        if (a[j] > a[j + 1]) { swap a[j] and a[j+1] }
```
The number of swaps equals the number of **inversions** - it does not depend on the details of your loop
as long as you only swap out-of-order neighbours.""",
       objectives=["Implement a sorting algorithm", "Swap values with a temporary variable", "Count operations"],
       constraints=["1 ≤ n ≤ 1000"],
       hints=["int tmp = a[j]; a[j] = a[j+1]; a[j+1] = tmp;", "Increment a counter at each swap.",
              "Only swap when a[j] > a[j+1] (strictly), equal values must not be swapped."],
       starter=starter("    int n, a[1000];\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, a[1000], swaps = 0;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) scanf("%d", &a[i]);
    for (int i = 0; i < n - 1; i++)
        for (int j = 0; j < n - 1 - i; j++)
            if (a[j] > a[j + 1]) {
                int t = a[j]; a[j] = a[j + 1]; a[j + 1] = t;
                swaps++;
            }
    for (int i = 0; i < n; i++) printf(i ? " %d" : "%d", a[i]);
    printf("\nSwaps: %d\n", swaps);
    return 0;
}
''', inputs=["5\n5 1 4 2 8", "3\n1 2 3", "4\n4 3 2 1", "1\n7", "6\n3 -1 3 0 -1 2"]),
])

M8 = module("M8", "Strings", "🔤",
            "Manipulate text: arrays of characters ending with '\\0'.",
            ["string manipulation", "common library functions"], [
    ex("M8.1", "String Length", "easy",
       statement="Read a full line of text (it may contain spaces) and display its number of characters (without the newline).",
       concept="""A C **string** is an array of `char` terminated by the special character `'\\0'`.

`fgets(line, size, stdin)` reads a whole line **including** the `'\\n'`. Remove it with:
```c
line[strcspn(line, "\\n")] = '\\0';
```
`strlen(s)` (from `<string.h>`) counts the characters before `'\\0'`.""",
       objectives=["Read a line with fgets", "Use strlen", "Understand the '\\0' terminator"],
       constraints=["Line length ≤ 200"],
       hints=["char line[256]; fgets(line, sizeof line, stdin);", "Remove the trailing newline before calling strlen."],
       starter=starter("    char line[256];\n", "#include <stdio.h>\n#include <string.h>\n"),
       solution=r'''#include <stdio.h>
#include <string.h>

int main(void) {
    char line[256];
    if (!fgets(line, sizeof line, stdin)) line[0] = '\0';
    line[strcspn(line, "\r\n")] = '\0';
    printf("%zu\n", strlen(line));
    return 0;
}
''', inputs=["hello", "Hello World", "a", "C programming is fun!", "   spaces   "]),

    ex("M8.2", "Uppercase Converter", "easy",
       statement="Read a line and display it converted to UPPERCASE. Non-letters stay unchanged.",
       concept="""`<ctype.h>` provides character helpers: `toupper`, `tolower`, `isalpha`, `isdigit`, `isspace`...

Loop until the terminator:
```c
for (int i = 0; s[i] != '\\0'; i++) s[i] = toupper((unsigned char)s[i]);
```""",
       objectives=["Traverse a string until '\\0'", "Use ctype.h functions"],
       constraints=["Line length ≤ 200"],
       hints=["#include <ctype.h>", "Modify the characters in place, then print the string."],
       starter=starter("    char line[256];\n", "#include <stdio.h>\n#include <string.h>\n#include <ctype.h>\n"),
       solution=r'''#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    char s[256];
    if (!fgets(s, sizeof s, stdin)) s[0] = '\0';
    s[strcspn(s, "\r\n")] = '\0';
    for (int i = 0; s[i]; i++) s[i] = (char)toupper((unsigned char)s[i]);
    printf("%s\n", s);
    return 0;
}
''', inputs=["hello world", "C is Fun 123!", "ALREADY", "x", "mIxEd CaSe?"]),

    ex("M8.3", "Palindrome Check", "medium",
       statement="""Read one word and display `<word> is a palindrome` or `<word> is not a palindrome`.
The comparison ignores case (`Level` is a palindrome).""",
       concept="""Compare characters from both ends moving towards the middle:

```c
int i = 0, j = strlen(s) - 1;
while (i < j) { if (s[i] != s[j]) ...; i++; j--; }
```
Use `tolower` to ignore case - but print the word as it was typed.""",
       objectives=["Use two indexes", "Compare characters case-insensitively"],
       constraints=["1 ≤ word length ≤ 100, letters only"],
       hints=["scanf(\"%100s\", word) reads one word.", "Compare tolower(s[i]) and tolower(s[j])."],
       starter=starter("    char word[128];\n    scanf(\"%127s\", word);\n", "#include <stdio.h>\n#include <string.h>\n#include <ctype.h>\n"),
       solution=r'''#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    char w[128];
    scanf("%127s", w);
    int i = 0, j = (int)strlen(w) - 1, ok = 1;
    while (i < j) {
        if (tolower((unsigned char)w[i]) != tolower((unsigned char)w[j])) { ok = 0; break; }
        i++; j--;
    }
    printf("%s is %sa palindrome\n", w, ok ? "" : "not ");
    return 0;
}
''', inputs=["racecar", "hello", "Level", "a", "ab", "Abba"]),

    ex("M8.4", "Vowels and Words", "medium",
       statement="""Read a line and display:
```
Vowels: <number of vowels a e i o u, any case>
Words: <number of words>
```
Words are separated by one or more spaces; the line may start or end with spaces.""",
       concept="""Counting words = counting **transitions** from a space to a non-space character.
Keep a variable `in_word` that remembers whether the previous character was part of a word.""",
       objectives=["Process a string character by character", "Use a state variable"],
       constraints=["Line length ≤ 200"],
       hints=["strchr(\"aeiouAEIOU\", c) returns non-NULL if c is a vowel (check c != '\\0').",
              "A new word starts when c is not a space and in_word == 0."],
       starter=starter("    char line[256];\n", "#include <stdio.h>\n#include <string.h>\n#include <ctype.h>\n"),
       solution=r'''#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    char s[256];
    if (!fgets(s, sizeof s, stdin)) s[0] = '\0';
    s[strcspn(s, "\r\n")] = '\0';
    int vowels = 0, words = 0, in_word = 0;
    for (int i = 0; s[i]; i++) {
        char c = (char)tolower((unsigned char)s[i]);
        if (c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u') vowels++;
        if (isspace((unsigned char)s[i])) in_word = 0;
        else if (!in_word) { in_word = 1; words++; }
    }
    printf("Vowels: %d\nWords: %d\n", vowels, words);
    return 0;
}
''', inputs=["Hello World", "The quick brown fox", "   leading and   multiple   spaces  ", "rhythm", "A E I O U"]),

    ex("M8.5", "Caesar Cipher", "hard",
       statement="""Read an integer shift `k` and then a line of text. Encrypt the text with the Caesar cipher: every letter
is shifted `k` positions in the alphabet (wrapping around), keeping its case. Other characters are unchanged.
`k` may be negative or larger than 26.""",
       concept="""Letters are consecutive integers, so `c - 'a'` gives the position (0-25) of a lowercase letter.
Shift with modular arithmetic: `((pos + k) % 26 + 26) % 26` - the `+ 26` fixes negative remainders.

After `scanf("%d", &k)` the newline is still in the input: consume it (e.g. `getchar()`) before `fgets`.""",
       objectives=["Use character arithmetic", "Handle negative modulo", "Mix scanf and fgets"],
       constraints=["-1000 ≤ k ≤ 1000", "Line length ≤ 200"],
       hints=["Normalise k first: k = ((k % 26) + 26) % 26;", "Lowercase: 'a' + (c - 'a' + k) % 26",
              "Don't forget the newline left by scanf."],
       starter=starter("    int k;\n    char line[256];\n", "#include <stdio.h>\n#include <string.h>\n#include <ctype.h>\n"),
       solution=r'''#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    int k;
    char s[256];
    scanf("%d", &k);
    getchar();
    if (!fgets(s, sizeof s, stdin)) s[0] = '\0';
    s[strcspn(s, "\r\n")] = '\0';
    k = ((k % 26) + 26) % 26;
    for (int i = 0; s[i]; i++) {
        if (s[i] >= 'a' && s[i] <= 'z') s[i] = (char)('a' + (s[i] - 'a' + k) % 26);
        else if (s[i] >= 'A' && s[i] <= 'Z') s[i] = (char)('A' + (s[i] - 'A' + k) % 26);
    }
    printf("%s\n", s);
    return 0;
}
''', inputs=["3\nHello, World!", "1\nxyz", "-3\nKhoor", "26\nUnchanged text", "-1000\nAttack at Dawn 2025"],
       failure_hints=["", "", "Negative shifts must wrap backwards.", "A shift of 26 changes nothing.", "Large negative shift."]),
])

M9 = module("M9", "Pointers", "🎯",
            "Work directly with memory addresses.",
            ["addresses", "dereferencing"], [
    ex("M9.1", "Address and Value", "easy",
       statement="""Read an integer `x`. Create a pointer `p` to `x`, display `Before: <x>`, then **through the pointer only**
double the value (`*p = *p * 2`) and display `After: <x>` (printing `x` itself).""",
       concept="""Every variable lives at an **address** in memory.

```c
int x = 5;
int *p = &x;   /* p holds the address of x      */
*p = 10;       /* dereference: change what p points to -> x is now 10 */
```
`&` = "address of", `*` = "value at address".""",
       objectives=["Declare a pointer", "Use & and *", "Modify a variable through a pointer"],
       constraints=["-10^8 ≤ x ≤ 10^8"],
       hints=["int *p = &x;", "Print x, not *p, to prove x really changed."],
       starter=starter("    int x;\n    scanf(\"%d\", &x);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int x;
    scanf("%d", &x);
    int *p = &x;
    printf("Before: %d\n", x);
    *p = *p * 2;
    printf("After: %d\n", x);
    return 0;
}
''', inputs=["5", "-21", "0", "100000000"]),

    ex("M9.2", "Swap with Pointers", "easy",
       statement="Write `void swap(int *a, int *b)` exchanging two integers. Read `x` and `y`, call `swap(&x, &y)` and display `x = <x>, y = <y>`.",
       concept="""C passes arguments **by value**: a function receives copies. To let a function modify the caller's
variables, pass their **addresses**:

```c
void reset(int *v) { *v = 0; }
reset(&count);
```""",
       objectives=["Pass addresses to functions", "Understand pass-by-value vs pass-by-pointer"],
       constraints=["|x|, |y| ≤ 10^9"],
       hints=["int tmp = *a; *a = *b; *b = tmp;"],
       starter="#include <stdio.h>\n\nvoid swap(int *a, int *b) {\n    /* TODO */\n}\n\nint main(void) {\n    int x, y;\n    scanf(\"%d %d\", &x, &y);\n    swap(&x, &y);\n    printf(\"x = %d, y = %d\\n\", x, y);\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

void swap(int *a, int *b) {
    int t = *a;
    *a = *b;
    *b = t;
}

int main(void) {
    int x, y;
    scanf("%d %d", &x, &y);
    swap(&x, &y);
    printf("x = %d, y = %d\n", x, y);
    return 0;
}
''', inputs=["3 7", "-1 1", "5 5", "0 -1000000000"]),

    ex("M9.3", "Min and Max via Pointers", "medium",
       statement="""Write `void min_max(const int arr[], int n, int *min, int *max)` that stores the smallest and the largest
value through the pointers. Read `n` and `n` integers and display `Min: <a>` and `Max: <b>`.""",
       concept="""A function can only `return` one value, but it can "return" several through **output parameters**
(pointers). This pattern is used everywhere in C (e.g. `scanf` itself!).""",
       objectives=["Use output parameters", "Pass arrays to functions"],
       constraints=["1 ≤ n ≤ 1000"],
       hints=["*min = *max = arr[0]; then loop from 1.", "Call it with min_max(a, n, &mn, &mx);"],
       starter="#include <stdio.h>\n\nvoid min_max(const int arr[], int n, int *min, int *max) {\n    /* TODO */\n}\n\nint main(void) {\n    int n, a[1000], mn, mx;\n    scanf(\"%d\", &n);\n    for (int i = 0; i < n; i++) scanf(\"%d\", &a[i]);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

void min_max(const int arr[], int n, int *min, int *max) {
    *min = *max = arr[0];
    for (int i = 1; i < n; i++) {
        if (arr[i] < *min) *min = arr[i];
        if (arr[i] > *max) *max = arr[i];
    }
}

int main(void) {
    int n, a[1000], mn, mx;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) scanf("%d", &a[i]);
    min_max(a, n, &mn, &mx);
    printf("Min: %d\nMax: %d\n", mn, mx);
    return 0;
}
''', inputs=["5\n3 8 -2 7 4", "1\n9", "4\n-1 -9 -3 -4", "3\n0 0 0"]),

    ex("M9.4", "Pointer Walk", "medium",
       statement="""Read `n` and `n` integers into an array. Using **pointer arithmetic** (`*(p + i)` or `p++`), display the
elements multiplied by 2 on one line, then `Sum: <s>` (sum of the original values).""",
       concept="""An array name converts to a pointer to its first element: `int *p = a;`.
Then `*(p + i)` is the same as `a[i]`, and `p++` moves to the next element
(it advances by `sizeof(int)` bytes automatically).""",
       objectives=["Understand pointer arithmetic", "See the link between arrays and pointers"],
       constraints=["1 ≤ n ≤ 1000", "|values| ≤ 10^6"],
       hints=["for (int *p = a; p < a + n; p++) ...", "Accumulate *p in a long long."],
       starter=starter("    int n, a[1000];\n    scanf(\"%d\", &n);\n    for (int i = 0; i < n; i++) scanf(\"%d\", &a[i]);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, a[1000];
    long long sum = 0;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) scanf("%d", a + i);
    for (int *p = a; p < a + n; p++) {
        printf(p == a ? "%d" : " %d", *p * 2);
        sum += *p;
    }
    printf("\nSum: %lld\n", sum);
    return 0;
}
''', inputs=["4\n1 2 3 4", "1\n-5", "5\n10 -10 0 7 1000000", "3\n2 2 2"]),

    ex("M9.5", "Reverse the Words", "hard",
       statement="""Read a line of words separated by single spaces and display the words in **reverse order**.
Implement a helper `void reverse(char *start, char *end)` that reverses the characters between two pointers
(inclusive) and use it twice: reverse the whole line, then reverse each word.""",
       concept="""**Two-pointer technique**: one pointer at the beginning, one at the end, swap and move them towards each
other. Reversing a whole sentence and then each word puts words in reverse order **in place**,
without an extra array:

`"I love C"` → `"C evol I"` → `"C love I"`""",
       objectives=["Manipulate memory through char pointers", "Apply the two-pointer technique", "Work in place"],
       constraints=["1 ≤ line length ≤ 200", "Words separated by single spaces, no leading/trailing spaces"],
       hints=["while (start < end) { char t = *start; *start++ = *end; *end-- = t; }",
              "Find each word's end by scanning to the next space or '\\0'."],
       starter="#include <stdio.h>\n#include <string.h>\n\nvoid reverse(char *start, char *end) {\n    /* TODO */\n}\n\nint main(void) {\n    char s[256];\n    fgets(s, sizeof s, stdin);\n    s[strcspn(s, \"\\r\\n\")] = '\\0';\n\n    printf(\"%s\\n\", s);\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>
#include <string.h>

void reverse(char *start, char *end) {
    while (start < end) {
        char t = *start;
        *start++ = *end;
        *end-- = t;
    }
}

int main(void) {
    char s[256];
    if (!fgets(s, sizeof s, stdin)) s[0] = '\0';
    s[strcspn(s, "\r\n")] = '\0';
    size_t len = strlen(s);
    if (len > 0) reverse(s, s + len - 1);
    char *w = s;
    while (*w) {
        char *e = w;
        while (*e && *e != ' ') e++;
        reverse(w, e - 1);
        w = *e ? e + 1 : e;
    }
    printf("%s\n", s);
    return 0;
}
''', inputs=["I love C", "hello", "the quick brown fox jumps", "a b c d e", "Pointers are powerful tools"]),
])

M10 = module("M10", "Structures", "🏛️",
             "Group related data into your own types.",
             ["struct", "nested structures"], [
    ex("M10.1", "Point Distance", "easy",
       statement="""Define `struct Point { double x, y; };`. Read two points (`x1 y1 x2 y2`) and display the distance between
them with 2 decimals.""",
       concept="""A **struct** groups several variables (members) under one name:

```c
struct Point { double x; double y; };

struct Point p = {1.0, 2.0};
p.x = 3.5;               /* access a member with . */
```
`sqrt` is in `<math.h>`; distance = √((x2-x1)² + (y2-y1)²).""",
       objectives=["Define a struct", "Access members with the dot operator"],
       constraints=["|coordinates| ≤ 10^4"],
       hints=["struct Point a, b; scanf(\"%lf %lf\", &a.x, &a.y);", "#include <math.h> for sqrt."],
       starter="#include <stdio.h>\n#include <math.h>\n\nstruct Point {\n    double x, y;\n};\n\nint main(void) {\n    struct Point a, b;\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>
#include <math.h>

struct Point { double x, y; };

double distance(struct Point a, struct Point b) {
    double dx = b.x - a.x, dy = b.y - a.y;
    return sqrt(dx * dx + dy * dy);
}

int main(void) {
    struct Point a, b;
    scanf("%lf %lf %lf %lf", &a.x, &a.y, &b.x, &b.y);
    printf("%.2f\n", distance(a, b));
    return 0;
}
''', inputs=["0 0 3 4", "1 1 1 1", "-2 -3 4 5", "0.5 0.5 1.5 2.5"], compare="numeric"),

    ex("M10.2", "Student Record", "easy",
       statement="""Define a `struct Student` with a name (one word), an age (int) and a GPA (float).
Read the three values and display `Name: <name> | Age: <age> | GPA: <gpa with 2 decimals>`.""",
       concept="""Structs can contain arrays, such as a `char name[50]`. Reading into it uses no `&`:
`scanf("%49s", s.name);` because an array already converts to an address.

`typedef` lets you omit the `struct` keyword:
```c
typedef struct { char name[50]; int age; } Person;
Person p;
```""",
       objectives=["Mix member types", "Use typedef", "Read into struct members"],
       constraints=["Name ≤ 49 letters", "0 ≤ GPA ≤ 4"],
       hints=["scanf(\"%49s %d %f\", s.name, &s.age, &s.gpa);"],
       starter="#include <stdio.h>\n\ntypedef struct {\n    /* TODO: name, age, gpa */\n} Student;\n\nint main(void) {\n    Student s;\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

typedef struct {
    char name[50];
    int age;
    float gpa;
} Student;

int main(void) {
    Student s;
    scanf("%49s %d %f", s.name, &s.age, &s.gpa);
    printf("Name: %s | Age: %d | GPA: %.2f\n", s.name, s.age, s.gpa);
    return 0;
}
''', inputs=["Marie 19 3.75", "Pierre 21 2.5", "Daniel 18 4", "Ana 30 0"]),

    ex("M10.3", "Rectangle with Nested Points", "medium",
       statement="""Define `struct Point { int x, y; };` and `struct Rectangle { struct Point top_left; struct Point bottom_right; };`.
Read `x1 y1 x2 y2` (top-left then bottom-right, in screen coordinates where y grows downwards) and display:

```
Area: <width * height>
Perimeter: <2 * (width + height)>
```""",
       concept="""A struct can contain other structs - a **nested structure**. Access goes through each level:

```c
struct Rectangle r;
r.top_left.x = 0;
int width = r.bottom_right.x - r.top_left.x;
```""",
       objectives=["Nest structures", "Chain the dot operator", "Write functions taking structs"],
       constraints=["|coordinates| ≤ 10^4", "x2 ≥ x1 and y2 ≥ y1"],
       hints=["Write int width(struct Rectangle r) and int height(struct Rectangle r) helpers."],
       starter="#include <stdio.h>\n\nstruct Point { int x, y; };\n\nstruct Rectangle {\n    struct Point top_left;\n    struct Point bottom_right;\n};\n\nint main(void) {\n    struct Rectangle r;\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

struct Point { int x, y; };
struct Rectangle { struct Point top_left; struct Point bottom_right; };

int width(struct Rectangle r) { return r.bottom_right.x - r.top_left.x; }
int height(struct Rectangle r) { return r.bottom_right.y - r.top_left.y; }

int main(void) {
    struct Rectangle r;
    scanf("%d %d %d %d", &r.top_left.x, &r.top_left.y, &r.bottom_right.x, &r.bottom_right.y);
    printf("Area: %d\n", width(r) * height(r));
    printf("Perimeter: %d\n", 2 * (width(r) + height(r)));
    return 0;
}
''', inputs=["0 0 4 3", "1 1 1 1", "-5 -5 5 5", "2 3 10 4"]),

    ex("M10.4", "Best Student", "medium",
       statement="""Read `n`, then `n` lines `name grade` (grade is an integer). Display:

```
Best: <name> (<grade>)
Average: <class average, 2 decimals>
```
If several students share the best grade, keep the **first** one.""",
       concept="""An **array of structs** models a table of records:

```c
typedef struct { char name[50]; int grade; } Student;
Student cls[100];
scanf("%49s %d", cls[i].name, &cls[i].grade);
```""",
       objectives=["Use arrays of structs", "Search records"],
       constraints=["1 ≤ n ≤ 100", "0 ≤ grade ≤ 100"],
       hints=["Keep the index of the best student, not a copy.", "(double)sum / n"],
       starter="#include <stdio.h>\n\ntypedef struct {\n    char name[50];\n    int grade;\n} Student;\n\nint main(void) {\n    int n;\n    Student cls[100];\n    scanf(\"%d\", &n);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

typedef struct { char name[50]; int grade; } Student;

int main(void) {
    int n, best = 0;
    long sum = 0;
    Student c[100];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%49s %d", c[i].name, &c[i].grade);
        sum += c[i].grade;
        if (c[i].grade > c[best].grade) best = i;
    }
    printf("Best: %s (%d)\n", c[best].name, c[best].grade);
    printf("Average: %.2f\n", (double)sum / n);
    return 0;
}
''', inputs=["3\nMarie 85\nPierre 92\nDaniel 78", "1\nSolo 50", "4\nAna 90\nBen 90\nCid 70\nDee 60", "2\nX 0\nY 0"],
       compare="numeric"),

    ex("M10.5", "Library Inventory", "hard",
       statement="""Model books with nested structures:

```c
struct Date { int day, month, year; };
struct Book { char title[50]; struct Date published; int copies; };
```
Read `n`, then `n` lines `title day month year copies` (title is one word). Display the books sorted by
publication date (oldest first; equal dates keep input order), each as

```
<title> (<YYYY-MM-DD>) x<copies>
```
then a last line `Total copies: <sum>`.""",
       concept="""Sorting records needs a **comparison function** that compares nested fields in priority order:

```c
int date_cmp(struct Date a, struct Date b) {
    if (a.year != b.year) return a.year - b.year;
    if (a.month != b.month) return a.month - b.month;
    return a.day - b.day;
}
```
Structs can be assigned as a whole (`tmp = books[i];`), which makes swapping easy.
Use a **stable** sort (like insertion sort) so equal dates keep their order. `%04d-%02d-%02d` formats a date.""",
       objectives=["Design nested structures", "Write a comparison function", "Sort an array of structs stably"],
       constraints=["1 ≤ n ≤ 100", "Valid dates, 1 ≤ year ≤ 9999"],
       hints=["Insertion sort is stable: shift elements while date_cmp(prev, cur) > 0.",
              "printf(\"%s (%04d-%02d-%02d) x%d\\n\", ...)"],
       starter="#include <stdio.h>\n\nstruct Date { int day, month, year; };\n\nstruct Book {\n    char title[50];\n    struct Date published;\n    int copies;\n};\n\nint main(void) {\n    int n;\n    struct Book books[100];\n    scanf(\"%d\", &n);\n\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

struct Date { int day, month, year; };
struct Book { char title[50]; struct Date published; int copies; };

int date_cmp(struct Date a, struct Date b) {
    if (a.year != b.year) return a.year - b.year;
    if (a.month != b.month) return a.month - b.month;
    return a.day - b.day;
}

int main(void) {
    int n, total = 0;
    struct Book b[100];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%49s %d %d %d %d", b[i].title, &b[i].published.day, &b[i].published.month,
              &b[i].published.year, &b[i].copies);
        total += b[i].copies;
    }
    for (int i = 1; i < n; i++) {
        struct Book cur = b[i];
        int j = i - 1;
        while (j >= 0 && date_cmp(b[j].published, cur.published) > 0) { b[j + 1] = b[j]; j--; }
        b[j + 1] = cur;
    }
    for (int i = 0; i < n; i++)
        printf("%s (%04d-%02d-%02d) x%d\n", b[i].title, b[i].published.year, b[i].published.month,
               b[i].published.day, b[i].copies);
    printf("Total copies: %d\n", total);
    return 0;
}
''', inputs=["3\nDune 1 8 1965 4\nNeuromancer 1 7 1984 2\nFoundation 1 5 1951 3",
            "1\nSolo 9 9 2009 1",
            "4\nB 2 1 2000 1\nA 1 1 2000 1\nC 1 1 2000 5\nD 31 12 1999 2",
            "3\nX 15 6 2010 0\nY 15 5 2010 7\nZ 14 6 2010 1"]),
])

MODULES = [M6, M7, M8, M9, M10]
