"""Deterministic local research source bundle; excludes private environments and runtime data."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import tarfile

ROOT=Path(__file__).resolve().parents[1]
TOP={'AGENTS.md','CLAUDE.md','README.md','SESSION_STATE.md','START_CODEX.md','compose.yaml','Makefile','.dockerignore','.env.example','.gitignore','LICENSE','NOTICE'}
TREES={'apps','services','packages','infrastructure','compose','scripts','tests','docs','prototype','.github'}
SKIP={'node_modules','dist','target','test-results','playwright-report','__pycache__','.pytest_cache','.git','.artifacts','.aws','.ssh'}
MANIFEST='RESEARCH_BUNDLE_MANIFEST.json'
MAX_TOTAL=256*1024*1024

class BoundedArchiveReader:
    def __init__(self,source):self.source=source;self.total=0
    def read(self,size):
        raw=self.source.read(min(size,65536));self.total+=len(raw)
        if self.total>MAX_TOTAL+32*1024*1024:raise ValueError('Decompressed archive including headers exceeds limit')
        return raw

def private(path):
    # Population assets have unresolved product-specific redistribution applicability.
    restricted_population = path.name.lower() in {'are_ppp_2020.tif', 'population-count-cog.tif', 'population-density-cog.tif', 'population-count.tif', 'population-density.tif'}
    return restricted_population or any(p.startswith('.env') and p!='.env.example' for p in path.parts) or path.name in {'.npmrc','.netrc','.pypirc','.DS_Store','trace.zip'} or path.name.endswith('-trace.zip') or path.suffix.lower() in {'.pem','.key','.p12','.pfx','.keystore'}

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda:source.read(65536),b''):h.update(chunk)
    return h.hexdigest()

def source_files(root):
    paths=[root/name for name in TOP if (root/name).is_file()]
    for name in sorted(TREES):
        base=root/name
        if base.is_symlink():raise ValueError('Source tree symlinks are not permitted')
        if not base.exists():continue
        for directory,dirs,files in os.walk(base,followlinks=False):
            dirs[:]=[d for d in dirs if d not in SKIP and not d.startswith('.env')]
            if any((Path(directory)/d).is_symlink() for d in dirs):raise ValueError('Source directory symlinks are not permitted')
            paths.extend(Path(directory)/f for f in files if not private(Path(f)))
    for path in paths:
        if path.is_symlink():raise ValueError('Source file symlinks are not permitted')
    return sorted(paths,key=lambda p:p.relative_to(root).as_posix())

def build(root,output):
    baseline=root/'.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz'
    if output.resolve()==baseline.resolve() and output.exists():
        raise ValueError('Protected THERMA2.0baseline already exists; use a separate explicitly versioned GIS output after acceptance')
    paths=source_files(root);entries={p.relative_to(root).as_posix():{'sha256':digest(p),'bytes':p.stat().st_size} for p in paths}
    if sum(x['bytes'] for x in entries.values())>MAX_TOTAL:raise ValueError('Source bundle exceeds256MiB')
    state=json.loads((root/'docs/TASK_STATUS.json').read_text()) if (root/'docs/TASK_STATUS.json').exists() else {}
    manifest={'schemaVersion':'1.0.0','scope':'LOCAL_RESEARCH_ONLY','externalPublicationAuthorized':False,
        'scientificGates':state.get('gates',[]),'limitations':['Scientific comparability/review remain unapproved; independent validation NOT_PERFORMED',
        'No datasets, private environment or Docker volumes included; actual missing scientific inputs remain unavailable'], 'files':entries}
    raw=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('wb') as stream,gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0) as zipped,tarfile.open(fileobj=zipped,mode='w|',format=tarfile.PAX_FORMAT) as archive:
        def add(name,size,source,mode):
            info=tarfile.TarInfo(name);info.size=size;info.mode=mode;info.mtime=0;info.uid=info.gid=0;info.uname=info.gname='';archive.addfile(info,source)
        add(MANIFEST,len(raw),io.BytesIO(raw),0o644)
        for path in paths:
            name=path.relative_to(root).as_posix()
            with path.open('rb') as source:add(name,entries[name]['bytes'],source,0o755 if path.stat().st_mode&0o111 else 0o644)
    verify(output)
    return {'path':str(output),'sha256':digest(output),'sourceFiles':len(entries),'scope':'LOCAL_RESEARCH_ONLY'}

def verify(path):
    seen=set();total=0
    with gzip.open(path,'rb') as zipped,tarfile.open(fileobj=BoundedArchiveReader(zipped),mode='r|') as archive:
        members=iter(archive)
        try:first=next(members)
        except StopIteration:raise ValueError('Research manifest missing')
        if first.name!=MANIFEST or not first.isfile() or not 0<first.size<=5_000_000:raise ValueError('Bounded research manifest must be first')
        manifest=json.loads(archive.extractfile(first).read())
        if manifest.get('scope')!='LOCAL_RESEARCH_ONLY' or manifest.get('externalPublicationAuthorized') is not False:raise ValueError('Research restrictions missing')
        expected=manifest['files']
        if len(expected)>50000:raise ValueError('Too many source members')
        for member in members:
            name=PurePosixPath(member.name)
            if name.is_absolute() or name.as_posix()!=member.name or '..' in name.parts or not member.isfile() or private(name) or any(p in SKIP for p in name.parts) or member.name in seen or member.name not in expected or (member.name not in TOP and name.parts[0] not in TREES):
                raise ValueError('Unsafe or unexpected source member')
            seen.add(member.name);total+=member.size
            if member.size<0 or total>MAX_TOTAL or member.size!=expected[member.name]['bytes']:raise ValueError('Source size mismatch or excessive bundle')
            h=hashlib.sha256()
            with archive.extractfile(member) as source:
                for chunk in iter(lambda:source.read(65536),b''):h.update(chunk)
            if h.hexdigest()!=expected[member.name]['sha256']:raise ValueError('Source checksum mismatch')
        if seen!=set(expected):raise ValueError('Missing source members')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz');p.add_argument('--verify',type=Path);args=p.parse_args()
    if args.verify:result={'verified':True,'files':len(verify(args.verify)['files']),'sha256':digest(args.verify)}
    else:result=build(ROOT,args.output)
    print(json.dumps(result,sort_keys=True))
