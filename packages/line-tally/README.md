# Line Tally

Turn a stream of lines into a frequency table in first-seen order. For
example, the default build takes `red\nblue\nred` and prints
`2\tred\n1\tblue\n`. Double-quoted spans inside check prose use JSON
string escapes. Encode them as UTF-8 without adding a newline or BOM.

Give a builder just this directory and an empty output location. Ask for
one source file and the exact interpreter command. The default choices
preserve case and include singletons. Repeat with `{"fold_ascii":true,"minimum":2}`
to distinguish a real customization from a hardcoded default. Keep
reports and outputs outside the package.

Use a local interpreter in a disposable offline environment. The build
requests permission to write the designated output only. Verification
requests execution of the reviewed file with fixture streams. At runtime
the program needs only stdin, stdout and stderr. The host decides whether
to authorize each step. The examples assume a byte-preserving pipe and
input small enough for available memory.
