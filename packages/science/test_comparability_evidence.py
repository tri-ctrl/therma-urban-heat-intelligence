"""Explicit SYNTHETIC fixtures for provenance, time, missing-data and gate safety."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from comparability_evidence import (POWER_UNITS, assessment, brackets, capture, captured_json,
                                    native_acquisition, power_series, station_series, verified_bytes)


def power_fixture():
    labels = {f'20230604{hour:02d}': 0 for hour in range(24)}
    return {'header': {'time_standard': 'UTC', 'start': '20230604', 'end': '20230604',
                       'fill_value': -999, 'sources': ['SYNTHETIC'], 'api': {'version': 'SYNTHETIC'}},
            'parameters': {k: {'units': v} for k, v in POWER_UNITS.items()},
            'geometry': {'type': 'Point', 'coordinates': [54, 24]},
            'properties': {'parameter': {k: dict(labels) for k in POWER_UNITS}}}


def station_fixture():
    return {'STATION': '41216099999', 'DATE': '2023-06-04T06:00:00', 'TMP': '-0010,1',
            'DEW': '+0000,1', 'WND': '999,9,V,0000,1', 'REPORT_TYPE': 'SYNTHETIC',
            'SOURCE': 'SYNTHETIC', 'QUALITY_CONTROL': 'SYNTHETIC', 'NAME': 'SYNTHETIC',
            'LATITUDE': '24', 'LONGITUDE': '54', 'ELEVATION': '5', 'AA1': '01,0000,9,1'}


class EvidenceTests(unittest.TestCase):
    def test_native_precision_identity_and_timezone(self):
        image = {'SPACECRAFT_ID': 'LANDSAT_9', 'SENSOR_ID': 'OLI_TIRS', 'WRS_PATH': '160', 'WRS_ROW': '43',
                 'DATE_ACQUIRED': '2023-06-04', 'SCENE_CENTER_TIME': '06:46:01.6110179Z',
                 'SUN_ELEVATION': '68.9', 'SUN_AZIMUTH': '91.1', 'CLOUD_COVER': '0', 'CLOUD_COVER_LAND': '0'}
        raw = json.dumps({'LANDSAT_METADATA_FILE': {'IMAGE_ATTRIBUTES': image}}).encode()
        asset = {'sha256': hashlib.sha256(raw).hexdigest(), 'assetName': 'mtl.json',
                 'itemId': 'SYNTHETIC', 'runId': 'SYNTHETIC', 'id': 'SYNTHETIC'}
        observation = {'sceneId': 'SYNTHETIC', 'sourceRunId': 'SYNTHETIC', 'sensor': 'landsat-9',
                       'acquiredAt': '2023-06-04T06:46:01.611017Z'}
        stac = {'id': 'SYNTHETIC', 'properties': {'datetime': observation['acquiredAt']}}
        result = native_acquisition(raw, asset, observation, stac)
        self.assertEqual(result['nativeAcquiredAt'], '2023-06-04T06:46:01.6110179Z')
        self.assertEqual(result['acquiredAtDubaiNative'], '2023-06-04T10:46:01.6110179+04:00')
        with self.assertRaises(ValueError):
            native_acquisition(raw, asset, {**observation, 'acquiredAt': '2023-06-04T07:00:00Z'}, stac)
        with self.assertRaises(ValueError):
            native_acquisition(raw + b' ', asset, observation, stac)

    def test_xml_entity_and_duplicate_fields_fail_closed(self):
        for raw in [b'<!DOCTYPE a><LANDSAT_METADATA_FILE/>',
                    b'<LANDSAT_METADATA_FILE><IMAGE_ATTRIBUTES><A>1</A><A>2</A></IMAGE_ATTRIBUTES></LANDSAT_METADATA_FILE>']:
            asset = {'sha256': hashlib.sha256(raw).hexdigest(), 'assetName': 'mtl.xml'}
            with self.assertRaises(ValueError):
                native_acquisition(raw, asset, {}, {})

    def test_power_missing_zero_negative_and_spatial_support(self):
        document = power_fixture()
        document['properties']['parameter']['T2M'].update({'2023060406': -999, '2023060407': -2})
        data = power_series(document, '2023-06-04')
        self.assertIsNone(data['variables']['T2M']['records'][6]['value'])
        self.assertEqual(data['variables']['T2M']['records'][7]['value'], -2)
        self.assertEqual(data['variables']['PRECTOTCORR']['records'][6]['value'], 0)
        self.assertEqual(data['variables']['T2M']['gridDegreesLatitudeLongitude'], [.5, .625])
        self.assertEqual(data['variables']['ALLSKY_SFC_SW_DWN']['gridDegreesLatitudeLongitude'], [1, 1])
        self.assertEqual(data['variables']['T2M']['evidenceClass'], 'MODELLED')
        self.assertIsNone(data['sourceGridCenter'])

    def test_power_local_solar_time_unit_drift_missing_hour_and_nonfinite_rejected(self):
        variants = []
        d = power_fixture(); d['header']['time_standard'] = 'LST'; variants.append(d)
        d = power_fixture(); d['parameters']['T2M']['units'] = 'K'; variants.append(d)
        d = power_fixture(); del d['properties']['parameter']['T2M']['2023060400']; variants.append(d)
        d = power_fixture(); d['properties']['parameter']['T2M']['2023060400'] = float('nan'); variants.append(d)
        for document in variants:
            with self.assertRaises(ValueError):
                power_series(document, '2023-06-04')

    def test_station_scaling_missing_and_qc_are_separate(self):
        data = station_series([station_fixture()], '2023-06-04', '41216099999')
        row = data['records'][0]
        self.assertEqual(row['airTemperature']['value'], -1)
        self.assertEqual(row['dewPoint']['value'], 0)
        self.assertEqual(row['windSpeed']['value'], 0)
        self.assertIsNone(row['windDirection']['value'])
        self.assertIsNone(data['sensorHeightsMeters'])
        self.assertEqual(row['precipitationFieldsRaw'], {'AA1': '01,0000,9,1'})
        suspect = station_fixture(); suspect['TMP'] = '+0300,2'; suspect['DEW'] = '+9999,9'
        row = station_series([suspect], '2023-06-04', '41216099999')['records'][0]
        self.assertIsNone(row['airTemperature']['value'])
        self.assertEqual(row['airTemperature']['providerEncodedValue'], '+0300')
        self.assertEqual(row['dewPoint']['nullReason'], 'PROVIDER_MISSING')

    def test_station_wrong_scope_empty_and_duplicate_reports(self):
        row = station_fixture()
        for rows, day, station in [([], '2023-06-04', '41216099999'),
                                   ([row], '2023-06-05', '41216099999'),
                                   ([row], '2023-06-04', '41217099999')]:
            with self.assertRaises(ValueError):
                station_series(rows, day, station)
        second = {**row, 'REPORT_TYPE': 'SYNTHETIC_ALTERNATIVE'}
        self.assertEqual(len(station_series([row, second], '2023-06-04', '41216099999')['records']), 2)

    def test_brackets_preserve_duplicates_and_do_not_interpolate(self):
        rows = [{'t': f'2023-06-04T0{h}:00:00Z', 'v': i} for i, h in enumerate((5, 6, 6, 7, 8))]
        result = brackets(rows, '2023-06-04T06:46:00Z', 't')
        self.assertEqual([r['v'] for r in result], [1, 2, 3])
        self.assertEqual([r['labelOffsetSeconds'] for r in result], [-2760, -2760, 840])
        self.assertEqual(brackets([], '2023-06-04T06:46:00Z', 't'), [])

    def test_five_dates_and_obtained_weather_never_authorize_scientific_gate(self):
        acquisitions = [{'nativeAcquiredAt': f'2023-06-{day:02d}T06:00:00Z', 'sceneId': str(day),
                         'weather': 'SYNTHETIC_AVAILABLE'} for day in range(1, 6)]
        summary = {'referenceKind': 'URBAN_RELATIVE', 'referenceCells': 30,
                   'config': {'minimumReferenceCells': 30, 'minimumReferenceCoverage': .7}}
        result = assessment(acquisitions, summary)
        self.assertTrue(result['fiveDistinctDatesPresent'])
        self.assertIsNone(result['scientificallyComparableScenes'])
        self.assertEqual(result['taskStatus'], 'blocked')
        self.assertFalse(result['TH014Eligible'])
        self.assertEqual(result['independentValidation'], 'NOT_PERFORMED')

    def test_checksum_and_200_html_cannot_be_ingested_as_observations(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); raw = b'<html>SYNTHETIC migration page</html>'
            (root / 'bad.raw').write_bytes(raw)
            metadata = {'httpStatus': 200, 'sha256': hashlib.sha256(raw).hexdigest(), 'byteSize': len(raw)}
            (root / 'bad.retrieval.json').write_text(json.dumps(metadata))
            with self.assertRaises(ValueError):
                captured_json(root, 'bad')
            with self.assertRaises(ValueError):
                verified_bytes(root / 'bad.raw', '0' * 64)

    def test_connector_denies_private_hosts_credentials_and_redirects(self):
        with tempfile.TemporaryDirectory() as temporary:
            for url in ['http://power.larc.nasa.gov/', 'https://127.0.0.1/',
                        'https://user:secret@power.larc.nasa.gov/', 'https://power.larc.nasa.gov:8080/']:
                with self.assertRaises(ValueError):
                    capture(temporary, 'synthetic', url)
        from comparability_evidence import NoRedirect
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, '', {}, 'https://127.0.0.1'))


if __name__ == '__main__':
    unittest.main()
