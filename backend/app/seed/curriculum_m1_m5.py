"""Curriculum content, modules M1-M5. See curriculum.py for the format."""
from __future__ import annotations

from .format import ex, module, starter

M1 = module("M1", "Variables and Data Types", "🧮",
            "Store values in memory, read them from the keyboard and display them.",
            ["int", "float", "double", "char", "constants", "scanf", "printf"], [
    ex("M1.1", "Hello, C!", "easy",
       statement="""Write your very first C program: it must display exactly

```
Hello, World!
```

followed by a newline.""",
       concept="""Every C program starts executing in the function **`main`**. To print text we use
**`printf`**, which lives in the standard input/output library `<stdio.h>`.

```c
#include <stdio.h>

int main(void) {
    printf("Hi!\\n");   /* \\n = new line */
    return 0;           /* 0 means "everything went fine" */
}
```""",
       objectives=["Understand the structure of a C program", "Use printf to display text", "Know what \\n does"],
       constraints=["The program reads no input", "Output must match exactly (capital letters, comma, exclamation mark)"],
       hints=["Start from the starter code and replace the comment with a printf call.",
              "Text goes between double quotes: printf(\"...\");",
              "Don't forget \\n at the end of the line."],
       starter=starter("    /* Print Hello, World! here */\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    printf("Hello, World!\n");
    return 0;
}
''', inputs=["", "", ""]),

    ex("M1.2", "Sum of Two Integers", "easy",
       statement="Read two integers `a` and `b` and display their sum.",
       concept="""A **variable** is a named box in memory. In C each variable has a **type**:

| Type | Stores | printf / scanf |
|------|--------|----------------|
| `int` | whole numbers | `%d` |
| `float` | decimal numbers (≈7 digits) | `%f` |
| `double` | decimal numbers (≈15 digits) | `%f` / `%lf` |
| `char` | one character | `%c` |

`scanf` reads from the keyboard. It needs the **address** of the variable, hence the `&`:

```c
int age;
scanf("%d", &age);
printf("You are %d\\n", age);
```""",
       objectives=["Declare int variables", "Read integers with scanf", "Display a computed value"],
       constraints=["-1 000 000 ≤ a, b ≤ 1 000 000", "Print only the number"],
       hints=["Declare two int variables, e.g. int a, b;",
              "scanf(\"%d %d\", &a, &b); reads both numbers.",
              "printf(\"%d\\n\", a + b);"],
       starter=starter("    int a, b;\n    /* read a and b, then print a + b */\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d\n", a + b);
    return 0;
}
''', inputs=["3 4", "10 -25", "0 0", "1000000 1000000", "-7 -8"],
       failure_hints=["", "", "Check what happens with zeros.", "Large values: is int enough?", "Two negative numbers."]),

    ex("M1.3", "Temperature Converter", "medium",
       statement="""Read a temperature in degrees **Celsius** (a decimal number) and display it in **Fahrenheit**
with exactly **2 decimals**.

Formula: `F = C × 9 / 5 + 32`""",
       concept="""Decimal numbers use `float` or `double`. Beware of **integer division**:
`9 / 5` equals `1` in C, because both operands are integers! Write `9.0 / 5.0` instead.

To control decimals: `printf("%.2f", x)` prints `x` with 2 digits after the point.
To read a `double` with scanf use **`%lf`**.""",
       objectives=["Use double variables", "Avoid integer division", "Format decimals with %.2f"],
       constraints=["-273.15 ≤ C ≤ 1000", "Output: one number with 2 decimals"],
       hints=["double c; scanf(\"%lf\", &c);", "9 / 5 is 1 in C. Use 9.0 / 5.0.", "printf(\"%.2f\\n\", f);"],
       starter=starter("    double celsius;\n    /* read, convert, print */\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    double c;
    scanf("%lf", &c);
    printf("%.2f\n", c * 9.0 / 5.0 + 32.0);
    return 0;
}
''', inputs=["100", "-40", "37.5", "0", "-273.15"], compare="numeric",
       failure_hints=["", "", "", "Did you use integer division 9/5?", ""]),

    ex("M1.4", "Circle Area", "medium",
       statement="""Write a program that reads a radius and displays the area of a circle with **2 decimals**.

Formula: `Area = PI × r × r` with `PI = 3.14159`.""",
       concept="""A **constant** is a value that never changes. Two ways in C:

```c
#define PI 3.14159          /* preprocessor constant (text replacement) */
const double TAU = 6.28318; /* typed constant, cannot be modified */
```

Using named constants makes programs readable and easy to change.""",
       objectives=["Define constants with #define or const", "Compute with floating point numbers"],
       constraints=["0 ≤ r ≤ 10 000", "Use PI = 3.14159"],
       hints=["Use float or double variables.", "#define PI 3.14159 goes above main.",
              "printf(\"%.2f\\n\", PI * r * r);"],
       starter="#include <stdio.h>\n\n#define PI 3.14159\n\nint main(void) {\n    double r;\n    /* your code here */\n    return 0;\n}\n",
       solution=r'''#include <stdio.h>

#define PI 3.14159

int main(void) {
    double r;
    scanf("%lf", &r);
    printf("%.2f\n", PI * r * r);
    return 0;
}
''', inputs=["5", "1", "0", "2.5", "100"], compare="numeric"),

    ex("M1.5", "Data Type Inspector", "hard",
       statement="""Read, in this order, an **integer**, a **decimal number** and a **character**, then display:

```
int: <the integer>
double: <the decimal, 3 decimals>
char: <the character> (ASCII <its code>)
next char: <the following character in the ASCII table>
```""",
       concept="""A `char` is really a small integer: its **ASCII code**. `'A'` is 65, `'B'` is 66...
So `c + 1` is the next character, and `printf("%d", c)` shows the code.

Careful when reading a char after a number: the space/newline is still waiting in the input!
Write `scanf(" %c", &c)` - the **space before %c** skips whitespace.""",
       objectives=["Mix several types in one program", "Understand char as a number", "Skip whitespace with \" %c\""],
       constraints=["The character is a printable, non-space ASCII character other than '~'"],
       hints=["scanf(\"%d %lf %c\", &i, &d, &c); works if you put spaces between the conversions.",
              "printf(\"%c\", c) prints the character, printf(\"%d\", c) its code.",
              "The next character is (char)(c + 1)."],
       starter=starter("    int i;\n    double d;\n    char c;\n    /* your code here */\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int i;
    double d;
    char c;
    scanf("%d %lf %c", &i, &d, &c);
    printf("int: %d\n", i);
    printf("double: %.3f\n", d);
    printf("char: %c (ASCII %d)\n", c, c);
    printf("next char: %c\n", c + 1);
    return 0;
}
''', inputs=["42 3.14159 A", "-7 0.5 z", "0 -2.25 0", "123456 1000.125 #", "1 1 a"], compare="tokens"),
])

