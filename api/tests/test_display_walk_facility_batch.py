"""Batch adoption requires OSM identity, exclusive membership and ground topology."""
import copy
import tempfile
from pathlib import Path
import unittest

from benchmarks.osm_facility_batch_2026_11_30.build import ancestry, generate
from display_walk_facilities import validate_manifest
from display_walk_geometry import DisplayWalkGeometry, write_network, load_network
from tests.test_display_walk_geometry import fixture


def evidence():
    node=lambda nid,point,tags:dict(id=nid,point=point,tags=tags)
    station=node(3,[35.001,139.001],dict(railway='station',name='Same name'))
    entrance=node(1,[35,139],dict(railway='subway_entrance'))
    entrance['ground_node_present']=True
    member=lambda kind,nid:dict(type=kind,ref=nid,role='')
    area=dict(id=20,tags=dict(public_transport='stop_area'),members=[member('n',3),member('n',1)])
    group=dict(id=10,tags=dict(public_transport='stop_area_group'),members=[member('r',20)])
    data=dict(pbf_sha256='fixture-v1',nodes=[station,entrance],entrances=[entrance],
              relations=[area,group],ways=[],area_relations=[])
    return data,dict(relations=[]),dict(facilities=[],groups=[])


class BatchFacilityTest(unittest.TestCase):
    def test_explicit_membership_and_versioned_generic_object_roundtrip(self):
        data,supplement,base=evidence();net=fixture()
        manifest,records,_=generate(data,supplement,base,net)
        self.assertEqual([g['id'] for g in manifest['groups']],['osm-relation-10'])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'network.gz';digest=write_network(net,p,facilities=manifest)
            restored=load_network(p,digest)
            service=DisplayWalkGeometry(restored)
            self.assertEqual(set(service.facilities.groups),{'osm-relation-10'})
            self.assertEqual(restored['tiles'],net['tiles'])
        bad=copy.deepcopy(manifest);bad['groups'][0]['osm_object']['type']='way'
        with self.assertRaises(ValueError):validate_manifest(net,bad)
        self.assertEqual(sum(r['status']=='represented' for r in records),2)

    def test_equal_names_and_coordinates_do_not_authorize_cross_area_entrance(self):
        data,supplement,base=evidence()
        data['nodes'].append(dict(id=5,point=[35.001,139.001],tags=dict(railway='station',name='Same name')))
        data['relations'].append(dict(id=30,tags=dict(public_transport='stop_area'),members=[
            dict(type='n',ref=5,role=''),dict(type='n',ref=1,role='')]))
        manifest,_,audit=generate(data,supplement,base,fixture())
        self.assertEqual(manifest['groups'],[])
        self.assertTrue(all('other_railway_stop_area_membership' in e['rejected'] for e in audit))

    def test_closed_restricted_nonground_and_missing_nodes_are_held(self):
        for tags,ground in [(dict(note='closed for construction'),True),(dict(access='private'),True),
                            (dict(level='-1'),True),({},False)]:
            with self.subTest(tags=tags,ground=ground):
                data,supplement,base=evidence();data['entrances'][0]['tags'].update(tags)
                data['entrances'][0]['ground_node_present']=ground
                manifest,_,_=generate(data,supplement,base,fixture())
                self.assertEqual(manifest['groups'],[])

    def test_bus_boundary_requires_shared_node_identity_not_nearby_coordinates(self):
        data,supplement,base=evidence();data['relations']=[]
        data['entrances'][0]['tags']=dict(entrance='yes')
        data['ways']=[dict(id=40,tags=dict(amenity='bus_station'),refs=[1,2,3,1],
            polygon=[[35,139],[35,139.001],[35.001,139.001],[35,139]])]
        manifest,_,_=generate(data,supplement,base,fixture())
        self.assertEqual([g['id'] for g in manifest['groups']],['osm-way-40'])
        data['ways'][0]['refs']=[9,2,3,9]
        manifest,_,_=generate(data,supplement,base,fixture())
        self.assertEqual(manifest['groups'],[])

    def test_missing_cyclic_and_multiple_parent_ancestry_fail_closed(self):
        relation=lambda i,refs:dict(id=i,tags=dict(public_transport='stop_area_group'),
            members=[dict(type='r',ref=n,role='') for n in refs])
        rows={i['id']:i for i in [relation(1,[2]),relation(2,[1])]}
        self.assertIn('cyclic_group_ancestry',ancestry(rows)[1][1])
        rows={i['id']:i for i in [relation(1,[3]),relation(2,[3]),relation(3,[])]}
        self.assertIn('multiple_unrelated_parent_groups',ancestry(rows)[3][1])
        data,supplement,base=evidence();data['relations'][1]['members'].append(dict(type='r',ref=99,role=''))
        manifest,records,_=generate(data,supplement,base,fixture())
        self.assertEqual(manifest['groups'],[])
        self.assertTrue(any('missing_group_relation' in r['reasons'] for r in records))


if __name__=='__main__':unittest.main(failfast=True)
