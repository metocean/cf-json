"Tests for xrdataset.py"

import json
import unittest as uni

import numpy as np
import xarray as xr

# pylint: disable=unused-import
from cfjson import xrdataset  # Register the cfjson dataset accessor


class TestDimensionlessVariable(uni.TestCase):
    """Tests for dimensionless / shape=[] variables
       This is allowed in the 0.2 (-ish?) spec, but a bit tricky with xarray...
    """

    @staticmethod
    def test_xarray_json_roundtrip():
        "Test round-trip xarray -> json -> xarray"

        ds1 = xr.Dataset()
        ds1['foo'] = ([], 1)

        json_str = ds1.cfjson.json_dumps()

        ds2 = xr.Dataset()
        ds2.cfjson.from_json(json_str)

    @staticmethod
    def test_from_json_scalar():
        "Test from_json for scalar / single-value data"

        ds1 = xr.Dataset()
        ds1['foo'] = ([], 1)
        json_str = ds1.cfjson.json_dumps()

        # Convert the list-of-length-one to a scalar / single value
        dict1 = json.loads(json_str)
        data_list = dict1['variables']['foo']['data']
        data_value = data_list[0]
        dict1['variables']['foo']['data'] = data_value

        ds2 = xr.Dataset()
        ds2.cfjson.from_json(json.dumps(dict1))


class TestMixedValues(uni.TestCase):

    def load_values(self, values):
        ds = xr.Dataset()
        ds.cfjson.from_json(json.dumps({
            "dimensions": {"sample": len(values)},
            "variables": {
                "x": {"shape": ["sample"], "data": values, "attributes": {}}
            }
        }))
        return ds["x"].values

    def test_null_in_numeric_data(self):
        for number in (2, 2.5):
            with self.subTest(number=number):
                values = self.load_values([number, None])
                self.assertEqual(values.dtype.kind, "f")
                np.testing.assert_allclose(values, [number, np.nan])

    def test_strings_prevent_numeric_cast(self):
        values = self.load_values(["002", 3, None])
        self.assertEqual(values.tolist(), ["002", 3, None])

    def test_all_null(self):
        values = self.load_values([None, None])
        self.assertEqual(values.dtype.kind, "f")
        self.assertTrue(np.isnan(values).all())


class TestTimeStringTimezones(uni.TestCase):

    def test_timezone_Z(self):
        ds = xr.Dataset()
        cf_json_expected = {
            "dimensions": {"time": 2},
            "variables": {
                "x":
                    {"shape": ["time"], "data": [10, 20], "attributes": {}},
                "time": {
                    "shape": ["time"],
                    "data": ["2020-01-01T00:00:00Z", "2020-01-01T01:00:00Z"],
                    "attributes": {"units": "ISO8601 timestamps"}
                }
            }
        }
        cfjson_string = json.dumps(cf_json_expected)
        ds.cfjson.from_json(cfjson_string)
        self.assertEqual(ds['time'].dtype.kind, 'M')
        self.assertEqual(ds['x'].dtype.kind, 'i')


    def test_timezone_none(self):
        ds = xr.Dataset()
        cfjson_string_dict = {
            "dimensions": {"time": 2},
            "variables": {
                "x": {"shape": ["time"], "data": [10, 20], "attributes": {}},
                "time": {
                    "shape": ["time"],
                    "data": ["2020-01-01T00:00:00", "2020-01-01T01:00:00"],
                    "attributes": {"units": "ISO8601 timestamps"}
                }
            }
        }
        cfjson_string = json.dumps(cfjson_string_dict)
        ds.cfjson.from_json(cfjson_string)
        self.assertEqual(ds['time'].dtype, np.dtype('<M8[us]'))

    def test_timezone_mixed(self):
        ds = xr.Dataset()
        cfjson_string_dict = {
            "dimensions": {"time": 2},
            "variables": {
                "x": {"shape": ["time"], "data": [10, 20], "attributes": {}},
                "time": {
                    "shape": ["time"],
                    "data": ["2020-01-01T00:00:00", "2020-01-01T01:00:00Z"],
                    "attributes": {"units": "ISO8601 timestamps"}
                }
            }
        }
        cfjson_string = json.dumps(cfjson_string_dict)
        ds.cfjson.from_json(cfjson_string)
        self.assertEqual(ds['time'].dtype, np.dtype('O'))
