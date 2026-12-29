import sys


FOLD_ASCII = False
MINIMUM = 1
ASCII_LOWERCASE = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
)


def main():
    try:
        source = sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError:
        sys.stderr.buffer.write(b"invalid UTF-8\n")
        return 2

    counts = {}
    for line in source.replace("\r\n", "\n").split("\n"):
        if not line:
            continue
        key = line.translate(ASCII_LOWERCASE) if FOLD_ASCII else line
        counts[key] = counts.get(key, 0) + 1

    for key, count in counts.items():
        if count >= MINIMUM:
            sys.stdout.buffer.write(f"{count}\t{key}\n".encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
