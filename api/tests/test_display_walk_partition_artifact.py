"""Partition artifacts must never silently reuse a mixed parent identity."""
import copy
import tempfile
from pathlib import Path
import unittest

from display_walk_facilities import validate_manifest
from display_walk_geometry import DisplayWalkGeometry, load_network, write_network
from tests.test_display_walk_geometry import fixture


class PartitionArtifactTest(unittest.TestCase):
    def manifest(self):
        def point(n, lat, lon):
            return dict(node=n, point=[lat, lon], evidence_url=f'https://www.openstreetmap.org/node/{n}')
        return dict(schema='display_walk_facilities/v4', osm_source_sha256='fixture-v1',
                    facilities=[], groups=[dict(
                        id='osm-station-partition-90-91-92', name='A',
                        osm_partition=dict(parent_relation=90, stop_area_ids=[91, 92]),
                        evidence_url='https://www.openstreetmap.org/relation/90',
                        request_radius_m=500,
                        station_points=[point(9, 35.0004, 139)],
                        entrances=[point(1, 35, 139)])])

    def test_roundtrip_and_explicit_selection(self):
        net, manifest = fixture(), self.manifest()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'candidate.json.gz'
            sha = write_network(net, path, facilities=manifest)
            loaded = load_network(path, sha)
            self.assertEqual(loaded['tiles'], net['tiles'])
            self.assertEqual(loaded['facilities'], manifest)
            service = DisplayWalkGeometry(loaded)
            gid = manifest['groups'][0]['id']
            result = service.geometry((35.0004, 139), (35.001, 139.001), start_facility_id=gid)
            self.assertEqual(result['status'], 'available')
            self.assertEqual(result['endpoint_access'][0]['facility_id'], gid)
            with self.assertRaisesRegex(ValueError, 'unknown reviewed'):
                service.geometry((35.0004, 139), (35.001, 139.001),
                                 start_facility_id='osm-relation-90')

    def test_invalid_or_mixed_partition_identities_fail(self):
        net = fixture()
        for variant in ('old_schema', 'unsorted', 'overlap', 'parent', 'wrong_id'):
            with self.subTest(variant=variant):
                manifest = self.manifest()
                row = manifest['groups'][0]
                if variant == 'old_schema':
                    manifest['schema'] = 'display_walk_facilities/v3'
                elif variant == 'unsorted':
                    row['osm_partition']['stop_area_ids'] = [92, 91]
                elif variant == 'wrong_id':
                    row['id'] = 'osm-station-partition-90-91'
                else:
                    other = copy.deepcopy(row)
                    if variant == 'overlap':
                        other.update(id='osm-station-partition-90-92-93',
                                     osm_partition=dict(parent_relation=90, stop_area_ids=[92, 93]))
                    else:
                        del other['osm_partition']
                        other.update(id='osm-relation-90', osm_object=dict(type='relation', id=90))
                    manifest['groups'].append(other)
                with self.assertRaises(ValueError):
                    validate_manifest(net, manifest)


if __name__ == '__main__':
    unittest.main()
