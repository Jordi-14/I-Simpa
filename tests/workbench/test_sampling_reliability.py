import unittest
from isimpa_workbench.sampling_reliability import (
    replicate_summary,
    summarize,
    paired_treatment,
)


class SamplingReliability(unittest.TestCase):
    def test_linear_mean_retains_zero_and_missing_without_db_floor(self):
        s = replicate_summary([0, None, 2, 4])
        self.assertEqual(s["meanEnergy"], 2)
        self.assertEqual(s["zero"], 1)
        self.assertEqual(s["missing"], 1)
        self.assertIsNone(s["seedStdDevDb"])

    def test_refinement_requires_replicates_and_previous_level(self):
        cases = [
            {
                "scenarioId": "a",
                "particles": n,
                "seed": seed,
                "samples": {"map:one": 1e-4},
            }
            for n in (100, 400)
            for seed in (1, 2, 3)
        ]
        groups = summarize(cases)["groups"]
        self.assertFalse(groups[0]["meetsConfiguredSamplingCheck"])
        self.assertTrue(groups[1]["meetsConfiguredSamplingCheck"])

    def test_zero_and_missing_samples_prevent_blanket_convergence_claim(self):
        cases = [
            {
                "scenarioId": "a",
                "particles": n,
                "seed": seed,
                "samples": {"map:one": 0 if seed == 1 else 1e-4},
            }
            for n in (100, 400)
            for seed in (1, 2, 3)
        ]
        self.assertFalse(summarize(cases)["groups"][-1]["meetsConfiguredSamplingCheck"])

    def test_paired_sign_can_be_unresolved_with_slight_mean_change(self):
        cases = []
        for scenario in ("a", "b"):
            for seed in (1, 2, 3):
                cases.append(
                    {
                        "scenarioId": scenario,
                        "particles": 100,
                        "seed": seed,
                        "samples": {
                            "cell": 1 if scenario == "a" else [1, 2, 0.51][seed - 1]
                        },
                    }
                )
        r = paired_treatment(cases, "a", "b")["groups"][0]
        self.assertEqual(r["matchedPositiveSamples"], 1)
        self.assertFalse(r["samples"][0]["signResolved"])

    def test_duplicates_are_not_counted_as_independent_seeds(self):
        run = {"scenarioId": "a", "particles": 100, "seed": 1, "samples": {"x": 1}}
        with self.assertRaisesRegex(ValueError, "independent"):
            summarize([run, run])
