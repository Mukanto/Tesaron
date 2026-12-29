"""Shared helpers of the generator tests: diagnostic pairs, injected streams and recorded stream requests.

Every world built here lies in the namespace `diagnostic` with the prefix `v09-test/`. Where a test is about an entry
point of the study or of the gate, `intercepted_entry_points` replaces the stream class: the names that are asked for are
recorded and the bytes come from the diagnostic namespace.
"""

from __future__ import annotations

import contextlib
import copy
import sys
from functools import lru_cache
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import locate  # noqa: E402,F401

from worldgen.streams import Streams, Tape  # noqa: E402
from worlds import spec3  # noqa: E402

__all__ = ["NAMESPACE", "PREFIX", "Tape", "identity_words", "intercepted_entry_points", "pair", "recorded_streams",
           "replaced", "shuffle_words", "spec3"]

NAMESPACE = "diagnostic"
PREFIX = "v09-test/"


@lru_cache(maxsize=None)
def pair(seed: int) -> spec3.Pair:
    return spec3.generate_pair(seed, namespace=NAMESPACE, prefix=PREFIX)


def replaced(seed: int, name: str, tag: str = "x") -> dict:
    """Overrides that give the stream `name` an independent input."""
    return {name: Streams(spec3.VERSION, seed, NAMESPACE, PREFIX).replacement(name, tag)}


def shuffle_words(items, target) -> list:
    """The words with which `Stream.shuffle(items)` returns `target`."""
    work, words = list(items), []
    for i in range(len(work) - 1, 0, -1):
        j = work.index(target[i])
        if j > i:
            raise ValueError("the target is not a permutation of the items")
        work[i], work[j] = work[j], work[i]
        words.append(j)
    if work != list(target):
        raise ValueError("the target is not a permutation of the items")
    return words


def identity_words(length: int) -> list:
    """The words of a shuffle that leaves a list of this length as it is."""
    return list(range(length - 1, 0, -1))


class Recorder:
    """What the streams were asked for: (name as asked, stream object, allowed set), and (label, namespace, prefix)."""

    def __init__(self):
        self.opened = []
        self.constructed = []

    @property
    def names(self) -> list:
        return [name for name, _, _ in self.opened]


def _stream_class(recorder: Recorder, redirect: bool):
    class Recording(Streams):
        def __init__(self, label, seed, namespace, prefix="", overrides=None, log=None, allowed=None):
            recorder.constructed.append((label, namespace, prefix))
            self.shown = ""  # what is put before a recorded name: the prefix an entry point asked for
            if redirect:  # no world is ever generated from study or gate streams
                self.shown = prefix
                namespace, prefix = NAMESPACE, f"{PREFIX}entry/{prefix}"
            super().__init__(label, seed, namespace, prefix, overrides, log, allowed)

        def stream(self, name):
            out = super().stream(name)
            recorder.opened.append((self.shown + name, out, self.allowed))
            return out

        def restricted(self, names):
            clone = copy.copy(self)
            clone.allowed = frozenset(names)
            return clone

    return Recording


@contextlib.contextmanager
def recorded_streams(*, redirect: bool = False):
    recorder = Recorder()
    with mock.patch.object(spec3, "Streams", _stream_class(recorder, redirect)):
        yield recorder


def intercepted_entry_points():
    return recorded_streams(redirect=True)