M2 = module("M2", "Operators and Expressions", "➗",
            "Combine values with arithmetic, relational and logical operators.",
            ["arithmetic operators", "relational operators", "logical operators", "precedence"], [
    ex("M2.1", "Arithmetic Calculator", "easy",
       statement="""Read two integers `a` and `b` (`b ≠ 0`) and display five lines:

```
a + b = <sum>
a - b = <difference>
a * b = <product>
a / b = <integer quotient>
a % b = <remainder>
```
(with the real numbers instead of `a` and `b`, see the example).""",
       concept="""C has five arithmetic operators: `+ - * / %`.
With integers, `/` is the **integer division** (`7 / 2 == 3`) and `%` is the **remainder** (`7 % 2 == 1`).
The sign of `%` follows the left operand: `-7 % 2 == -1`.""",
       objectives=["Use the five arithmetic operators", "Understand integer division and modulo"],
       constraints=["-10 000 ≤ a, b ≤ 10 000", "b ≠ 0"],
       hints=["printf(\"%d + %d = %d\\n\", a, b, a + b);", "To print a % sign in printf, write %%."],
       starter=starter("    int a, b;\n    scanf(\"%d %d\", &a, &b);\n    /* print the 5 lines */\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d + %d = %d\n", a, b, a + b);
    printf("%d - %d = %d\n", a, b, a - b);
    printf("%d * %d = %d\n", a, b, a * b);
    printf("%d / %d = %d\n", a, b, a / b);
    printf("%d %% %d = %d\n", a, b, a % b);
    return 0;
}
''', inputs=["17 5", "6 3", "-17 5", "0 9", "100 -7"]),

    ex("M2.2", "Comparing Numbers", "easy",
       statement="""Read two integers `a` and `b` and display the result (0 or 1) of each comparison:

```
a == b: <0 or 1>
a != b: ...
a < b: ...
a > b: ...
a <= b: ...
a >= b: ...
```
(literally `a` and `b`, not their values).""",
       concept="""Relational operators compare two values and produce an **int**: `1` for true, `0` for false.

`==` equal, `!=` different, `<`, `>`, `<=`, `>=`.

**Watch out:** `=` assigns, `==` compares. Writing `if (x = 5)` is a classic bug!""",
       objectives=["Use the six relational operators", "Know that true is 1 and false is 0 in C"],
       constraints=["-1 000 000 ≤ a, b ≤ 1 000 000"],
       hints=["printf(\"a == b: %d\\n\", a == b);"],
       starter=starter("    int a, b;\n    scanf(\"%d %d\", &a, &b);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("a == b: %d\n", a == b);
    printf("a != b: %d\n", a != b);
    printf("a < b: %d\n", a < b);
    printf("a > b: %d\n", a > b);
    printf("a <= b: %d\n", a <= b);
    printf("a >= b: %d\n", a >= b);
    return 0;
}
''', inputs=["3 8", "5 5", "10 -2", "-4 -4", "0 1"]),

    ex("M2.3", "Seconds Converter", "medium",
       statement="""Read a number of seconds and display it as `H:MM:SS`
(minutes and seconds always on 2 digits).""",
       concept="""Integer division and modulo are perfect for unit conversions:

```c
hours   = total / 3600;
minutes = (total % 3600) / 60;
seconds = total % 60;
```
`printf("%02d", x)` pads with zeros to 2 digits.""",
       objectives=["Use / and % together", "Pad numbers with %02d"],
       constraints=["0 ≤ seconds ≤ 10 000 000"],
       hints=["1 hour = 3600 seconds.", "printf(\"%d:%02d:%02d\\n\", h, m, s);"],
       starter=starter("    int total;\n    scanf(\"%d\", &total);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int t;
    scanf("%d", &t);
    printf("%d:%02d:%02d\n", t / 3600, (t % 3600) / 60, t % 60);
    return 0;
}
''', inputs=["3661", "45", "0", "86399", "10000000"]),

    ex("M2.4", "Leap Year Expression", "medium",
       statement="""Read a year and print `1` if it is a leap year, `0` otherwise - **using a single expression**
(no `if` yet!).

A year is a leap year if it is divisible by 4 **and not** by 100, **or** if it is divisible by 400.""",
       concept="""Logical operators combine conditions:

| Operator | Meaning |
|---|---|
| `&&` | AND - true if both are true |
| `\\|\\|` | OR - true if at least one is true |
| `!` | NOT |

`&&` has **higher precedence** than `||`; use parentheses to make intent clear.""",
       objectives=["Combine conditions with && and ||", "Translate an English rule into an expression"],
       constraints=["1 ≤ year ≤ 100 000"],
       hints=["\"divisible by 4\" is year % 4 == 0.", "(A && B) || C"],
       starter=starter("    int year;\n    scanf(\"%d\", &year);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int y;
    scanf("%d", &y);
    printf("%d\n", (y % 4 == 0 && y % 100 != 0) || y % 400 == 0);
    return 0;
}
''', inputs=["2024", "1900", "2000", "2023", "2100"],
       failure_hints=["", "", "Years divisible by 400 are leap years.", "", "Divisible by 100 but not by 400."]),

    ex("M2.5", "Precedence Puzzle", "hard",
       statement="""Read three integers `a`, `b`, `c` (`c ≠ 0`) and display:

```
a + b * c = ...
(a + b) * c = ...
a - b / c = ...
a % c + b * 2 = ...
!a || b && c = ...
average = ... (2 decimals, real division)
```""",
       concept="""**Precedence** decides which operator is applied first (highest first):

1. `!` unary minus, casts
2. `* / %`
3. `+ -`
4. `< <= > >=`
5. `== !=`
6. `&&`
7. `||`

Operators of equal precedence are evaluated left to right.
To force a real division, **cast** one operand: `(double)sum / 3`.""",
       objectives=["Predict evaluation order", "Use parentheses", "Cast to double to avoid integer division"],
       constraints=["-1000 ≤ a, b, c ≤ 1000", "c ≠ 0"],
       hints=["Let C evaluate the expressions exactly as written; don't add parentheses that change them.",
              "(a + b + c) / 3 is an integer division!", "Use (double)(a + b + c) / 3."],
       starter=starter("    int a, b, c;\n    scanf(\"%d %d %d\", &a, &b, &c);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int a, b, c;
    scanf("%d %d %d", &a, &b, &c);
    printf("a + b * c = %d\n", a + b * c);
    printf("(a + b) * c = %d\n", (a + b) * c);
    printf("a - b / c = %d\n", a - b / c);
    printf("a %% c + b * 2 = %d\n", a % c + b * 2);
    printf("!a || b && c = %d\n", !a || b && c);
    printf("average = %.2f\n", (double)(a + b + c) / 3);
    return 0;
}
''', inputs=["2 3 4", "0 5 1", "10 0 3", "-7 2 -3", "1 1 1"]),
])

M3 = module("M3", "Conditional Statements", "🔀",
            "Make decisions: execute code only when a condition is true.",
            ["if", "if else", "else if"], [
    ex("M3.1", "Positive, Negative or Zero", "easy",
       statement="Read an integer and display `positive`, `negative` or `zero`.",
       concept="""```c
if (condition) {
    /* executed when condition is true (non-zero) */
} else if (other_condition) {
    ...
} else {
    /* executed otherwise */
}
```
Only **one** branch of an if / else if / else chain is executed.""",
       objectives=["Write an if / else if / else chain"],
       constraints=["-10^9 ≤ n ≤ 10^9"],
       hints=["Three cases: n > 0, n < 0, otherwise.", "Use else for the last case."],
       starter=starter("    int n;\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n;
    scanf("%d", &n);
    if (n > 0) {
        printf("positive\n");
    } else if (n < 0) {
        printf("negative\n");
    } else {
        printf("zero\n");
    }
    return 0;
}
''', inputs=["5", "-3", "0", "1000000000", "-1"]),

    ex("M3.2", "Even or Odd", "easy",
       statement="Read an integer `n` and display `n is even` or `n is odd` (with the value of n).",
       concept="""A number is even when the remainder of its division by 2 is zero: `n % 2 == 0`.

**Watch out:** For negative numbers `-3 % 2` is `-1`, not `1`. Testing `n % 2 == 0` (or `!= 0`) works for both signs.""",
       objectives=["Use if / else", "Use the modulo operator in a condition"],
       constraints=["-10^9 ≤ n ≤ 10^9"],
       hints=["if (n % 2 == 0) ... else ...", "What does -3 % 2 give? Test with negative numbers."],
       starter=starter("    int n;\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n;
    scanf("%d", &n);
    if (n % 2 == 0)
        printf("%d is even\n", n);
    else
        printf("%d is odd\n", n);
    return 0;
}
''', inputs=["4", "7", "0", "-3", "-10"],
       failure_hints=["", "", "Zero is even.", "Negative odd numbers: -3 % 2 is -1, not 1.", ""]),

    ex("M3.3", "Letter Grade", "medium",
       statement="""Read a score (integer) and display its letter grade:

| Score | Grade |
|---|---|
| 90-100 | A |
| 80-89 | B |
| 70-79 | C |
| 60-69 | D |
| 0-59 | F |

If the score is below 0 or above 100, display `Invalid score`.""",
       concept="""With an `else if` chain, conditions are tested **in order** and the first true one wins.
Order your tests from the highest threshold down, so each test can be simple:

```c
if (score >= 90) ...
else if (score >= 80) ...   /* here we already know score < 90 */
```""",
       objectives=["Order conditions in an else-if chain", "Validate input ranges"],
       constraints=["-1000 ≤ score ≤ 1000"],
       hints=["Check validity first: if (score < 0 || score > 100).", "Then go from A down to F."],
       starter=starter("    int score;\n    scanf(\"%d\", &score);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int s;
    scanf("%d", &s);
    if (s < 0 || s > 100) printf("Invalid score\n");
    else if (s >= 90) printf("A\n");
    else if (s >= 80) printf("B\n");
    else if (s >= 70) printf("C\n");
    else if (s >= 60) printf("D\n");
    else printf("F\n");
    return 0;
}
''', inputs=["95", "42", "80", "101", "-5", "60", "79"],
       failure_hints=["", "", "Boundary: exactly 80.", "Above 100 is invalid.", "Below 0 is invalid.", "Boundary: exactly 60.", ""]),

    ex("M3.4", "Leap Year", "medium",
       statement="""Read a year and display `<year> is a leap year` or `<year> is not a leap year`.

Rules: divisible by 4 → leap, **except** divisible by 100 → not leap, **except** divisible by 400 → leap.""",
       concept="""Nested conditions can express exceptions to rules:

```c
if (y % 400 == 0) leap = 1;
else if (y % 100 == 0) leap = 0;
else if (y % 4 == 0) leap = 1;
else leap = 0;
```
Start with the most specific rule!""",
       objectives=["Express rules with exceptions", "Store a decision in a variable"],
       constraints=["1 ≤ year ≤ 100 000"],
       hints=["Test 400 first, then 100, then 4."],
       starter=starter("    int year;\n    scanf(\"%d\", &year);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int y, leap;
    scanf("%d", &y);
    if (y % 400 == 0) leap = 1;
    else if (y % 100 == 0) leap = 0;
    else if (y % 4 == 0) leap = 1;
    else leap = 0;
    if (leap) printf("%d is a leap year\n", y);
    else printf("%d is not a leap year\n", y);
    return 0;
}
''', inputs=["2024", "2023", "1900", "2000", "2400", "1"]),

    ex("M3.5", "Triangle Classifier", "hard",
       statement="""Read three side lengths (integers). Display:

* `Not a triangle` if any side is ≤ 0 or if the triangle inequality fails
  (each side must be **strictly less** than the sum of the other two);
* otherwise the type on the first line - `Equilateral`, `Isosceles` or `Scalene` -
  and on a second line `Right triangle: yes` or `Right triangle: no`.""",
       concept="""Complex decisions are easier when split into steps and stored in well named variables:

```c
int valid = a > 0 && b > 0 && c > 0 && a < b + c && ...;
int right = a*a + b*b == c*c || ...;
```
Then use these flags in simple `if` statements.""",
       objectives=["Decompose a complex decision", "Combine logical operators", "Use boolean flags"],
       constraints=["-1000 ≤ a, b, c ≤ 1000"],
       hints=["Validate first, then classify.", "Equilateral: all three equal. Isosceles: exactly two equal.",
              "Right triangle: test the Pythagorean relation for each side as hypotenuse."],
       starter=starter("    int a, b, c;\n    scanf(\"%d %d %d\", &a, &b, &c);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int a, b, c;
    scanf("%d %d %d", &a, &b, &c);
    if (a <= 0 || b <= 0 || c <= 0 || a >= b + c || b >= a + c || c >= a + b) {
        printf("Not a triangle\n");
        return 0;
    }
    if (a == b && b == c) printf("Equilateral\n");
    else if (a == b || b == c || a == c) printf("Isosceles\n");
    else printf("Scalene\n");
    int right = a * a + b * b == c * c || a * a + c * c == b * b || b * b + c * c == a * a;
    printf("Right triangle: %s\n", right ? "yes" : "no");
    return 0;
}
''', inputs=["3 4 5", "2 2 2", "1 2 3", "5 5 8", "0 4 4", "13 5 12", "-3 4 5"],
       failure_hints=["", "", "Degenerate triangle: 1 + 2 is not strictly greater than 3.", "", "A side of length 0 is invalid.",
                      "The hypotenuse is not always the last side.", "Negative sides are invalid."]),
])

