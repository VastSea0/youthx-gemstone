import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import campaign
from investigate import changes
from auto_scan import scenarios, stress_scenarios


def sample_stats():
    return dict(
        correct={k: [32, 32] for k in ("clean", "paint", "spot", "hole")},
        errors={},
        extra=0,
        leakedPixels=0,
        coverage=0.998,
    )


class SeriesTests(TestCase):
    def test_reject_confusion_or_leak(self):
        self.assertTrue(campaign.passes(sample_stats()))
        for patch_data in (
            dict(extra=1),
            dict(coverage=0.994),
            dict(leakedPixels=1),
            dict(errors={"paint → Delik": 1}),
        ):
            self.assertFalse(campaign.passes(sample_stats() | patch_data))
        short = sample_stats()
        short["correct"]["clean"] = [31, 32]
        self.assertFalse(campaign.passes(short))

    def test_no_duplicate_trials_and_three_consecutive_passes(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(campaign, "STORE", Path(tmp)),
            patch.object(campaign, "run", return_value=sample_stats()) as run,
            patch.object(campaign, "investigate", return_value={}),
        ):
            campaign.campaign(11, 1, 2)
            self.assertEqual(run.call_count, 2)
            campaign.campaign(11, 1, 6)
            self.assertEqual(run.call_count, 3)
            self.assertEqual(run.call_args.kwargs["seed"], 13)
            self.assertIn(
                "Üç ardışık tur",
                next(Path(tmp).glob("*/README.md")).read_text(encoding="utf8"),
            )

    def test_stress_profile_is_paired_and_independent(self):
        original = list(scenarios(8001, 5))
        stressed = list(stress_scenarios(8001, 5))
        self.assertEqual(stressed, list(stress_scenarios(8001, 5)))
        for row in stressed:
            self.assertEqual(row["p"], stressed[0]["p"])
            self.assertEqual(row["v"], stressed[0]["v"])
        self.assertIn("softness", stressed[2]["defects"][0])
        self.assertNotIn("softness", original[2]["defects"][0])
        self.assertEqual(original, list(scenarios(8001, 5)))

    def test_standard_and_stress_outputs_do_not_mix(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(campaign, "STORE", Path(tmp)),
            patch.object(campaign, "run", return_value=sample_stats()) as run,
            patch.object(campaign, "investigate", return_value={}) as probe,
        ):
            campaign.campaign(2, 1, 1)
            campaign.campaign(2, 1, 1, stress=True)
            self.assertEqual(run.call_count, 2)
            self.assertIn("stress", probe.call_args.args[0].name)
            self.assertEqual(len(list(Path(tmp).glob("series-*"))), 2)

    def test_probes_change_one_factor(self):
        base = dict(
            kind="hole",
            v=20,
            p=dict(
                jpeg=85, noise=1, wb=0.88, light=0.8, shadow=0.6, focus=150, height=150
            ),
            panel=False,
        )
        for _, case in changes(base):
            changed = sum(case[k] != base[k] for k in ("v", "panel"))
            changed += sum(case["p"][k] != value for k, value in base["p"].items())
            self.assertEqual(changed, 1)
