"""Isolated v4 regression tests. No production models or analyses are changed."""
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import HTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import analysis_store as store
from src import web_service as service
from src.input_validation import mapped_csv, validate
from src.statement_ratios import calculate
from src.train_models import create_model


def risk_bundle():
    # Synthetic data test software behavior, not predictive performance.
    x = pd.DataFrame({"Attr1": [-3., -2., -1., 1., 2., 3.],
                      "Attr2": [1., 3., 2., 2., 3., 1.]})
    pipeline = create_model("logistic", None, "cpu")
    pipeline.fit(x, [0, 0, 0, 1, 1, 1])
    return {"id": "test-logistic", "created": "2026-01-01T00:00:00Z",
            "task": "risk", "dataset": "test", "model": "logistic",
            "columns": list(x.columns), "lower": x.min(), "upper": x.max(),
            "threshold": .5, "pipeline": pipeline, "versions": {},
            "example": "company_id,Attr1,Attr2\nTEST-A,1,2\n"}


RISK_CSV = b"company_id,Attr1,Attr2\nTEST-A,-2,2\nTEST-B,2,2\n"
COST_CSV = (b"company_id,fiscal_year,filed,sales,cost\n"
            b"TEST-A,2024,2025-04-30,1000,600\n"
            b"TEST-A,2025,2026-04-30,1100,682\n")


class CsvValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = risk_bundle()

    def test_01_valid_csv(self):
        result = validate(self.bundle, RISK_CSV, {})
        self.assertTrue(result["ok"])
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["error_count"], 0)

    def test_02_semicolon_decimal_comma_and_bom(self):
        body = "\ufeffcompany_id;Attr1;Attr2\nTEST-A;0,25;1,5\n".encode("utf-8")
        report = validate(self.bundle, body, {})
        self.assertTrue(report["ok"])
        frame, delimiter = service.read_csv(body)
        numbers = service.numbers(frame, self.bundle["columns"], delimiter, True)
        self.assertAlmostEqual(numbers.Attr1.iloc[0], .25)
        self.assertAlmostEqual(numbers.Attr2.iloc[0], 1.5)

    def test_03_missing_required_column(self):
        result = validate(self.bundle, b"Attr1\n1\n", {})
        self.assertFalse(result["ok"])
        self.assertTrue(any(i["column"] == "Attr2" for i in result["issues"]))

    def test_04_invalid_and_infinite_numbers(self):
        for value in ["text", "inf", "-inf", "NaN"]:
            with self.subTest(value=value):
                body = f"Attr1,Attr2\n{value},2\n".encode()
                self.assertFalse(validate(self.bundle, body, {})["ok"])

    def test_05_partial_missing_is_warning(self):
        result = validate(self.bundle, b"Attr1,Attr2\n,2\n", {})
        self.assertTrue(result["ok"])
        self.assertEqual(result["missing_cells"], 1)
        self.assertGreater(result["warning_count"], 0)

    def test_06_all_missing_is_error(self):
        self.assertFalse(validate(self.bundle, b"Attr1,Attr2\n,\n", {})["ok"])

    def test_07_mapping_and_ignored_column(self):
        body = b"profit,Attr2,note\n1,2,example\n"
        mapping = {"profit": "Attr1", "note": "__ignore__"}
        self.assertTrue(validate(self.bundle, body, mapping)["ok"])
        frame, _, _ = mapped_csv(body, mapping)
        self.assertEqual(frame.columns.tolist(), ["Attr1", "Attr2"])
        with self.assertRaises(ValueError):
            mapped_csv(body, {"profit": "Attr2"})

    def test_08_invalid_csv_structure(self):
        for body in [b"Attr1,Attr1\n1,2\n", b"Attr1,Attr2\n1\n",
                     b"Attr1,Attr2\n", b"Attr1,Attr2\n\xff,2\n"]:
            with self.subTest(body=body):
                with self.assertRaises(ValueError):
                    service.read_csv(body)

    def test_09_upload_limits(self):
        for body in [b"", b"x" * 2_000_001,
                     b"Attr1,Attr2\n" + b"1,2\n" * 1001]:
            with self.subTest(size=len(body)):
                with self.assertRaises(ValueError):
                    service.read_csv(body)

    def test_10_date_and_company_errors(self):
        for row in ["TEST-A,2026-02-30,1,2", ",2026-01-01,1,2"]:
            with self.subTest(row=row):
                body = ("company_id,observation_date,Attr1,Attr2\n" + row + "\n").encode()
                self.assertFalse(validate(self.bundle, body, {})["ok"])


