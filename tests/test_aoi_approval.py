"""Approval integrity tests use the actual archived proposal; never create approvals."""
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('approve_al_reem',ROOT/'scripts/approve_al_reem.py')
approval=importlib.util.module_from_spec(spec)
spec.loader.exec_module(approval)


class ApprovalIntegrity(unittest.TestCase):
    def test_archived_coordinates_exactly_match_source_and_reviewed_checksum(self):
        feature=approval.verify_files(ROOT/'docs/study-areas/al-reem-proposal-v1')
        self.assertEqual(len(feature['geometry']['coordinates']),3)

    def test_changed_geometry_and_source_fail_closed(self):
        directory=ROOT/'docs/study-areas/al-reem-proposal-v1'
        import json
        for name in ['source.osm','proposal.geojson']:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                target=Path(temporary)
                for source in ['source.osm','proposal.geojson']: shutil.copyfile(directory/source,target/source)
                if name=='source.osm': (target/name).write_bytes((target/name).read_bytes()+b' ')
                else:
                    feature=json.loads((target/name).read_text());feature['geometry']['coordinates'][0][0][0][0]+=.0000001
                    (target/name).write_text(json.dumps(feature))
                with self.assertRaises(ValueError): approval.verify_files(target)
