import io
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from package_research import build,verify

class ResearchPackageTests(unittest.TestCase):
    def test_existing_baseline_archive_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz';path.parent.mkdir(parents=True);path.write_bytes(b'SYNTHETIC protected archive fixture')
            with self.assertRaisesRegex(ValueError,'Protected THERMA2.0baseline'):build(root,path)
            self.assertEqual(path.read_bytes(),b'SYNTHETIC protected archive fixture')
    def test_reproducible_source_hashes_exclude_private_environment_build_outputs_and_browser_traces(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'apps/web/src').mkdir(parents=True);(root/'apps/web/node_modules').mkdir()
            (root/'README.md').write_text('SYNTHETIC packaging fixture\n');(root/'apps/web/src/main.ts').write_text('export const fixture = true;\n')
            (root/'apps/web/.env').write_text('SYNTHETIC_PRIVATE_FIXTURE=never-package');(root/'apps/web/node_modules/private.js').write_text('excluded')
            (root/'docs/design').mkdir(parents=True);(root/'docs/design/smoke-trace.zip').write_bytes(b'SYNTHETIC browser trace fixture; excluded')
            a=build(root,root/'one.tgz');b=build(root,root/'two.tgz');self.assertEqual(a['sha256'],b['sha256'])
            files=verify(root/'one.tgz')['files'];self.assertEqual(set(files),{'README.md','apps/web/src/main.ts'})
            self.assertNotIn('private',str(files))
    def test_unsafe_or_missing_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'bad.tgz'
            with tarfile.open(path,'w:gz') as archive:
                info=tarfile.TarInfo('../outside');info.size=1;archive.addfile(info,io.BytesIO(b'x'))
            with self.assertRaises(ValueError):verify(path)
    def test_declared_but_unsafe_members_and_corrupt_payload_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            for name,symlink,sha in [('../README.md',False,hashlib.sha256(b'x').hexdigest()),('README.md',True,hashlib.sha256(b'').hexdigest()),('README.md',False,'0'*64)]:
                path=Path(temp)/'invalid.tgz';body=b'' if symlink else b'x'
                manifest=json.dumps({'scope':'LOCAL_RESEARCH_ONLY','externalPublicationAuthorized':False,'files':{name:{'bytes':len(body),'sha256':sha}}}).encode()
                with tarfile.open(path,'w:gz') as archive:
                    header=tarfile.TarInfo('RESEARCH_BUNDLE_MANIFEST.json');header.size=len(manifest);archive.addfile(header,io.BytesIO(manifest))
                    member=tarfile.TarInfo(name);member.size=len(body)
                    if symlink:member.type=tarfile.SYMTYPE;member.linkname='/outside'
                    archive.addfile(member,io.BytesIO(body))
                with self.subTest(name=name,symlink=symlink),self.assertRaises(ValueError):verify(path)


class PopulationPackagingRestrictions(unittest.TestCase):
    def test_restricted_population_assets_are_excluded_without_packaging_real_data(self):
        from package_research import private
        for name in ('are_ppp_2020.tif', 'population-count-cog.tif', 'population-density-cog.tif'):
            self.assertTrue(private(Path(name)))
        self.assertFalse(private(Path('synthetic-100m.tif')))