class StatementTests(unittest.TestCase):
    def test_11_known_ratios_and_missing_values(self):
        result = calculate({"company_id": "TEST-A", "values": {
            "assets": 1000, "net_profit": 100, "current_assets": 300,
            "current_liabilities": 200, "sales": 1500, "previous_sales": 1400}})
        entries = {e["key"]: e for e in result["entries"]}
        self.assertAlmostEqual(entries["Attr1"]["value"], .1)
        self.assertAlmostEqual(entries["Attr4"]["value"], 1.5)
        self.assertAlmostEqual(entries["Attr21"]["value"], 1500 / 1400)
        self.assertIsNone(entries["Attr2"]["value"])
        row = next(csv.DictReader(io.StringIO(result["csv"])))
        self.assertEqual(row["Attr2"], "")
        self.assertEqual(len(row), 65)  # ID + all 64 attributes

    def test_12_zero_denominator(self):
        result = calculate({"company_id": "TEST-A", "values": {"assets": 0, "net_profit": 100}})
        entry = next(e for e in result["entries"] if e["key"] == "Attr1")
        self.assertIsNone(entry["value"])
        self.assertIn("Nulla", entry["reason"])

    def test_13_negative_profit_and_decimal_comma(self):
        result = calculate({"company_id": "TEST-A", "values": {"assets": 1000, "net_profit": "-50,5"}})
        self.assertAlmostEqual(result["entries"][0]["value"], -.0505)

    def test_14_reject_invalid_statement_values(self):
        for value in [True, "inf", "text", []]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate({"company_id": "TEST-A", "values": {"assets": value}})


class CostTests(unittest.TestCase):
    def setUp(self):
        self.bundle = {"cutoff": "2025-12-31"}

    def prepare(self, body):
        frame, delimiter = service.read_csv(body)
        return service.prepare_cost(self.bundle, frame, delimiter)

    def test_15_year_pair_features(self):
        row = self.prepare(COST_CSV)[0]
        self.assertEqual(row["target_year"], 2026)
        self.assertAlmostEqual(row["baseline"], .62)
        np.testing.assert_allclose(row["features"], [.62, np.log(1100), .1, .02])
        self.assertEqual(row["missing"], 0)

    def test_16_missing_previous_year(self):
        body = COST_CSV.replace(b"TEST-A,2024,2025-04-30,1000,600\n", b"")
        row = self.prepare(body)[0]
        self.assertEqual(row["missing"], 2)
        self.assertTrue(np.isnan(row["features"][2:]).all())

    def test_17_zero_sales_and_duplicate_year(self):
        invalid = [COST_CSV.replace(b"1100,682", b"0,682"),
                   COST_CSV + b"TEST-A,2025,2026-05-01,1100,682\n"]
        for body in invalid:
            with self.subTest(body=body):
                with self.assertRaises(ValueError):
                    self.prepare(body)

    def test_18_training_cutoff_and_date_order(self):
        invalid = [COST_CSV.replace(b"2026-04-30", b"2025-12-31"),
                   COST_CSV.replace(b"2025-04-30", b"2026-05-01")]
        for body in invalid:
            with self.subTest(body=body):
                with self.assertRaises(ValueError):
                    self.prepare(body)


