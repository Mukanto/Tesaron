"""PREREG_v0.6 section 8 step 12, "Writing the run package" (author, 2026-12-22): the whole package is built before anything is written; the manifest
is written first and its hash logged (`package_started`); the files that state the result are written last; an interrupted writing leaves an incomplete
package that is recorded, stays as it is (read-only) and is never reported. Everything is synthetic: the fake runner of `test_v06_confirm_run`, hand-written
bytes for the files of the post-run recomputation and temporary folders; no world, no seal, no truth."""

import builtins
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from audit.v06.confirm import package as PKG
from audit.v06.confirm import run_v06 as RUN
from audit.v06.confirm import runlog as RUNLOG
from tests.test_v06_confirm_run import RECEIVED_UTC, RECEIVER, ROOT, Case, DIGEST, invalid_result, marker_script, put_record, receive, runner_for, standard, writable

ENV = {**{k: "x" for k in RUN.ENVIRONMENT_FIELDS}, "simd_dispatch": [], "cpu_features": {},
       "runtime_environment": {"variables": {n: None for n in RUN.RUNTIME_VARIABLES}, "openblas_corename": "c", "openblas_config": "c", "openblas_num_threads": 1,
                               "openblas_parallel": 0}}
CLOCK = "2026-01-01T00:00:00.000000Z"
# hand-written stand-ins for the files of the post-run recomputation: every kind of file a successful run package can hold
PRR = {"F3_INPUTS/BOOTSTRAP.json": b'{"b": 1}\n', "F3_INPUTS/MANIFEST.json": b'{"m": 1}\n', "F3_INPUTS/RUN.json": b'{"r": 1}\n',
       "F3_INPUTS/attempt_00.json": b'{"a": 0}\n', "F3_INPUTS/attempt_01.json": b'{"a": 1}\n', "RESULTS.json": b'{"outcome": "a stand-in"}\n'}
# the order of WRITING of a complete package, by hand: the manifest; the others in path order; then the three that state the result
ORDER = ["RUN_MANIFEST.json", "ENVIRONMENT.json", "F3_INPUTS/BOOTSTRAP.json", "F3_INPUTS/MANIFEST.json", "F3_INPUTS/RUN.json", "F3_INPUTS/attempt_00.json",
         "F3_INPUTS/attempt_01.json", "WORLDS.json", "RUN_STATUS.json", "RESULTS.json", "REPORT.txt"]
FAILURE_ORDER = ["RUN_MANIFEST.json", "ENVIRONMENT.json", "RUN_LOG.jsonl", "WORLDS.json", "RUN_STATUS.json", "REPORT.txt"]


def synthetic_prr(result, table, crit):
    return dict(PRR)


def failing(on_start, on_seeds, progress):
    standard(on_start, on_seeds, progress)
    return invalid_result("F2", "attempt 0", 0, None)


def present(run_dir):
    return sorted(p.relative_to(run_dir).as_posix() for p in Path(run_dir).rglob("*") if p.is_file())


class _Cut:
    """A file that takes `n` bytes of the first write and then fails."""

    def __init__(self, fh, n, exc):
        self.fh, self.n, self.exc = fh, n, exc

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.fh.close()

    def write(self, data):
        self.fh.write(data[:self.n])
        self.fh.flush()
        raise self.exc


