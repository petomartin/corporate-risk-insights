"""Run only the application regression suite and retain reproducible evidence."""
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import platform
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.cases.append({"test": test.id(), "status": "passed"})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.cases.append({"test": test.id(), "status": "failed"})

    def addError(self, test, err):
        super().addError(test, err)
        self.cases.append({"test": test.id(), "status": "error"})

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.cases.append({"test": test.id(), "status": "skipped", "reason": reason})

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.cases.append({"test": subtest.id(), "status": "subtest_failed"})


def main():
    started = datetime.now(timezone.utc)
    directory = ROOT / "results" / "application_tests" / started.strftime("%Y%m%dT%H%M%S%fZ")
    directory.mkdir(parents=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_application.py")
    begin = time.perf_counter()
    with (directory / "test_output.txt").open("w", encoding="utf-8") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=RecordedResult).run(suite)
    packages = {}
    for name in ["numpy", "pandas", "scipy", "scikit-learn", "joblib"]:
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    files = sorted((ROOT / "src").glob("*.py")) + [
        ROOT / "scripts" / "14_web_api.py", Path(__file__).resolve(),
        ROOT / "tests" / "test_application.py"]
    report = {
        "started_at_utc": started.isoformat(), "python": platform.python_version(),
        "platform": platform.platform(), "packages": packages,
        "tests_run": result.testsRun, "passed": sum(c["status"] == "passed" for c in result.cases),
        "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
        "successful": result.wasSuccessful() and result.testsRun > 0 and not result.skipped,
        "duration_seconds": round(time.perf_counter() - begin, 3), "cases": result.cases,
        "source_sha256": {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in files if p.exists()},
        "scope": "Synthetic-fixture Python module and real HTTP tests; no browser or production-model coverage.",
    }
    (directory / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print((directory / "test_output.txt").read_text(encoding="utf-8"))
    print(f"Report: {directory / 'report.json'}")
    return 0 if report["successful"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
