"""The seal (design section 8): before the freeze, learned degrees and truth never come together openly on a normal world.

A `Sealed` object says that it exists and whether its pair was eligible, and nothing else: its contents are not on the
object. It is opened only with a `Permit`, and a permit is made only by `verify_permit` from a manifest whose listed files
match, which lists every module of the two code packages and which names the study.

The seal guards against accidents, not against intent: code running in the same process can still reach the contents (the
closure below, the garbage collector, a debugger, the private functions of `evaluation.pair`).
"""

from __future__ import annotations

import hashlib
import json
import weakref
from pathlib import Path

__all__ = ["NAMESPACE", "PURPOSE", "Permit", "SealError", "Sealed", "SealedFailure", "open_sealed", "verify_permit"]

PURPOSE = "TESARON-V07-STUDY"
NAMESPACE = "study"
CODE_ROOT = Path(__file__).resolve().parent.parent  # the manifest paths are relative to this folder
PACKAGES = ("worldgen", "evaluation")


class SealError(RuntimeError):
    """A permit or an opening is refused."""


class SealedFailure(RuntimeError):
    """The evaluation of a sealed pair failed. Only the type of the error is told: its message could hold values."""


def _closed(*_args, **_kwargs):
    raise TypeError("a sealed result cannot be copied, serialized or changed")


class Sealed:
    __slots__ = ("_eligible", "__weakref__")

    def __init__(self, *_args, **_kwargs):
        raise TypeError("sealed objects are made by the evaluation only")

    @property
    def eligible(self) -> bool:
        return self._eligible

    def __repr__(self):
        return f"Sealed(eligible={self._eligible})"

    __str__ = __repr__
    __setattr__ = __delattr__ = _closed
    __reduce__ = __reduce_ex__ = __getstate__ = __copy__ = __deepcopy__ = _closed


class Permit:
    __slots__ = ("__weakref__",)

    def __init__(self, *_args, **_kwargs):
        raise TypeError("a permit is made by verify_permit only")


def _vault():
    contents = weakref.WeakKeyDictionary()
    issued = weakref.WeakSet()

    def deposit(item) -> Sealed:
        sealed = object.__new__(Sealed)
        object.__setattr__(sealed, "_eligible", bool(item[1]))
        contents[sealed] = item
        return sealed

    def issue() -> Permit:
        permit = object.__new__(Permit)
        issued.add(permit)
        return permit

    def withdraw(sealed, permit):
        if type(permit) is not Permit or permit not in issued:
            raise SealError("no valid permit")
        return contents[sealed]

    return deposit, issue, withdraw


_deposit, _issue, _withdraw = _vault()


def _seal(result, eligible: bool, namespace) -> Sealed:
    """Used by `evaluation.pair` only."""
    return _deposit((result, eligible, namespace))


def verify_permit(manifest_path) -> Permit:
    """A permit from a manifest {"purpose", "namespace", "files": {relative path: SHA-256}}."""
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("purpose") != PURPOSE:
        raise SealError("the manifest does not have the purpose of the study")
    if manifest.get("namespace") != NAMESPACE:
        raise SealError("the manifest is not for the namespace of the study")
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise SealError("the manifest lists no files")
    root = CODE_ROOT.resolve()
    listed = set()
    for relative, digest in files.items():
        path = (root / relative).resolve()
        if Path(relative).is_absolute() or not path.is_relative_to(root):
            raise SealError(f"not a path inside the code folder: {relative}")
        if not path.is_file():
            raise SealError(f"a listed file is missing: {relative}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SealError(f"a listed file differs: {relative}")
        listed.add(path)
    for package in PACKAGES:
        modules = sorted((root / package).rglob("*.py"))
        if not modules:
            raise SealError(f"the package {package} is not there")
        for path in modules:
            if path.resolve() not in listed:
                raise SealError(f"a module is not listed: {path.relative_to(root).as_posix()}")
    return _issue()


def open_sealed(sealed: Sealed, permit: Permit):
    """The contents of a sealed result of a study pair."""
    if type(sealed) is not Sealed:
        raise TypeError("not a sealed result")
    result, _, namespace = _withdraw(sealed, permit)
    if namespace != NAMESPACE:
        raise SealError("the pair does not come from the namespace of the study")
    return result