M4 = module("M4", "Switch Statements", "🎛️",
            "Choose between many fixed values elegantly with switch.",
            ["switch", "case", "break", "default"], [
    ex("M4.1", "Day of the Week", "easy",
       statement="Read a number between 1 and 7 and display the day name (`1` → `Monday` ... `7` → `Sunday`). Otherwise display `Invalid day`.",
       concept="""```c
switch (expression) {
    case 1:
        printf("one\\n");
        break;          /* leave the switch */
    case 2:
        printf("two\\n");
        break;
    default:            /* none of the cases matched */
        printf("other\\n");
}
```
`switch` works with **integer** values (int, char), not with strings or doubles.""",
       objectives=["Write a switch with several cases", "Use break and default"],
       constraints=["-100 ≤ n ≤ 100"],
       hints=["One case per day, each ending with break.", "default handles invalid numbers."],
       starter=starter("    int day;\n    scanf(\"%d\", &day);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int d;
    scanf("%d", &d);
    switch (d) {
        case 1: printf("Monday\n"); break;
        case 2: printf("Tuesday\n"); break;
        case 3: printf("Wednesday\n"); break;
        case 4: printf("Thursday\n"); break;
        case 5: printf("Friday\n"); break;
        case 6: printf("Saturday\n"); break;
        case 7: printf("Sunday\n"); break;
        default: printf("Invalid day\n");
    }
    return 0;
}
''', inputs=["1", "6", "7", "0", "-2", "3"]),

    ex("M4.2", "Vowel or Consonant", "easy",
       statement="""Read one character. Display `vowel` if it is a, e, i, o, u, y (lower or upper case),
`consonant` for any other letter and `not a letter` otherwise.""",
       concept="""Cases without `break` **fall through** to the next one. This lets several values share code:

```c
switch (c) {
    case 'a': case 'A':
    case 'e': case 'E':
        printf("vowel\\n");
        break;
}
```
Characters are integers, so `switch` on a `char` is allowed.""",
       objectives=["Use fall-through to group cases", "Switch on characters"],
       constraints=["Input is a single printable character"],
       hints=["Group the 12 vowel cases together.",
              "In default, check if it is a letter: (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')."],
       starter=starter("    char c;\n    scanf(\" %c\", &c);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    char c;
    scanf(" %c", &c);
    switch (c) {
        case 'a': case 'e': case 'i': case 'o': case 'u': case 'y':
        case 'A': case 'E': case 'I': case 'O': case 'U': case 'Y':
            printf("vowel\n");
            break;
        default:
            if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'))
                printf("consonant\n");
            else
                printf("not a letter\n");
    }
    return 0;
}
''', inputs=["a", "k", "E", "7", "Z", "?"]),

    ex("M4.3", "Simple Calculator", "medium",
       statement="""Read an expression `a op b` where `a` and `b` are integers and `op` is one of `+ - * / %`.
Display the integer result.

* Division or modulo by 0 → `Error: division by zero`
* Any other operator → `Error: unknown operator`""",
       concept="""Reading mixed input: `scanf("%d %c %d", &a, &op, &b)` reads an int, skips spaces, reads a
character, then another int. A `switch` on `op` selects the operation.""",
       objectives=["Switch on an operator character", "Handle error cases inside cases"],
       constraints=["-10 000 ≤ a, b ≤ 10 000"],
       hints=["case '/': if (b == 0) ... else ...; break;", "default: for unknown operators."],
       starter=starter("    int a, b;\n    char op;\n    scanf(\"%d %c %d\", &a, &op, &b);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int a, b;
    char op;
    scanf("%d %c %d", &a, &op, &b);
    switch (op) {
        case '+': printf("%d\n", a + b); break;
        case '-': printf("%d\n", a - b); break;
        case '*': printf("%d\n", a * b); break;
        case '/':
        case '%':
            if (b == 0) printf("Error: division by zero\n");
            else printf("%d\n", op == '/' ? a / b : a % b);
            break;
        default: printf("Error: unknown operator\n");
    }
    return 0;
}
''', inputs=["6 * 7", "20 / 3", "5 / 0", "9 % 4", "3 ^ 2", "-8 - 12", "7 % 0"]),

    ex("M4.4", "Days in a Month", "medium",
       statement="""Read a month number (1-12) and a year. Display the number of days in that month.
February has 29 days in leap years. Invalid month → `Invalid month`.""",
       concept="""Fall-through makes grouping natural:

```c
switch (month) {
    case 4: case 6: case 9: case 11:
        days = 30; break;
    case 2:
        days = leap ? 29 : 28; break;
    ...
}
```""",
       objectives=["Group many cases", "Combine switch with a condition"],
       constraints=["1 ≤ year ≤ 100 000"],
       hints=["Months with 31 days: 1 3 5 7 8 10 12.", "Reuse your leap year expression from M2.4."],
       starter=starter("    int month, year;\n    scanf(\"%d %d\", &month, &year);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int m, y;
    scanf("%d %d", &m, &y);
    switch (m) {
        case 1: case 3: case 5: case 7: case 8: case 10: case 12:
            printf("31\n"); break;
        case 4: case 6: case 9: case 11:
            printf("30\n"); break;
        case 2:
            printf("%d\n", ((y % 4 == 0 && y % 100 != 0) || y % 400 == 0) ? 29 : 28); break;
        default:
            printf("Invalid month\n");
    }
    return 0;
}
''', inputs=["2 2024", "4 2023", "2 1900", "12 2020", "13 2020", "2 2000", "0 1999"]),

    ex("M4.5", "Mini ATM", "hard",
       statement="""Simulate an ATM. Read the current balance (decimal), an option and an amount (decimal):

| Option | Action |
|---|---|
| 1 | Deposit `amount` |
| 2 | Withdraw `amount` |
| 3 | Check balance (amount is ignored) |

Display `Balance: X` with 2 decimals after the operation.

* Amount ≤ 0 for options 1 or 2 → `Invalid amount`
* Withdrawal larger than the balance → `Insufficient funds` (balance unchanged, do **not** print it)
* Other option → `Invalid option`""",
       concept="""Real programs mix control structures: a `switch` selects the operation and `if` statements
inside each `case` validate the data. Keep each case short and always end it with `break`.""",
       objectives=["Combine switch and if", "Validate user input", "Work with doubles"],
       constraints=["0 ≤ balance ≤ 10^6", "-10^6 ≤ amount ≤ 10^6"],
       hints=["Check option first, then validate the amount inside the case.",
              "Print the balance only when the operation succeeded."],
       starter=starter("    double balance, amount;\n    int option;\n    scanf(\"%lf %d %lf\", &balance, &option, &amount);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    double bal, amt;
    int opt;
    scanf("%lf %d %lf", &bal, &opt, &amt);
    switch (opt) {
        case 1:
            if (amt <= 0) { printf("Invalid amount\n"); break; }
            bal += amt;
            printf("Balance: %.2f\n", bal);
            break;
        case 2:
            if (amt <= 0) { printf("Invalid amount\n"); break; }
            if (amt > bal) { printf("Insufficient funds\n"); break; }
            bal -= amt;
            printf("Balance: %.2f\n", bal);
            break;
        case 3:
            printf("Balance: %.2f\n", bal);
            break;
        default:
            printf("Invalid option\n");
    }
    return 0;
}
''', inputs=["100 1 50", "100 2 30.5", "100 2 150", "250.75 3 0", "100 1 -5", "100 7 10", "80 2 80"],
       compare="numeric"),
])

M5 = module("M5", "Loops", "🔁",
            "Repeat instructions with while, do-while and for.",
            ["while", "do while", "for"], [
    ex("M5.1", "Count to N", "easy",
       statement="Read a positive integer `N` and display the numbers from 1 to N on one line, separated by single spaces.",
       concept="""The `for` loop has three parts: **initialisation; condition; update**.

```c
for (int i = 1; i <= 5; i++) {
    printf("%d ", i);
}
```
The body runs while the condition is true; `i++` adds 1 after each iteration.""",
       objectives=["Write a for loop", "Control separators in output"],
       constraints=["1 ≤ N ≤ 1000"],
       hints=["Print a space before every number except the first: if (i > 1) printf(\" \");",
              "End with a newline after the loop."],
       starter=starter("    int n;\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n;
    scanf("%d", &n);
    for (int i = 1; i <= n; i++) {
        if (i > 1) printf(" ");
        printf("%d", i);
    }
    printf("\n");
    return 0;
}
''', inputs=["5", "1", "10", "100"]),

    ex("M5.2", "Sum from 1 to N", "easy",
       statement="Read an integer `N ≥ 0` and display the sum `1 + 2 + ... + N` using a **while** loop.",
       concept="""```c
int i = 1;
while (i <= n) {
    sum += i;   /* same as sum = sum + i */
    i++;
}
```
An **accumulator** variable (`sum`) must be initialised to 0 **before** the loop.
For big sums use `long long` (printed with `%lld`).""",
       objectives=["Write a while loop", "Use an accumulator"],
       constraints=["0 ≤ N ≤ 1 000 000"],
       hints=["Initialise sum to 0.", "1 + ... + 1 000 000 does not fit in an int: use long long."],
       starter=starter("    int n;\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, i = 1;
    long long sum = 0;
    scanf("%d", &n);
    while (i <= n) {
        sum += i;
        i++;
    }
    printf("%lld\n", sum);
    return 0;
}
''', inputs=["5", "100", "0", "1", "1000000"],
       failure_hints=["", "", "N = 0: the sum is empty.", "", "Overflow: use long long."]),

    ex("M5.3", "Multiplication Table", "medium",
       statement="Read an integer `N` and display its multiplication table from 1 to 10 in the form `N x i = result`.",
       concept="""Loops are ideal for producing structured output. The loop variable can be used inside the body
in any computation: `printf("%d x %d = %d\\n", n, i, n * i);`""",
       objectives=["Use the loop counter in computations"],
       constraints=["-1000 ≤ N ≤ 1000"],
       hints=["for (int i = 1; i <= 10; i++)"],
       starter=starter("    int n;\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n;
    scanf("%d", &n);
    for (int i = 1; i <= 10; i++)
        printf("%d x %d = %d\n", n, i, n * i);
    return 0;
}
''', inputs=["7", "1", "0", "-3", "12"]),

    ex("M5.4", "Input Validator", "medium",
       statement="""Read integers one by one until you read one between **1 and 10** (inclusive).
For each invalid number display `Invalid: X`. For the valid one display `Accepted: X` and stop.""",
       concept="""The **do-while** loop runs its body **at least once** and tests the condition at the end -
perfect for "ask until the answer is valid":

```c
do {
    scanf("%d", &x);
} while (x < 1 || x > 10);
```""",
       objectives=["Use do-while", "Validate input repeatedly"],
       constraints=["At most 100 numbers", "The input always contains a valid number"],
       hints=["Inside the loop: read, then print Invalid if out of range.",
              "The loop condition is the opposite of 'valid'."],
       starter=starter("    int x;\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int x;
    do {
        scanf("%d", &x);
        if (x < 1 || x > 10) printf("Invalid: %d\n", x);
    } while (x < 1 || x > 10);
    printf("Accepted: %d\n", x);
    return 0;
}
''', inputs=["15 -2 7", "5", "0 11 100 10", "1", "-5 -5 -5 3 8"]),

    ex("M5.5", "Prime Numbers up to N", "hard",
       statement="Read an integer `N` and display all prime numbers ≤ N on one line separated by spaces. If there are none, display `None`.",
       concept="""**Nested loops**: an outer loop over candidates, an inner loop testing divisors.

A number `p ≥ 2` is prime if no `d` with `2 ≤ d` and `d * d ≤ p` divides it.
Testing only up to √p makes the program much faster.

Use a **flag** variable to remember if a divisor was found, and `break` to exit the inner loop early.""",
       objectives=["Write nested loops", "Use break and flags", "Think about efficiency"],
       constraints=["-100 ≤ N ≤ 100 000", "Time limit: 2 seconds"],
       hints=["1 is not prime; neither are numbers < 2.", "Inner loop: for (d = 2; d * d <= p; d++)",
              "Count how many you printed to know if you must print None."],
       starter=starter("    int n;\n    scanf(\"%d\", &n);\n"),
       solution=r'''#include <stdio.h>

int main(void) {
    int n, count = 0;
    scanf("%d", &n);
    for (int p = 2; p <= n; p++) {
        int prime = 1;
        for (int d = 2; d * d <= p; d++) {
            if (p % d == 0) { prime = 0; break; }
        }
        if (prime) {
            if (count > 0) printf(" ");
            printf("%d", p);
            count++;
        }
    }
    if (count == 0) printf("None");
    printf("\n");
    return 0;
}
''', inputs=["20", "2", "1", "-5", "30000"],
       failure_hints=["", "", "1 is not a prime number.", "Negative N: no primes.", "Large N: is your algorithm fast enough?"]),
])

MODULES = [M1, M2, M3, M4, M5]
