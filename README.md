![](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)
![](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/coffteaaa03/fastest-run-length-decoder/rank.svg)
![](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/coffteaaa03/fastest-run-length-decoder/reward.svg)

# Fastest Run-Length Decoder

Entry for the make.fun bounty
[Fastest Run-Length Decoder in Python 3.13](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8):
decode one run-length encoded line (letter + count pairs, up to 100,000
pairs and 1,000,000 decoded letters) with as little CPU time as possible.

`main.py` reads the single input file in `MAKEFUN_INPUT_DIR` (default
`/input`) and writes the decoded string plus one LF to the matching
`.out` file in `MAKEFUN_OUTPUT_DIR` (default `/output`). Standard
library only, no network, deterministic.

How it stays fast: no `re` (importing it costs more than decoding).
Stretches of one-digit pairs are expanded in bulk by reading each pair
as one UTF-16 code unit and letting `str.translate` expand it, with
multi-digit blocks decoded separately; inputs with scattered
multi-digit counts split the counts out with `bytes.translate`/`split`
and look them up in a small dict instead of calling `int()` per pair;
short inputs take a plain byte loop with no tables built.