class PredictionTests(unittest.TestCase):
    def test_19_repeatable_prediction_without_refit(self):
        bundle = risk_bundle()
        frame, delimiter = service.read_csv(RISK_CSV)
        pipeline = bundle["pipeline"]
        with patch.object(pipeline, "fit", side_effect=AssertionError("Unexpected retraining")):
            first = service.risk_predict(bundle, frame, delimiter)
            second = service.risk_predict(bundle, frame, delimiter)
        self.assertEqual(first, second)
        expected = pipeline.predict_proba(frame[bundle["columns"]].astype(float))[:, 1]
        np.testing.assert_allclose([r["score"] for r in first["rows"]], expected)
        for row in first["rows"]:
            self.assertEqual(row["flag"], row["score"] >= bundle["threshold"])
            self.assertEqual({c["name"] for c in row["contributions"]}, set(bundle["columns"]))

    def test_20_model_save_reload(self):
        bundle = risk_bundle()
        frame, delimiter = service.read_csv(RISK_CSV)
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(service, "MODEL_DIR", Path(directory)):
                service.publish(bundle)
                loaded = service.load_bundles()[bundle["id"]]
                self.assertEqual(service.risk_predict(bundle, frame, delimiter),
                                 service.risk_predict(loaded, frame, delimiter))


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory_patch = patch.object(store, "DIRECTORY", Path(self.temp.name))
        self.directory_patch.start()
        self.addCleanup(self.directory_patch.stop)
        self.bundle = {"id": "test-cost", "created": "test-version", "task": "cost",
                       "dataset": "test", "versions": {}}
        self.result = {"rows": [{"row": 1, "company_id": "TEST-A", "target_year": 2026,
                                  "baseline": .60, "prediction": .62}]}
        self.record = store.save(self.bundle, COST_CSV, {}, self.result,
                                 {"columns": ["company_id"]})

    def test_21_save_read_and_history(self):
        self.assertEqual(store.read(self.record["id"])["result"], self.result)
        self.assertEqual(len(store.listing()["analyses"]), 1)
        self.assertEqual(len(store.company_history("TEST-A")["rows"]), 1)
        self.assertEqual(store.company_history("UNKNOWN")["rows"], [])

    def test_22_cost_evaluation_percentage_points(self):
        result = store.outcomes(self.record["id"], b"row,target_year,actual_ratio\n1,2026,0.61\n")
        self.assertEqual(result["matched"], 1)
        self.assertAlmostEqual(result["metrics"]["mae_pp"], 1.)
        self.assertAlmostEqual(result["metrics"]["rmse_pp"], 1.)
        self.assertAlmostEqual(result["metrics"]["baseline_mae_pp"], 1.)
        self.assertAlmostEqual(store.company_history("TEST-A")["rows"][0]["actual_ratio"], .61)
        self.assertEqual(store.read(self.record["id"])["result"], self.result)

    def test_23_invalid_outcomes_leave_record_unchanged(self):
        original = store.read(self.record["id"])
        for row in ["1,2025,0.61", "99,2026,0.61", "1,2026,-0.1"]:
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    store.outcomes(self.record["id"], ("row,target_year,actual_ratio\n" + row + "\n").encode())
                self.assertEqual(store.read(self.record["id"]), original)

    def test_24_invalid_analysis_identifier(self):
        with self.assertRaises(ValueError):
            store.read("../../outside")


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("test_web_api", ROOT / "scripts" / "14_web_api.py")
        cls.api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.api)
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.storage_patch = patch.object(store, "DIRECTORY", Path(cls.temp.name))
        cls.storage_patch.start()
        cls.addClassCleanup(cls.storage_patch.stop)
        cls.bundle = risk_bundle()
        ready = threading.Event()
        cls.errors = []

        def server_factory(address, handler):
            # Real HTTP server, OS-selected port. Port 8000 remains untouched.
            cls.server = HTTPServer(("127.0.0.1", 0), handler)
            ready.set()
            return cls.server

        def run():
            try:
                with patch.object(cls.api, "load_bundles", return_value={cls.bundle["id"]: cls.bundle}):
                    with patch.object(cls.api, "HTTPServer", side_effect=server_factory):
                        # The production banner always says 8000; suppress it here.
                        with patch.object(cls.api, "print", create=True):
                            cls.api.main()
            except BaseException as error:
                cls.errors.append(error)
                ready.set()

        cls.thread = threading.Thread(target=run, daemon=True)
        cls.thread.start()
        if not ready.wait(10):
            raise RuntimeError("Test API startup timed out")
        if cls.errors:
            raise cls.errors[0]
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

        def stop():
            cls.server.shutdown()
            cls.thread.join(timeout=5)
            cls.server.server_close()
        cls.addClassCleanup(stop)

    def request(self, path, body=None):
        request = Request(self.base + path, data=body,
                          headers={"Content-Type": "text/csv; charset=utf-8"})
        try:
            response = urlopen(request, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_25_model_catalog(self):
        status, body = self.request("/api/models")
        self.assertEqual(status, 200)
        self.assertEqual(body["models"][0]["id"], "test-logistic")
        self.assertNotIn("pipeline", body["models"][0])

    def test_26_validation_and_prediction(self):
        status, report = self.request("/api/validate?model=test-logistic", RISK_CSV)
        self.assertEqual(status, 200)
        self.assertTrue(report["ok"])
        status, result = self.request("/api/predict?model=test-logistic&fingerprint=" + report["fingerprint"], RISK_CSV)
        self.assertEqual(status, 200)
        self.assertEqual(len(result["rows"]), 2)

    def test_27_invalid_input_cannot_bypass_validation(self):
        status, body = self.request("/api/predict?model=test-logistic", b"Attr1\n1\n")
        self.assertEqual(status, 400)
        self.assertFalse(body["validation"]["ok"])

    def test_28_stale_fingerprint(self):
        _, report = self.request("/api/validate?model=test-logistic", RISK_CSV)
        changed = RISK_CSV.replace(b"-2,2", b"-1,2")
        status, _ = self.request("/api/predict?model=test-logistic&fingerprint=" + report["fingerprint"], changed)
        self.assertEqual(status, 409)

    def test_29_save_reopen_and_outcomes(self):
        status, record = self.request("/api/save?model=test-logistic", RISK_CSV)
        self.assertEqual(status, 201)
        status, reopened = self.request("/api/analysis?id=" + record["id"])
        self.assertEqual(status, 200)
        self.assertEqual(record["result"], reopened["result"])
        status, evaluated = self.request("/api/outcomes?id=" + record["id"], b"row,actual_class\n1,0\n2,1\n")
        self.assertEqual(status, 200)
        self.assertEqual(evaluated["matched"], 2)
        self.assertAlmostEqual(evaluated["metrics"]["accuracy"], 1.)

    def test_30_unknown_route_and_model(self):
        self.assertEqual(self.request("/api/unknown")[0], 404)
        self.assertEqual(self.request("/api/predict?model=unknown", RISK_CSV)[0], 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
