# Line Tally verification vectors

The README defines two builds. Default embeds `fold_ascii=false` and `minimum=1`. Custom embeds `fold_ascii=true` and `minimum=2`. Each vector calls for a fresh invocation per build. Hex fields encode exact bytes and an empty string represents a zero-byte stream.

- TEST-2 uses separate empty-input and all-empty-line runs.
- TEST-3 counts B, a, b, and c in that order. Custom merges B and b, then drops c.
- TEST-4 keeps the BOM, all three accent spellings, whitespace-only keys, and the embedded CR. The final CR creates a distinct one-count key, which custom omits.
- TEST-5 leaves a dangling UTF-8 lead byte after three valid lines. Both builds must produce empty stdout and the exact diagnostic.
- TEST-6 was added after the first pilot. One CR from each doubled CR before LF and the final bare CR make three occurrences. The four occurrences of x must print second.
- EXTRA-1 checks removal of one CR per LF and retention of the final CR. All three surviving keys are one CR each.
- EXTRA-2 checks folding at the ASCII A and Z boundaries, preservation of the adjacent bracket, and retention of the Kelvin sign as a separate key.
- EXTRA-3 checks rejection of an encoded surrogate in the middle of otherwise valid input.
- EXTRA-4 checks a NUL and a supplementary scalar within a key, plus a two-digit decimal count.
- EXTRA-5 checks that the first occurrence determines order even when a different key reaches the minimum sooner.

These fixtures cover the requested two builds. TEST-1 needs source inspection, and the optional minimum-3 build is outside this fixture set.
