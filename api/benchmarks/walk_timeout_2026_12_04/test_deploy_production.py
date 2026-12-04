"""Release guard regression tests. No network, Docker, Git or AWS mutations."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import deploy_production as release


class ReleaseGuardTest(unittest.TestCase):
    def test_unexpected_production_image_stops_before_evidence_or_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/'release'
            with patch.object(release, 'source_gate', return_value='source'), \
                    patch.object(release, 'aws', return_value='314267685786'), \
                    patch.object(release, 'state', return_value={'Image':'unexpected'}), \
                    patch.object(release, 'config', return_value={}), \
                    patch.object(release, 'run') as probe:
                with self.assertRaises(AssertionError):
                    release.prepare(out)
                self.assertFalse(out.exists())
                probe.assert_not_called()

    def test_deployment_plan_prevents_reentering_a_previous_update(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out/'prepared.json').write_text(json.dumps({'status':'PASS'}))
            (out/'deployment-plan.json').write_text('{}')
            with patch.object(release, 'source_gate') as gate, \
                    patch.object(release, 'aws') as aws:
                with self.assertRaises(AssertionError):
                    release.deploy(out)
                gate.assert_not_called()
                aws.assert_not_called()

    def test_changed_revision_stops_before_registry_auth_or_code_update(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out/'prepared.json').write_text(json.dumps({'status':'PASS'}))
            (out/'prepare.json').write_text(json.dumps({'source':'source',
                'old':{'Image':release.OLD,'Revision':'original'}}))
            with patch.object(release, 'source_gate', return_value='source'), \
                    patch.object(release, 'state', return_value={'Image':release.OLD,'Revision':'changed'}), \
                    patch.object(release.subprocess, 'check_output') as command, \
                    patch.object(release, 'aws') as aws:
                with self.assertRaises(AssertionError):
                    release.deploy(out)
                command.assert_not_called()
                aws.assert_not_called()

    def test_only_generated_step_ids_are_removed_from_response_comparison(self):
        value = {'request_id':'keep', 'fare':210, 'meters':445, 'seconds':900,
                 'candidates':[{'rank':1,'steps':[{'step_id':'generated','station_id':'keep'}]}]}
        normalized = release.normalized(value)
        changed = json.loads(json.dumps(value))
        changed['candidates'][0]['steps'][0]['step_id'] = 'another-generated'
        self.assertEqual(normalized, release.normalized(changed))
        for field in ('fare','meters','seconds','request_id'):
            changed = dict(value, **{field:'changed'})
            self.assertNotEqual(normalized, release.normalized(changed))

    def test_optimized_python_cannot_disable_release_guards(self):
        result = subprocess.run([sys.executable, '-O', str(Path(release.__file__)), '--help'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Release gates require assertions', result.stderr)


if __name__ == '__main__':
    unittest.main(failfast=True, verbosity=2)
