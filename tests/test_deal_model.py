import unittest

import pandas as pd

from src.deal_model import (
    DealWeights,
    build_diligence_flags,
    build_ic_memo,
    build_sector_summary,
    classify_priority,
    count_flags,
    load_targets,
    most_common_flags,
    normalize_targets,
    score_targets,
)


class DealModelTests(unittest.TestCase):
    def setUp(self):
        self.targets = pd.DataFrame(
            {
                "Target": ["A", "B", "C"],
                "Sector": ["Software", "Software", "Services"],
                "Revenue": [100.0, 120.0, 80.0],
                "Revenue_Growth": [0.18, 0.06, 0.04],
                "EBITDA_Margin": [0.23, 0.12, 0.11],
                "FCF_Conversion": [0.82, 0.45, 0.40],
                "Recurring_Revenue": [0.88, 0.50, 0.35],
                "Net_Debt_EBITDA": [0.5, 2.8, 3.2],
                "Customer_Concentration": [0.12, 0.34, 0.38],
                "Entry_EV_EBITDA": [10.0, 13.5, 14.0],
                "Sector_Growth": [0.12, 0.05, 0.04],
                "Fragmentation": [0.70, 0.55, 0.50],
                "Management_Score": [8.5, 6.4, 6.0],
                "Synergy_Potential": [0.20, 0.12, 0.10],
                "Integration_Risk": [0.22, 0.38, 0.42],
            }
        )
        self.weights = DealWeights()

    def test_normalize_targets_validates_columns(self):
        normalized = normalize_targets(self.targets)

        self.assertEqual(len(normalized), 3)
        self.assertIn("Revenue_Growth", normalized.columns)

    def test_score_targets_ranks_strong_target_first(self):
        scored = score_targets(self.targets, self.weights)

        self.assertEqual(scored.iloc[0]["Target"], "A")
        self.assertGreater(scored.iloc[0]["Deal_Score"], scored.iloc[-1]["Deal_Score"])

    def test_scores_are_bounded(self):
        scored = score_targets(self.targets, self.weights)

        self.assertGreaterEqual(scored["Deal_Score"].min(), 0)
        self.assertLessEqual(scored["Deal_Score"].max(), 100)
        self.assertIn("Enterprise_Value", scored.columns)

    def test_equity_check_uses_enterprise_value_less_debt_capacity(self):
        scored = score_targets(self.targets, self.weights)
        row = scored.loc[scored["Target"] == "A"].iloc[0]
        expected_ev = row["Revenue"] * row["EBITDA_Margin"] * row["Entry_EV_EBITDA"]
        expected_debt = row["Revenue"] * row["EBITDA_Margin"] * 3.5

        self.assertAlmostEqual(row["Enterprise_Value"], expected_ev)
        self.assertAlmostEqual(row["Estimated_Equity_Check"], expected_ev - expected_debt)

    def test_management_score_uses_one_to_ten_scale(self):
        scored = score_targets(self.targets, self.weights)
        normalized = scored.loc[scored["Target"] == "A", "Management_Score_Normalized"].iloc[0]

        self.assertAlmostEqual(normalized, (8.5 - 1.0) / 9.0 * 100)

    def test_diligence_flags_detect_risky_target(self):
        flags = build_diligence_flags(self.targets.iloc[-1])

        self.assertIn("High entry multiple", flags)
        self.assertIn("Integration risk", flags)

    def test_priority_uses_score_and_flags(self):
        scored = score_targets(self.targets, self.weights)

        self.assertIn(scored.iloc[0]["Priority"], {"High priority", "Watchlist"})
        self.assertEqual(scored.iloc[-1]["Priority"], "Pass")

    def test_count_flags_is_explicit(self):
        self.assertEqual(count_flags("None"), 0)
        self.assertEqual(count_flags("High entry multiple, Integration risk"), 2)

    def test_sector_summary_aggregates_targets(self):
        scored = score_targets(self.targets, self.weights)
        summary = build_sector_summary(scored)

        self.assertEqual(summary["Targets"].sum(), 3)
        self.assertIn("Avg_Deal_Score", summary.columns)

    def test_ic_memo_contains_top_target(self):
        scored = score_targets(self.targets, self.weights)
        memo = build_ic_memo(scored)

        self.assertIn("PE Deal Screening IC Memo", memo)
        self.assertIn("Top target", memo)
        self.assertIn("Top 3 targets", memo)
        self.assertIn("Pipeline summary", memo)

    def test_most_common_flags_summarizes_pipeline_risks(self):
        scored = score_targets(self.targets, self.weights)
        flags = most_common_flags(scored)

        self.assertIn("High entry multiple", flags)

    def test_loader_reads_sample_targets(self):
        loaded = load_targets("data/target_universe.csv")

        self.assertFalse(loaded.empty)
        self.assertIn("Target", loaded.columns)


if __name__ == "__main__":
    unittest.main()
