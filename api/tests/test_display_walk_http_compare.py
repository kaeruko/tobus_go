"""The approved one-ULP policy must never weaken geometry/identity checks."""
import copy
import math
import unittest

from benchmarks.osm_facility_batch_2026_11_30.http_compare import compare_geometry, JsonMismatch


def response():
    return dict(status='available',endpoint_offsets_m=[1.0,0.0],points=[[35.0,139.0],[35.001,139.001]],
                endpoint_access=[dict(facility_id='osm-station-partition-1-2',osm_node_id=3),None])


class HttpGeometryCompareTest(unittest.TestCase):
    def test_exact_and_signed_adjacent_float_audit(self):
        expected=response()
        self.assertEqual(compare_geometry(expected,copy.deepcopy(expected)),[])
        for x in (1.0,2.0,-1.0,0.0,-0.0,math.ulp(0.0)):
            for direction in (-math.inf,math.inf):
                with self.subTest(x=x,direction=direction):
                    expected=response();expected['endpoint_offsets_m'][0]=x
                    actual=copy.deepcopy(expected);actual['endpoint_offsets_m'][0]=math.nextafter(x,direction)
                    log=compare_geometry(expected,actual)
                    self.assertEqual(len(log),1)
                    self.assertEqual(log[0]['expected'],x)
                    self.assertEqual(log[0]['actual'],actual['endpoint_offsets_m'][0])
                    self.assertEqual(log[0]['ulp_difference'],1)
                    self.assertEqual(log[0]['signed_ulp_difference'],1 if direction>0 else -1)

    def test_two_adjacent_steps_in_either_direction_fail(self):
        for x in (1.0,2.0,-1.0,0.0,math.ulp(0.0)):
            for direction in (-math.inf,math.inf):
                expected=response();expected['endpoint_offsets_m'][0]=x
                actual=copy.deepcopy(expected)
                actual['endpoint_offsets_m'][0]=math.nextafter(math.nextafter(x,direction),direction)
                with self.subTest(x=x,direction=direction),self.assertRaises(JsonMismatch):
                    compare_geometry(expected,actual)

    def test_nonfinite_values_in_either_operand_fail_even_if_equal(self):
        for value in (math.nan,math.inf,-math.inf):
            for side in ('expected','actual','both'):
                expected=response();actual=response()
                if side in ('expected','both'):expected['endpoint_offsets_m'][0]=value
                if side in ('actual','both'):actual['endpoint_offsets_m'][0]=value
                with self.subTest(value=value,side=side),self.assertRaises(JsonMismatch):
                    compare_geometry(expected,actual)

    def test_offset_type_shape_and_array_length_mismatch_fail(self):
        for value in ([1,0.0],[True,0.0],['1',0.0],[None,0.0],[1.0],
                      [1.0,0.0,0.0],[[1.0],0.0],None,{'0':1.0},(1.0,0.0)):
            actual=response();actual['endpoint_offsets_m']=value
            with self.subTest(value=value),self.assertRaises(JsonMismatch):compare_geometry(response(),actual)

    def test_other_json_values_types_and_nested_offsets_remain_strict(self):
        mutations=[lambda r:r['points'][0].__setitem__(0,math.nextafter(35.0,math.inf)),
                   lambda r:r.__setitem__('status','no_ground_match'),
                   lambda r:r['endpoint_access'][0].__setitem__('facility_id','other'),
                   lambda r:r['endpoint_access'][0].__setitem__('osm_node_id',4),
                   lambda r:r['endpoint_access'][0].__setitem__('osm_node_id',3.0),
                   lambda r:r.__setitem__('extra',True),lambda r:r.pop('points')]
        for mutate in mutations:
            actual=response();mutate(actual)
            with self.assertRaises(JsonMismatch):compare_geometry(response(),actual)
        expected=dict(nested=dict(endpoint_offsets_m=[1.0]));actual=copy.deepcopy(expected)
        actual['nested']['endpoint_offsets_m'][0]=math.nextafter(1.0,math.inf)
        with self.assertRaises(JsonMismatch):compare_geometry(expected,actual)
        # An allowed offset never masks a later coordinate mismatch.
        expected=response();actual=response();actual['endpoint_offsets_m'][0]=math.nextafter(1.0,math.inf)
        actual['points'][0][0]+=1
        with self.assertRaises(JsonMismatch):compare_geometry(expected,actual)


if __name__=='__main__':unittest.main(failfast=True)