class PackageWriteCase(Case):
    def setUp(self):
        super().setUp()
        self.log = RUNLOG.RunLog(RUNLOG.default_log_path(self.repo), clock=lambda: CLOCK)
        patcher = mock.patch.object(RUN, "_prr_files", synthetic_prr)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.put_salt()  # SALT.json readable: a second `test` is refused before the runner

    def go(self, script=standard, **kw):
        kw.setdefault("current_environment", lambda: ENV)
        try:
            return super().go(script, **kw)
        except KeyboardInterrupt:  # would end the whole test run: make it a failure of this test
            self.fail("a KeyboardInterrupt escaped run_test")

    def whole_package(self, script=standard):
        """{path: bytes} of the package of `script` written completely, in a repository of its own."""
        other = type(self)(self._testMethodName)
        other.setUp()
        try:
            out = other.go(script)
            return {rel: (out.run_dir / rel).read_bytes() for rel in present(out.run_dir)}
        finally:
            other.doCleanups()

    def open_that(self, at, exc, cut=None):
        """`open` of the writer that fails at the creation of the file `at` (`cut`: after that many bytes are written)."""

        def fake(path, mode="r", *a, **kw):
            if mode == "xb" and Path(path).relative_to(self.run_dir()).as_posix() == at:
                if cut is None:
                    raise exc
                return _Cut(builtins.open(path, mode, *a, **kw), cut, exc)
            return builtins.open(path, mode, *a, **kw)

        return mock.patch.object(PKG, "open", fake, create=True)

    def kinds(self):
        return [e["event"] for e in self.events()]

    def assert_incomplete(self, out, exc, manifest, message_free_of=("supported", "stand-in")):
        """The outcome and the log of an interrupted writing, and what follows: no report, no second attempt."""
        status = RUN.EXIT_INTERRUPT if isinstance(exc, KeyboardInterrupt) else RUN.EXIT_CRASH
        self.assertEqual((out.exit_status, out.lines, out.run_dir, len(out.messages)), (status, [], None, 1))
        for word in message_free_of:
            self.assertNotIn(word, out.messages[0])
        last = {k: v for k, v in self.events()[-1].items() if k not in ("seq", "utc")}
        self.assertEqual(last, {"event": "failure", "code": "PACKAGE_WRITE", "stage": "package", "manifest_sha256": PKG.sha256_hex(manifest),
                                "exception_type": type(exc).__name__, "exit_status": status})
        self.assertNotIn("written", self.kinds())
        self.assert_no_report_and_no_second_test()

    def assert_no_report_and_no_second_test(self):
        report = RUN.run_report(self.repo)
        self.assertEqual((report.exit_status, report.lines), (RUN.EXIT_REFUSED, []))
        called = []
        again = self.go(marker_script(called))
        self.assertEqual((again.exit_status, called), (RUN.EXIT_REFUSED, []))


