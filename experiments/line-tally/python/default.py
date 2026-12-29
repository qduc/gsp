import sys


FOLD_ASCII = False
MINIMUM = 1
ASCII_LOWERCASE = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
)


def main() -> int:
    try:
        input_text = sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError:
        sys.stderr.buffer.write(b"invalid UTF-8\n")
        return 2

    lines = input_text.split("\n")
    final_index = len(lines) - 1
    counts: dict[str, int] = {}
    for index, line in enumerate(lines):
        if index < final_index:
            line = line.removesuffix("\r")
        if not line:
            continue
        if FOLD_ASCII:
            line = line.translate(ASCII_LOWERCASE)
        counts[line] = counts.get(line, 0) + 1

    for key, count in counts.items():
        if count >= MINIMUM:
            sys.stdout.buffer.write(f"{count}\t{key}\n".encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
