"""Fast run-length decoder: one RLE line in, decoded line out.

Reads the single file in MAKEFUN_INPUT_DIR (default /input) and writes
the decoded string plus one LF to the matching .out file in
MAKEFUN_OUTPUT_DIR (default /output).  No re: importing it costs more
CPU than decoding.  Path choice is in decode().
"""

import os

_COUNT_VALUES = None  # {b'1': 1, ..., b'255': 255}, built on demand


def _count_values():
    global _COUNT_VALUES
    if _COUNT_VALUES is None:
        _COUNT_VALUES = {str(i).encode(): i for i in range(1, 256)}
    return _COUNT_VALUES


def _decode_split(data, letters):
    """Split counts out with translate/split; letters are data with the
    digits deleted (one per pair).  Counts above 255 miss the dict, come
    back as 0, make an empty piece, and are fixed up with int()."""
    from itertools import repeat
    from operator import mul

    to_space = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz\n", b" " * 27)
    counts = data.translate(to_space).split()
    letters = letters.decode()
    pieces = list(map(mul, letters,
                      map(_count_values().get, counts, repeat(0))))
    pos = 0
    while True:
        try:
            i = pieces.index("", pos)
        except ValueError:
            break
        pieces[i] = letters[i] * int(counts[i])
        pos = i + 1
    return "".join(pieces).encode()


def _decode_block(block):
    """A run of consecutive multi-digit pairs, no trailing LF."""
    if len(block) > 240:
        return _decode_split(block, block.translate(None, b"0123456789")).decode()
    out, i, n = [], 0, len(block)
    while i < n:
        j = i + 1
        while j < n and 48 <= block[j] <= 57:
            j += 1
        out.append(chr(block[i]) * int(block[i + 1:j]))
        i = j
    return "".join(out)


def _decode_small(data):
    """Plain byte loop for short inputs; builds no tables."""
    out, letter, count = [], 0, 0
    for byte in data:
        if byte >= 97:  # a-z starts a pair
            if count:
                out.append(bytes((letter,)) * count)
            letter, count = byte, 0
        elif byte >= 48:  # 0-9 extends the count
            count = count * 10 + byte - 48
    if count:
        out.append(bytes((letter,)) * count)
    return b"".join(out)


def decode(data):
    """Decode one RLE line (bytes ending in LF) to bytes, no LF.

    Small inputs take the byte loop.  When multi-digit counts are rare
    or concentrated in a few blocks, stretches of one-digit pairs are
    expanded in bulk: each pair read as one UTF-16 code unit (letter in
    the low byte, digit in the high byte) and expanded by
    str.translate, with the multi-digit blocks decoded separately.
    Otherwise counts are split out and looked up (_decode_split).
    """
    if not data.endswith(b"\n"):
        data += b"\n"
    if len(data) < 2000:
        return _decode_small(data)
    letters = data.translate(None, b"0123456789\n")
    pairs = len(letters)
    if pairs < 5000:
        return _decode_small(data)
    # Digit positions beyond each count's first digit; also the number
    # of digit-digit adjacencies in the line.
    extra_digits = len(data) - 1 - 2 * pairs
    mask_table = bytes.maketrans(
        b"abcdefghijklmnopqrstuvwxyz0123456789", b"L" * 26 + b"D" * 10)
    if extra_digits > 1500:
        if extra_digits > pairs // 4:
            return _decode_split(data, letters)
        # Bulk path pays only if multi-digit counts sit in a few blocks,
        # not scattered pair by pair.  In the letter/digit mask a block
        # preceded by a one-digit pair shows up as LDLDD; estimate the
        # block count from a sample.
        sample = data[:32768]
        blocks = sample.translate(mask_table).count(b"LDLDD")
        if blocks * len(data) // 32768 > 300:
            return _decode_split(data, letters)
    table = [None] * 14715  # indexed by letter | digit << 8
    for letter in range(97, 123):
        char = chr(letter)
        for digit in range(1, 10):
            table[letter | (digit + 48) << 8] = char * digit
    mask = data.translate(mask_table)
    find, parts, pos, end = mask.find, [], 0, len(data) - 1
    while pos < end:
        p = find(b"DD", pos)  # first multi-digit count at/after pos
        if p < 0:
            parts.append(data[pos:end].decode("utf-16-le").translate(table))
            break
        if p - 1 > pos:  # one-digit stretch before that block
            stretch = data[pos:p - 1]
            parts.append(stretch.decode("utf-16-le").translate(table))
            pos = p - 1
        r = find(b"LDL", pos)  # next one-digit pair ends the block
        if r < 0:
            parts.append(_decode_block(data[pos:end]))
            break
        parts.append(_decode_block(data[pos:r]))
        pos = r
    return "".join(parts).encode()


def main():
    input_dir = os.getenv("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.getenv("MAKEFUN_OUTPUT_DIR") or "/output"
    names = os.listdir(input_dir)
    name = names[0]
    if len(names) > 1:
        name = next(n for n in names if n.endswith(".in"))
    fd = os.open(input_dir + "/" + name, os.O_RDONLY)
    data = os.read(fd, 1048576)
    if len(data) == 1048576:  # longer than any valid input; read it all
        chunks = [data]
        while len(chunks[-1]) == 1048576:
            chunk = os.read(fd, 1048576)
            if not chunk:
                break
            chunks.append(chunk)
        data = b"".join(chunks)
    out = decode(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    fd = os.open(output_dir + "/" + out_name,
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
    written = os.write(fd, out)
    if written < len(out):
        view = memoryview(out)[written:]
        while view:
            view = view[os.write(fd, view):]
    os.write(fd, b"\n")


main()