class InterruptedWritingTests(PackageWriteCase):
    def test_the_package_of_these_tests_has_every_kind_of_file_and_the_order_is_the_named_one(self):
        self.assertEqual(PKG.RESULT_NAMES, ("RUN_STATUS.json", "RESULTS.json", "REPORT.txt"))
        self.assertIn("package_started", RUNLOG.EVENTS)
        self.assertEqual(sorted(self.whole_package()), sorted(ORDER))
        self.assertEqual(sorted(self.whole_package(failing)), sorted(FAILURE_ORDER))

    def stop_at_every_file(self, script, order):
        full = self.whole_package(script)
        for i, name in enumerate(order):
            for exc in (OSError("disk"), KeyboardInterrupt()):
                with self.subTest(at=name, exc=type(exc).__name__):
                    self.setUp()
                    with self.open_that(name, exc):
                        out = self.go(script)
                    d = self.run_dir()
                    self.assertEqual(present(d), sorted(order[:i]))  # exactly the files before it
                    for rel in order[:i]:
                        self.assertEqual((d / rel).read_bytes(), full[rel], rel)  # whole
                        self.assertFalse(writable(d / rel), rel)
                    self.assertEqual("package_started" in self.kinds(), i > 0)
                    self.assert_incomplete(out, exc, full["RUN_MANIFEST.json"])
                    self.assertEqual(present(d), sorted(order[:i]))  # nothing was completed or removed afterwards

    def test_a_writing_stopped_at_any_file_of_a_complete_package_leaves_exactly_the_files_before_it(self):
        self.stop_at_every_file(standard, ORDER)

    def test_a_writing_stopped_at_any_file_of_a_failure_package_leaves_exactly_the_files_before_it(self):
        self.stop_at_every_file(failing, FAILURE_ORDER)

    def test_a_file_cut_in_the_middle_stays_as_it_is_and_is_read_only(self):
        full = self.whole_package()
        for name in ("RUN_MANIFEST.json", "F3_INPUTS/RUN.json", "RESULTS.json", "REPORT.txt"):
            for exc in (OSError("disk"), KeyboardInterrupt()):
                with self.subTest(at=name, exc=type(exc).__name__):
                    self.setUp()
                    with self.open_that(name, exc, cut=3):
                        out = self.go()
                    d = self.run_dir()
                    i = ORDER.index(name)
                    self.assertEqual(present(d), sorted(ORDER[:i + 1]))
                    self.assertEqual((d / name).read_bytes(), full[name][:3])
                    for rel in ORDER[:i + 1]:
                        self.assertFalse(writable(d / rel), rel)
                    self.assert_incomplete(out, exc, full["RUN_MANIFEST.json"])

    def test_an_interruption_between_the_last_file_and_the_written_event_is_an_incomplete_package_too(self):
        for script, order in ((standard, ORDER), (failing, FAILURE_ORDER)):
            full = self.whole_package(script)
            for exc in (KeyboardInterrupt(), OSError("disk"), RUNLOG.RunLogError("the log is full")):
                with self.subTest(kind=len(order), exc=type(exc).__name__):
                    self.setUp()
                    real = self.log.append

                    def append(event, real=real, exc=exc):
                        if event["event"] == "written":
                            raise exc
                        return real(event)

                    self.log.append = append
                    out = self.go(script)
                    self.log.append = real
                    d = self.run_dir()
                    self.assertEqual(present(d), sorted(order))  # every file exists, and the package is still incomplete
                    for rel in order:
                        self.assertFalse(writable(d / rel), rel)
                    with self.assertRaises(PKG.PackageProblem) as cm:  # 2026-12-23: the helper makes the run-log checks of `report` first
                        receive(d)
                    self.assertIn("written event", str(cm.exception))
                    self.assertFalse((d / "RECEIPT.json").exists())
                    PKG.write_receipt(d, PKG.recompute_manifest(d)[2], RECEIVER, RECEIVED_UTC)  # even with a receipt for these files, written by hand
                    put_record(d)
                    report = RUN.run_report(self.repo)
                    self.assertIn("written event", report.messages[0])
                    self.assert_incomplete(out, exc, full["RUN_MANIFEST.json"])

    def test_a_log_that_cannot_take_the_failure_either_does_not_make_the_command_raise(self):
        real = self.log.append

        def append(event):
            if event["event"] == "failure":
                raise RUNLOG.RunLogError("the log is full")
            return real(event)

        self.log.append = append
        with self.open_that("RESULTS.json", KeyboardInterrupt()):
            out = self.go()
        self.assertEqual((out.exit_status, out.lines), (RUN.EXIT_INTERRUPT, []))
        self.assertEqual(self.kinds()[-1], "package_started")

    def test_a_run_directory_that_exists_is_refused_and_its_files_keep_their_bytes_and_their_mode(self):
        d = self.repo / "run/v06/run-0123456789abcdef"
        d.mkdir(parents=True)
        (d / "open.txt").write_bytes(b"writable")
        (d / "closed.txt").write_bytes(b"read-only")
        os.chmod(d / "closed.txt", 0o400)
        modes = {name: os.stat(d / name).st_mode for name in ("open.txt", "closed.txt")}
        files = {"a.txt": b"a\n"}
        manifest = PKG.canonical_bytes({"files": PKG.file_entries(files)})
        called = []
        with self.assertRaises(FileExistsError):
            PKG.write_package(d, files, manifest, after_manifest=lambda: called.append(1))
        self.assertEqual((present(d), called), (["closed.txt", "open.txt"], []))
        self.assertEqual({name: os.stat(d / name).st_mode for name in modes}, modes)
        self.assertEqual((d / "open.txt").read_bytes(), b"writable")

    def test_a_run_directory_that_appears_during_the_run_is_recorded_and_not_touched(self):
        def script(on_start, on_seeds, progress):
            result = standard(on_start, on_seeds, progress)
            self.run_dir().mkdir(parents=True)
            (self.run_dir() / "open.txt").write_bytes(b"x")
            return result

        out = self.go(script)
        self.assertEqual((out.exit_status, out.lines), (RUN.EXIT_CRASH, []))
        self.assertEqual(present(self.run_dir()), ["open.txt"])
        self.assertTrue(writable(self.run_dir() / "open.txt"))
        self.assertEqual((self.events()[-1]["code"], self.events()[-1]["exception_type"]), ("PACKAGE_WRITE", "FileExistsError"))

    def test_a_process_killed_during_the_writing_leaves_the_start_of_the_writing_and_nothing_after_it(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        code = "import sys; from tests.test_v06_confirm_package_write import killed_in_the_writing as f; f(sys.argv[1])"
        done = subprocess.run([sys.executable, "-B", "-c", code, str(self.repo)], cwd=ROOT, env=env, capture_output=True, timeout=300)
        self.assertEqual(done.returncode, 77, done.stderr.decode("utf-8", "replace"))
        d = self.run_dir()
        self.assertEqual(present(d), sorted(ORDER[:ORDER.index("RESULTS.json") + 1]))  # no REPORT.txt
        self.assertEqual((d / "RESULTS.json").read_bytes(), PRR["RESULTS.json"][:1])
        kinds = self.kinds()
        self.assertEqual(kinds[-1], "package_started")
        self.assertNotIn("written", kinds)
        self.assertNotIn("failure", kinds)
        self.assert_no_report_and_no_second_test()


def killed_in_the_writing(repo):
    """Run in a child process: `test` with the fake runner, ended by `os._exit` while RESULTS.json is being written."""
    repo = Path(repo)

    def dying(path, mode="r", *a, **kw):
        fh = builtins.open(path, mode, *a, **kw)
        if Path(path).name == "RESULTS.json":
            fh.write(PRR["RESULTS.json"][:1])
            fh.flush()
            os._exit(77)
        return fh

    with mock.patch.object(PKG, "open", dying, create=True), mock.patch.object(RUN, "_prr_files", synthetic_prr):
        RUN.run_test(repo, log=RUNLOG.RunLog(RUNLOG.default_log_path(repo), clock=lambda: CLOCK), runner=runner_for(standard),
                     gitignore=lambda *a: None, bytecode=(True, None), current_environment=lambda: ENV, python_path=({}, [], None))


class ManifestFirstTests(PackageWriteCase):
    def test_the_manifest_is_synced_and_its_hash_is_in_the_log_before_any_other_file_is_created(self):
        for script, order, kind in ((standard, ORDER, "run"), (failing, FAILURE_ORDER, "failure")):
            with self.subTest(kind):
                self.setUp()
                creations, synced, at_the_event = [], [], []
                real_fsync, real_append = os.fsync, self.log.append

                def watch(path, mode="r", *a, **kw):
                    if mode == "xb":
                        creations.append((Path(path).relative_to(self.run_dir()).as_posix(),
                                          [e.get("manifest_sha256") for e in self.events() if e["event"] == "package_started"]))
                    return builtins.open(path, mode, *a, **kw)

                def fsync(fd):
                    real_fsync(fd)
                    info = os.fstat(fd)
                    synced.append((info.st_dev, info.st_ino, info.st_size))

                def append(event):
                    if event["event"] == "package_started":
                        manifest = self.run_dir() / "RUN_MANIFEST.json"
                        info = os.stat(manifest)
                        at_the_event.append((present(self.run_dir()), writable(manifest), (info.st_dev, info.st_ino, info.st_size) in synced))
                    return real_append(event)

                self.log.append = append
                with mock.patch.object(PKG, "open", watch, create=True), mock.patch.object(os, "fsync", fsync):
                    out = self.go(script)
                digest = PKG.sha256_hex((out.run_dir / "RUN_MANIFEST.json").read_bytes())
                self.assertEqual([rel for rel, _ in creations], order)  # the order of writing
                self.assertEqual([seen for _, seen in creations], [[]] + [[digest]] * (len(order) - 1))
                self.assertEqual(at_the_event, [(["RUN_MANIFEST.json"], False, True)])  # alone, read-only, on the disk
                started, written = ([e for e in self.events() if e["event"] == name] for name in ("package_started", "written"))
                self.assertEqual([(e["outcome_kind"], e["manifest_sha256"], e["n_files"]) for e in started + written], [(kind, digest, len(order))] * 2)
                self.assertEqual(self.kinds()[-2:], ["package_started", "written"])

    def test_the_bytes_are_flushed_before_the_sync_even_of_a_manifest_smaller_than_the_buffer(self):
        files = {"a.txt": b"a\n"}
        manifest = PKG.canonical_bytes({"files": PKG.file_entries(files)})
        sizes, real = [], os.fsync

        def fsync(fd):
            sizes.append(os.fstat(fd).st_size)
            real(fd)

        with mock.patch.object(os, "fsync", fsync):
            PKG.write_package(self.repo / "small", files, manifest)
        self.assertEqual(sizes[:1], [len(manifest)])  # all of it was on the disk when it was synced

    def fail_at_the_start_of_the_writing(self, script, also_later=False):
        real = self.log.append
        broken = []

        def append(event):
            if event["event"] == "package_started" or broken:
                if also_later:
                    broken.append(1)
                raise RUNLOG.RunLogError("the log is full")
            return real(event)

        self.log.append = append
        out = self.go(script)
        self.log.append = real
        return out

    def test_a_complete_run_stops_when_the_log_cannot_take_the_start_of_the_writing(self):
        full = self.whole_package()
        out = self.fail_at_the_start_of_the_writing(standard)
        self.assertEqual(present(self.run_dir()), ["RUN_MANIFEST.json"])  # no file with a result
        self.assertFalse(writable(self.run_dir() / "RUN_MANIFEST.json"))
        self.assert_incomplete(out, RUNLOG.RunLogError(), full["RUN_MANIFEST.json"])

    def test_a_failure_package_is_written_on_when_the_log_cannot_take_the_start_of_the_writing(self):
        out = self.fail_at_the_start_of_the_writing(failing)
        self.assertEqual((out.exit_status, len(out.lines)), (RUN.EXIT_INVALID, len(FAILURE_ORDER)))
        self.assertEqual(present(out.run_dir), sorted(FAILURE_ORDER))
        self.assertEqual(self.kinds()[-1], "written")
        receive(out.run_dir)
        self.assertEqual(RUN.run_report(self.repo).exit_status, RUN.EXIT_OK)

    def test_a_failure_package_is_written_whole_when_the_log_takes_nothing_more(self):
        out = self.fail_at_the_start_of_the_writing(failing, also_later=True)
        self.assertEqual(present(self.run_dir()), sorted(FAILURE_ORDER))
        self.assertEqual((out.exit_status, out.lines), (RUN.EXIT_CRASH, []))  # without `written` nothing is printed


class BuildingTests(PackageWriteCase):
    def raising(self, name, exc, kinds):
        real = getattr(RUN, name)

        def fake(kind, *a, **kw):
            if kind in kinds:
                raise exc
            return real(kind, *a, **kw)

        return mock.patch.object(RUN, name, fake)

    def test_an_exception_while_the_complete_package_is_built_gives_the_failure_package(self):
        for name in ("_package_files", "_manifest"):
            for exc, status, code in ((ValueError("x"), RUN.EXIT_CRASH, "CRASH_ValueError"), (KeyboardInterrupt(), RUN.EXIT_INTERRUPT, "INTERRUPT")):
                with self.subTest(name, exc=type(exc).__name__):
                    self.setUp()
                    with self.raising(name, exc, ("run",)):
                        out = self.go()
                    self.assertEqual(out.exit_status, status)
                    self.assertEqual(present(out.run_dir), sorted(FAILURE_ORDER))  # neither RESULTS.json nor F3_INPUTS/
                    self.assertFalse((out.run_dir / "F3_INPUTS").exists())
                    doc = json.loads((out.run_dir / "RUN_STATUS.json").read_text(encoding="utf-8"))
                    self.assertEqual((doc["package"], doc["failure"]["code"], doc["exit_status"]), ("failure", code, status))
                    self.assertEqual(self.kinds()[-3:], ["failure", "package_started", "written"])
                    self.assertEqual(PKG.verify_package(out.run_dir)[1], out.manifest_sha256)

    def assert_no_package(self, out, exc):
        status = RUN.EXIT_INTERRUPT if isinstance(exc, KeyboardInterrupt) else RUN.EXIT_CRASH
        self.assertEqual((out.exit_status, out.lines, len(out.messages)), (status, [], 1))
        self.assertFalse(self.run_dir().exists())
        last = {k: v for k, v in self.events()[-1].items() if k not in ("seq", "utc")}
        self.assertEqual(last, {"event": "failure", "code": "PACKAGE_WRITE", "stage": "package", "exception_type": type(exc).__name__, "exit_status": status})
        self.assertNotIn("package_started", self.kinds())
        called = []
        again = self.go(marker_script(called))
        self.assertEqual((again.exit_status, called), (RUN.EXIT_REFUSED, []))

    def test_an_exception_while_the_failure_package_is_built_is_recorded_without_a_hash_and_creates_no_folder(self):
        for name in ("_package_files", "_manifest", "_failure_of"):
            for exc in (ValueError("x"), KeyboardInterrupt()):
                for script in (failing, standard):
                    if script is standard and name == "_failure_of":
                        continue
                    with self.subTest(name, exc=type(exc).__name__, script=script.__name__):
                        self.setUp()
                        patch = mock.patch.object(RUN, name, side_effect=exc)
                        with patch:
                            out = self.go(script)
                        self.assert_no_package(out, exc)


class UnchangedBytesTests(PackageWriteCase):
    """The bytes of a complete and of a failure package, their manifest hashes and the printed lines on fixed fixtures (fixed environment document, fixed
    clock, fixed seeds, the hand-written files above). The values below were produced by these functions AT COMMIT c793b11, the code before this change (the
    old `package.py`, `run_v06.py` and `runlog.py` taken with `git show` into a copy of the tree outside the repository). 2026-12-23: RUN_STATUS.json gains
    `further_error`, the run log gains the `python_path` line and three fields of the chain line and the manifest's `checks` gain `python_path` as their
    first entry, so the values of RUN_STATUS.json, of RUN_LOG.jsonl and of the manifest are new; `OLD` keeps those of c793b11 and the test shows that
    without the new fields the bytes, the manifest's included, are the old ones."""

    OLD = {"run": {"RUN_STATUS.json": "da55bd1bfbb03df2e9b88c9dd1eb1d13c1b07bfbb3d47ef5d661b91a9e75a0ee",
                   "RUN_MANIFEST.json": "6955839182f9034227940a8805652ef68b4fe8b54f91a3bcf7036f5acf97a4bc"},
           "failure": {"RUN_STATUS.json": "c8a5f48e4b19d5143bc60752e80b7937a2436b6c080e1bb07017f156af0f53f1",
                       "RUN_LOG.jsonl": "d4228176635fe1136b8abe12f6939ffbe4c2e7394862f5c6986eda1dcc7ac8c7",
                       "RUN_MANIFEST.json": "712b0e0c029760db4787c83b29265c1d3257f483ae527de2915a7ffded4207e6"}}

    PINNED = {
        "run": {"exit_status": 0,
                "manifest_sha256": "1f9bfb5cfa82c8b12750a25a101ae621d1bde409f9510890a9ac299d9fcf7d17",
                "files": {
                    "ENVIRONMENT.json": "9359f83ea1634fa21e3be91a68f1e69aa1b1021be7d93b4c72a489ee415ea6b1",
                    "F3_INPUTS/BOOTSTRAP.json": "06d6000d6d1e19a83a2a1fa3f947a4b27ab5632fbd28230639f79abb254cc4d6",
                    "F3_INPUTS/MANIFEST.json": "6be3a84565c2646cfbe551cc6b78bc514830bca1419d023dd8666e356faebf32",
                    "F3_INPUTS/RUN.json": "3f0fa7247b8537f68edebe49672e41e831eeb03dfe87be9ca4a1c7843c07bcd8",
                    "F3_INPUTS/attempt_00.json": "e3dc792d722c4dde5c4a0ab28c9d874e7092c5e4805fc3a2bf7d041fb107f9ef",
                    "F3_INPUTS/attempt_01.json": "e8c628edc9968ef0c668f54e0ba2636b35503357eb1aca0ddc828aeace432f67",
                    "REPORT.txt": "cc5302907c9ad7f7781d978bb3c034ada777869f4e6c68a612fe8ee1bee4a28f",
                    "RESULTS.json": "df05c66793bd7930f653fad1088d9d0124d53a94b1788985059c676e7185d311",
                    "RUN_MANIFEST.json": "1f9bfb5cfa82c8b12750a25a101ae621d1bde409f9510890a9ac299d9fcf7d17",
                    "RUN_STATUS.json": "84608660cbe2e211c127ce96baea736bdf30241374f8696da68cf39acf17a234",
                    "WORLDS.json": "574f367aac70fdc1118779b4370fd6491ac73c4ee9efbd042af46269d39ce6c5",
                },
                "lines": ["ENVIRONMENT.json", "F3_INPUTS/BOOTSTRAP.json", "F3_INPUTS/MANIFEST.json", "F3_INPUTS/RUN.json", "F3_INPUTS/attempt_00.json",
                          "F3_INPUTS/attempt_01.json", "REPORT.txt", "RESULTS.json", "RUN_STATUS.json", "WORLDS.json",
                          "RUN_MANIFEST.json  sha256 1f9bfb5cfa82c8b12750a25a101ae621d1bde409f9510890a9ac299d9fcf7d17"]},
        "failure": {"exit_status": 5,
                "manifest_sha256": "ba4053c9ac5f492887ab7e5ce7c76912f7d60289c351c7bd0951e2f4a83da8c3",
                "files": {
                    "ENVIRONMENT.json": "9359f83ea1634fa21e3be91a68f1e69aa1b1021be7d93b4c72a489ee415ea6b1",
                    "REPORT.txt": "c7470d49f9dc4711c41da8a5a4c32ead2c3beec53ccaec5a7166612f5e7f7844",
                    "RUN_LOG.jsonl": "7fef7874016cb2fa8aa788de184b6a767c659e2f3e2682656cd264208f7dc899",
                    "RUN_MANIFEST.json": "ba4053c9ac5f492887ab7e5ce7c76912f7d60289c351c7bd0951e2f4a83da8c3",
                    "RUN_STATUS.json": "09a13468f54f660f468a16ecf60f89d89034f3532b8d79f389601ee79e7233d9",
                    "WORLDS.json": "574f367aac70fdc1118779b4370fd6491ac73c4ee9efbd042af46269d39ce6c5",
                },
                "lines": ["ENVIRONMENT.json", "REPORT.txt", "RUN_LOG.jsonl", "RUN_STATUS.json", "WORLDS.json",
                          "RUN_MANIFEST.json  sha256 ba4053c9ac5f492887ab7e5ce7c76912f7d60289c351c7bd0951e2f4a83da8c3"]},
    }

    def measured(self, script):
        out = self.go(script)
        d = out.run_dir
        return {"exit_status": out.exit_status, "manifest_sha256": out.manifest_sha256,
                "files": {rel: PKG.sha256_hex((d / rel).read_bytes()) for rel in present(d)},
                "lines": [line.replace(str(d) + os.sep, "").replace(os.sep, "/") for line in out.lines]}

    def check(self, kind, script):
        got = self.measured(script)
        self.assertEqual(got, self.PINNED[kind])
        status = json.loads((self.run_dir() / "RUN_STATUS.json").read_bytes())
        self.assertIsNone(status.pop("further_error"))
        old = {"RUN_STATUS.json": PKG.canonical_bytes(status)}
        self.assertEqual(PKG.sha256_hex(old["RUN_STATUS.json"]), self.OLD[kind]["RUN_STATUS.json"])
        if "RUN_LOG.jsonl" in self.OLD[kind]:
            events = [json.loads(line) for line in (self.run_dir() / "RUN_LOG.jsonl").read_bytes().split(b"\n") if line]
            self.assertEqual([e["check"] for e in events[:1]], ["python_path"])
            before = b""
            for seq, event in enumerate(events[1:], 1):
                kept = {k: v for k, v in event.items() if k not in ("head", "public_main", "n_public_refs")}
                before += (json.dumps({**kept, "seq": seq}, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            self.assertEqual(PKG.sha256_hex(before), self.OLD[kind]["RUN_LOG.jsonl"])
            old["RUN_LOG.jsonl"] = before
        manifest = json.loads((self.run_dir() / "RUN_MANIFEST.json").read_bytes())
        self.assertEqual(manifest["checks"].pop(0), {"name": "python_path", "passed": True})
        self.assertEqual([c["name"] for c in manifest["checks"]], ["versions", "bytecode", "environment", "chain", "salt_precheck", "seeds"])
        for entry in manifest["files"]:
            if entry["path"] in old:
                entry.update(bytes=len(old[entry["path"]]), sha256=PKG.sha256_hex(old[entry["path"]]))
        self.assertEqual(PKG.sha256_hex(PKG.canonical_bytes(manifest)), self.OLD[kind]["RUN_MANIFEST.json"])

    def test_a_complete_package_has_the_bytes_the_hash_and_the_lines_of_the_code_before(self):
        self.check("run", standard)

    def test_a_failure_package_has_the_bytes_the_hash_and_the_lines_of_the_code_before(self):
        self.check("failure", failing)


class ReportNeedsWrittenTests(PackageWriteCase):
    def log_lines(self, events):
        return b"".join((json.dumps({**e, "seq": n}, sort_keys=True, separators=(",", ":")) + "\n").encode() for n, e in enumerate(events, 1))

    def test_report_needs_a_written_event_of_the_recomputed_hash_after_the_start(self):
        out = self.go()
        d = out.run_dir
        PKG.write_receipt(d, out.manifest_sha256, RECEIVER, RECEIVED_UTC)
        events = self.events()
        self.assertEqual(events[-1]["event"], "written")
        start = next(i for i, e in enumerate(events) if e["event"] == "started")
        written, rest = events[-1], events[:-1]

        def report(changed):
            self.log.path.write_bytes(self.log_lines(changed))
            put_record(d, digest=out.manifest_sha256)  # the record of the log as it is: its prefix check passes
            return RUN.run_report(self.repo)

        accepted = report(events)
        self.assertEqual((accepted.exit_status, len(accepted.lines)), (RUN.EXIT_OK, 2))
        for case, changed in (("no written", rest),
                              ("another hash", rest + [{**written, "manifest_sha256": "0" * 64}]),
                              ("written before the start", rest[:start] + [written] + rest[start:]),
                              ("no start", rest[:start] + rest[start + 1:] + [written]),
                              ("the start of another salt", rest[:start] + [{**rest[start], "salt_digest": "ee" * 32}] + rest[start + 1:] + [written])):
            with self.subTest(case):
                refused = report(changed)
                self.assertEqual((refused.exit_status, refused.lines), (RUN.EXIT_REFUSED, []))
                self.assertIn("written event", refused.messages[0])
        self.assertEqual(rest[start]["salt_digest"], DIGEST)

    def test_report_prints_a_complete_package_and_a_failure_package_with_a_receipt(self):
        for script, first in ((standard, "H1 is supported: fake report line"), (failing, "No verdict: the prespecified validity check F2 failed at attempt 0.")):
            with self.subTest(first):
                self.setUp()
                out = self.go(script)
                receive(out.run_dir)
                report = RUN.run_report(self.repo)
                self.assertEqual((report.exit_status, report.lines[0]), (RUN.EXIT_OK, first))


if __name__ == "__main__":
    unittest.main()
