"""Deterministic SHAKE256 random streams of both version labels (S1 section 3.2, S2 section 3.2).

A stream input is `label 0 seed(16 bytes, big-endian) 0 namespace 0 stream_name`; all streams start at byte 0 and own
their cursor. `Streams` creates them by name and carries the two test facilities of the specification: the override of the
input of single streams (interventions) and the record or restriction of the requested stream names (instrumentation).
"""

from __future__ import annotations

import hashlib

__all__ = ["LABEL_SPEC_1", "LABEL_SPEC_2", "MAX_ATTEMPTS", "NAMESPACES", "DrawFailure", "ForbiddenStream", "Shake", "Stream",
           "Streams", "Tape", "TapeExhausted", "stream_input"]

LABEL_SPEC_1 = "WORLD-SPEC-1"
LABEL_SPEC_2 = "WORLD-SPEC-2"
NAMESPACES = ("study", "calibration", "gate", "diagnostic")
MAX_ATTEMPTS = 64
SEED_LIMIT = 1 << 128
_WORD = 8
_WORD_SPAN = 1 << 64


class DrawFailure(RuntimeError):
    """RNG_DRAW_FAILURE: 64 consecutive rejected words. Fatal; the run stops, no seed is substituted."""

    def __init__(self, seed: int, stream_name: str, draw_index: int):
        super().__init__(f"RNG_DRAW_FAILURE: seed={seed} stream={stream_name} draw={draw_index}")
        self.seed = seed
        self.stream_name = stream_name
        self.draw_index = draw_index


class ForbiddenStream(RuntimeError):
    """A stream outside the allowed set was requested."""


class TapeExhausted(RuntimeError):
    """A replacement tape has no further words."""


def stream_input(label: str, seed: int, namespace: str, stream_name: str) -> bytes:
    """The exact SHAKE256 input of a stream."""
    if not 0 <= seed < SEED_LIMIT:
        raise ValueError("the pair seed must lie in [0, 2^128)")
    if namespace not in NAMESPACES:
        raise ValueError(f"unknown namespace {namespace!r}")
    return b"\0".join((label.encode("ascii"), seed.to_bytes(16, "big"), namespace.encode("ascii"),
                       stream_name.encode("ascii")))


class Shake:
    """The bytes of one SHAKE256 stream."""

    def __init__(self, data: bytes):
        self._hash = hashlib.shake_256(data)
        self._buffer = b""

    def read(self, start: int, count: int) -> bytes:
        end = start + count
        if end > len(self._buffer):
            self._buffer = self._hash.digest(max(1024, 2 * len(self._buffer), end))
        return self._buffer[start:end]


class Tape:
    """An explicit replacement input, given as 64-bit words (test interventions only)."""

    def __init__(self, words):
        self._buffer = b"".join(int(w).to_bytes(_WORD, "big") for w in words)

    def read(self, start: int, count: int) -> bytes:
        if start + count > len(self._buffer):
            raise TapeExhausted("replacement tape exhausted")
        return self._buffer[start:start + count]


class Stream:
    """A cursor over the bytes of one stream."""

    def __init__(self, source, seed: int, name: str):
        self._source = source
        self.seed = seed
        self.name = name
        self.position = 0
        self.draws = 0

    def uniform_below(self, n: int) -> int:
        """UniformBelow(stream, n): at most 64 words, then DrawFailure."""
        if not 1 <= n <= _WORD_SPAN:
            raise ValueError("n must lie in [1, 2^64]")
        limit = (_WORD_SPAN // n) * n
        for _ in range(MAX_ATTEMPTS):
            word = int.from_bytes(self._source.read(self.position, _WORD), "big")
            self.position += _WORD
            if word < limit:
                self.draws += 1
                return word % n
        raise DrawFailure(self.seed, self.name, self.draws)

    def bit(self) -> int:
        return self.uniform_below(2)

    def shuffle(self, items) -> list:
        """Shuffle(stream, a): a new list, i from len-1 down to 1."""
        out = list(items)
        for i in range(len(out) - 1, 0, -1):
            j = self.uniform_below(i + 1)
            out[i], out[j] = out[j], out[i]
        return out


class Streams:
    """The named streams of one (label, seed, namespace, prefix).

    `overrides` maps an unprefixed stream name to a replacement byte source (an object with `read`); `log`, if given,
    receives the full name of every requested stream; `allowed`, if given, is the only set of names that may be requested.
    """

    def __init__(self, label: str, seed: int, namespace: str, prefix: str = "", overrides: dict | None = None,
                 log: list | None = None, allowed: frozenset | None = None):
        stream_input(label, seed, namespace, prefix)  # validates label parts early
        self.label = label
        self.seed = seed
        self.namespace = namespace
        self.prefix = prefix
        self.overrides = dict(overrides or {})
        self.log = log
        self.allowed = allowed

    def stream(self, name: str) -> Stream:
        if self.allowed is not None and name not in self.allowed:
            raise ForbiddenStream(f"stream {name!r} may not be read here")
        full = self.prefix + name
        if self.log is not None:
            self.log.append(full)
        source = self.overrides.get(name)
        if source is None:
            source = Shake(stream_input(self.label, self.seed, self.namespace, full))
        return Stream(source, self.seed, full)

    def restricted(self, names) -> "Streams":
        """The same streams, limited to `names` (used to keep the structure builder away from everything else)."""
        return Streams(self.label, self.seed, self.namespace, self.prefix, self.overrides, self.log, frozenset(names))

    def replacement(self, name: str, tag: str) -> Shake:
        """An independent input for the stream `name`, for use in `overrides`."""
        return Shake(stream_input(self.label, self.seed, self.namespace, f"{self.prefix}{name}#replaced/{tag}"))
