"""No network or mutations: guard the approved arrival release."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import deploy_walk_arrival_2026_12_05 as arrival


class ArrivalReleaseTest(unittest.TestCase):
    def test_probe_restores_original_cases_after_failure(self):
        def fail(*args):
            self.assertEqual(arrival.probe_http.CASES[2]['end_place_id'],arrival.PLACE)
            raise ValueError('fixture')
        with patch.object(arrival,'_http_run',side_effect=fail), self.assertRaises(ValueError):
            arrival.aware_run('base','output')
        self.assertEqual(arrival.probe_http.CASES,arrival.ORIGINAL_CASES)

    def test_changed_revision_stops_before_ecr_auth(self):
        release = arrival.release
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            (out/'prepared.json').write_text('{"status":"PASS"}')
            (out/'prepare.json').write_text(json.dumps(dict(source='source',old=dict(Image=arrival.OLD,Revision='old'))))
            with patch.object(release,'source_gate',return_value='source'), \
                    patch.object(release,'state',return_value=dict(Image=arrival.OLD,Revision='changed')), \
                    patch.object(release.subprocess,'check_output') as command, \
                    patch.object(release,'aws') as aws, self.assertRaises(AssertionError):
                release.deploy(out)
            command.assert_not_called()
            aws.assert_not_called()

    def test_timeout_and_wrong_point_count_rejected(self):
        for seconds,points in [(10.1,7),(.5,2)]:
            with self.subTest(seconds=seconds,points=points), tempfile.TemporaryDirectory() as folder:
                out=Path(folder)
                (out/'summary.json').write_text(json.dumps([dict(case=0,mode='single',http_status=200,
                    status='available',points=points,seconds=seconds)]))
                with self.assertRaises(RuntimeError):arrival.check_aware(out)

    def test_release_uses_arrival_image_and_expected_rollback(self):
        self.assertEqual(arrival.release.IMAGE,arrival.IMAGE)
        self.assertEqual(arrival.release.OLD,arrival.OLD)
        self.assertTrue(arrival.release.DEST.endswith(':walk-place-arrival-20261205'))
        self.assertEqual(arrival.release.run,arrival.aware_run)


if __name__ == '__main__':
    unittest.main(failfast=True,verbosity=2)
