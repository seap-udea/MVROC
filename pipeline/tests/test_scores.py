import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scores


class ScoreTests(unittest.TestCase):
    def test_bounds_and_monotonicity_of_each_criterion(self):
        baseline = dict(
            amp=1.0, scatter=0.05, chi2_nu=1.0, mean_error=0.02,
            n_points=100, missing_phase_fraction=0.0, max_phase_gap=0.1,
        )
        self.assertAlmostEqual(scores.score_metrics(**baseline)["MQ"], 1.0)
        worst = dict(
            amp=1.0, scatter=0.3, chi2_nu=10.0, mean_error=0.25,
            n_points=20, missing_phase_fraction=0.5, max_phase_gap=0.5,
        )
        self.assertAlmostEqual(scores.score_metrics(**worst)["MQ"], 9.0)
        for key in ("scatter", "chi2_nu", "mean_error", "n_points",
                    "missing_phase_fraction", "max_phase_gap"):
            altered = baseline | {key: worst[key]}
            with self.subTest(criterion=key):
                self.assertGreater(scores.score_metrics(**altered)["MQ"], 1.0)
                self.assertLessEqual(scores.score_metrics(**altered)["MQ"], 9.0)

    def test_invalid_inputs_are_not_scored(self):
        with self.assertRaises(ValueError):
            scores.score_metrics(0, 0.1, 1, 0.1, 100, 0, 0.1)
        with self.assertRaises(ValueError):
            scores.score_metrics(1, 0.1, np.nan, 0.1, 100, 0, 0.1)
        with self.assertRaises(ValueError):
            scores.score_metrics(1, 0.1, 1, 0.1, 100, 0, 1.1)

    def test_phase_wraparound_and_measurement_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "folding.csv"
            pd.DataFrame({
                "phase": [0.99, 0.01, 0.20, 0.21],
                "H_err": [0.01, 0.02, 0.03, 0.04],
                "filt": ["g", "g", "r", "r"],
            }).to_csv(path, index=False)
            counts = dict.fromkeys(scores.FILTERS, 0) | {"g": 2, "r": 2}
            result = scores.folding_metrics(path, counts)
            self.assertEqual(result["n_points"], 4)
            self.assertEqual(result["empty_phase_bins"], 17)
            self.assertAlmostEqual(result["max_phase_gap"], 0.78)
            self.assertAlmostEqual(result["mean_H_err"], 0.025)
            with self.assertRaisesRegex(ValueError, "count does not match"):
                scores.folding_metrics(path, counts | {"g": 1})

    def test_band_figures_follow_the_current_bands(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            figures = root / "figures"
            figures.mkdir()
            (figures / "2008_EX119_S2_solution.webp").write_bytes(b"figure")
            table = pd.DataFrame(
                {"provid": ["2008 EX119"], "solution_id": [2], "band_MQ": ["B"]}
            )
            out = root / "scores"
            scores.link_band_figures(table, figures, out)
            link = out / "scores_figures_B" / "2008_EX119_S2_solution.webp"
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.read_bytes(), b"figure")

            scores.link_band_figures(table.assign(band_MQ="C"), figures, out)
            self.assertFalse(link.is_symlink())
            self.assertTrue((out / "scores_figures_C" / link.name).is_file())

            with self.assertRaises(FileNotFoundError):
                scores.link_band_figures(table.assign(solution_id=3), figures, out)
            self.assertTrue((out / "scores_figures_C" / link.name).is_file())

    def test_original_panel_is_checked_against_solution_period(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            pd.DataFrame({
                "phase": [0.1, 0.6],
                "H_err": [0.02, 0.03],
                "filt": ["g", "r"],
            }).to_csv(path / "2008_EX119_P2_folding.csv", index=False)
            solutions = pd.DataFrame([{
                "provid": "2008 EX119", "solution_id": 2, "p_rot_h": 5.32,
                "amp": 0.3, "scatter": 0.05, "chi2_nu": 2,
                "n_obs_u": 0, "n_obs_g": 1, "n_obs_r": 1,
                "n_obs_i": 0, "n_obs_z": 0, "n_obs_y": 0,
            }])
            foldings = pd.DataFrame({
                "provid": ["2008 EX119", "2008 EX119"],
                "p_rot_fold_h": [3.4, 5.32],
            })
            result = scores.build_scores(solutions, foldings, path)
            self.assertEqual(len(result), 1)
            self.assertEqual(result.iloc[0]["solution_id"], 2)
            self.assertNotIn("folding_file", result.columns)
            self.assertAlmostEqual(result.iloc[0]["mean_H_err"], 0.025)
            self.assertEqual(list(result.columns[-2:]), ["MQ", "band_MQ"])
            self.assertEqual(result.iloc[0]["band_MQ"],
                             scores.quality_band(result.iloc[0]["MQ"]))
            foldings.loc[1, "p_rot_fold_h"] = 6.0
            with self.assertRaisesRegex(ValueError, "period does not match"):
                scores.build_scores(solutions, foldings, path)


if __name__ == "__main__":
    unittest.main()
