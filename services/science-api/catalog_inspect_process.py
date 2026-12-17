"""Run native decoders in a bounded child process without service credentials."""
import json
import os
from pathlib import Path
import resource
import sys
import tempfile

if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(20,20))
    resource.setrlimit(resource.RLIMIT_FSIZE,(80*1024*1024,80*1024*1024))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    os.environ['GDAL_NUM_THREADS']='1'
    os.environ['OPENBLAS_NUM_THREADS']='1'
    os.environ['GDAL_HTTP_TIMEOUT']='2'
    os.environ['PROJ_NETWORK']='OFF'
    from catalog_validation import InputRejected, inspect_input
    path,filename,profile_path,result_path=sys.argv[1:]
    with tempfile.TemporaryDirectory(prefix='therma-expanded-') as temporary:
        try:
            result=inspect_input(path,filename,json.loads(Path(profile_path).read_text()),temporary)
        except InputRejected as error:
            result={'structuralStatus':'REJECTED','failureReason':str(error),'repairPreview':error.repair_preview}
            if len(json.dumps(result))>60000:
                result={'structuralStatus':'REJECTED','failureReason':str(error),'repairPreview':None,'repairPreviewMissingReason':'Proposed geometry exceeds the bounded preview limit'}
        except Exception:
            result={'structuralStatus':'REJECTED','failureReason':'Input could not be safely decoded'}
        Path(result_path).write_text(json.dumps(result,allow_nan=False))
