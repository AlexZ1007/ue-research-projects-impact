import unittest

import pandas as pd

from eu_impact.cohort import FILTER_VERSION, it_project_ids, partition
from eu_impact.distributed import validate_manifests


class DistributedTests(unittest.TestCase):
    def manifests(self):
        ids = sorted(str(i) for i in range(1600))
        return [{"person": p, "workers": 3, "filter_version": FILTER_VERSION,
                 "snapshot": {"source": "same"}, "cohort_ids": ids,
                 "assigned_ids": partition(ids, p)} for p in (1, 2, 3)]

    def test_taxonomy_filter(self):
        frame = pd.DataFrame([
            {"projectID": "1", "euroSciVocPath": "/natural sciences/computer and information sciences/algorithms", "euroSciVocTitle": "algorithms"},
            {"projectID": "2", "euroSciVocPath": "/natural sciences/biology", "euroSciVocTitle": "biology"},
            {"projectID": "3", "euroSciVocPath": "/engineering/robotics", "euroSciVocTitle": "robotics"},
            {"projectID": "4", "euroSciVocPath": "/engineering/information and communication technologies", "euroSciVocTitle": "communication"},
            {"projectID": "5", "euroSciVocPath": None, "euroSciVocTitle": None},
        ])
        self.assertEqual(it_project_ids(frame), {"1", "3", "4"})

    def test_partition(self):
        manifests = self.manifests()
        parts = [set(m["assigned_ids"]) for m in manifests]
        self.assertEqual([len(p) for p in parts], [534, 533, 533])
        self.assertEqual(len(set.union(*parts)), 1600)
        self.assertFalse(parts[0] & parts[1] or parts[1] & parts[2] or parts[0] & parts[2])
        self.assertEqual(len(validate_manifests(manifests)), 3)

    def test_wrong_worker(self):
        manifests = self.manifests()
        manifests[1]["assigned_ids"] = manifests[0]["assigned_ids"]
        with self.assertRaises(ValueError):
            validate_manifests(manifests)

    def test_different_snapshot(self):
        manifests = self.manifests()
        manifests[2]["snapshot"] = {"source": "different"}
        with self.assertRaises(ValueError):
            validate_manifests(manifests)

    def test_missing_worker(self):
        with self.assertRaises(ValueError):
            validate_manifests(self.manifests()[:2])
