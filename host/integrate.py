"""Stage the SpaceX host integration built from the published Orbiter sources."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def verify_inputs(args):
    if args.renderer_module is None:
        approved = json.loads((HERE/'qualified-host.json').read_text())
        for name, hashes in approved.items():
            with (args.base/name).open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest() not in hashes:
                    raise ValueError(f'{name} differs from the qualified host. Follow HOST.md and use --renderer-module with your own matching build.')
    else:
        if not args.renderer_module.is_file():
            raise FileNotFoundError(args.renderer_module)
        for name, expected in json.loads((HERE/'source-files.json').read_text()).items():
            with (args.orbiter_source/name).open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest() != expected:
                    raise ValueError(f'Prepare the matching Orbiter sources as described in HOST.md: {name}')

def install(args, pkg, work):
    if args.renderer_module is None:
        return
    engine = pkg/'engine'
    for script, product, dest in [
        ('build_development_host.py','orbiter-production-spacex','orbiter-production'),
        ('build_sound_bridge.py','XRSound.so','NativeModules/Plugin/XRSound.so')]:
        out=work/script.removesuffix('.py')
        subprocess.run([sys.executable,HERE/script,'--source',args.orbiter_source,'--engine',args.engine_build,'--output',out],check=True)
        shutil.copy2(out/product,engine/dest)
    for lib in ('liborbiter_production_boundary.so','liborbiter_production_vessels.so'):
        shutil.copy2(args.engine_build/lib, engine/lib)
    shutil.copy2(args.renderer_module,engine/'NativeModules/Graphics/OGLClient.so')
    for name in ('Mesh.vs','Mesh.fs'):
        shutil.copy2(args.orbiter_source/'OVP/OGLClient/shaders'/name,pkg/'resources/Modules/OGLClient'/name)

