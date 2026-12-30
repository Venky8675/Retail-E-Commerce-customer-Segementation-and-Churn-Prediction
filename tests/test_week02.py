"""Small independent tests using synthetic orders; no PostgreSQL needed."""
import unittest
import numpy as np
import pandas as pd
from src.features import calculate_rfm, add_rfm_scores
from src.rfm_diagnostics import transform_rfm
from src.rfm_scaling import make_preprocessor

class RFMTests(unittest.TestCase):
    def setUp(self):
        self.orders = pd.DataFrame({
            "customer_id": ["A", "A", "B", "C"],
            "invoice": ["1", "2", "3", "4"],
            "order_date": ["2011-12-01", "2011-12-09", "2011-11-30", "2011-12-01"],
            "order_value": [20., 30., 10., 20.]
        })
        self.rfm = calculate_rfm(self.orders, "2011-12-10")

    def test_rfm(self):
        a = self.rfm.set_index("customer_id").loc["A"]
        self.assertEqual(a.recency, 1)
        self.assertEqual(a.frequency, 2)
        self.assertEqual(a.monetary, 50)

    def test_scores(self):
        result = add_rfm_scores(self.rfm).set_index("customer_id")
        self.assertGreater(result.loc["A", "r_score"], result.loc["B", "r_score"])
        self.assertEqual(result.loc["B", "f_score"], result.loc["C", "f_score"])
        self.assertTrue(result[["r_score","f_score","m_score"]].isin(range(1,6)).all().all())

    def test_future_records_rejected(self):
        with self.assertRaises(ValueError):
            calculate_rfm(self.orders, "2011-12-05")

    def test_no_outlier_rows_removed(self):
        result, report = transform_rfm(self.rfm)
        self.assertEqual(len(result), len(self.rfm))
        self.assertEqual(len(report), 3)
        np.testing.assert_allclose(result["log_monetary"], np.log1p(self.rfm["monetary"]))

    def test_preprocessor_scaling(self):
        matrix = make_preprocessor().fit_transform(self.rfm[["recency","frequency","monetary"]].to_numpy())
        np.testing.assert_allclose(matrix.mean(axis=0), 0, atol=1e-9)
        np.testing.assert_allclose(matrix.std(axis=0), 1, atol=1e-9)

if __name__ == "__main__":
    unittest.main()
