#!/usr/bin/env python3
"""Install OpenGL Orbiter and four SpaceX add-ons on Ubuntu 26.04 x86-64."""
import argparse
import hashlib
import json
import os
import re
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from host import integrate
import fresh

ROOT = Path(__file__).resolve().parent
VEHICLES = ('falcon9', 'falcon-heavy', 'starship', 'crew-dragon')

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def acquire(name, entry, cache):
    archive = cache / (name + '.zip')
    print(f"Verifying {archive.name}" if archive.exists() else f"Downloading {entry['url']}", flush=True)
    if not archive.exists():
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as stream:
            tmp = Path(stream.name)
        try:
            request = urllib.request.Request(entry['url'], headers={'User-Agent':'Orbiter-SpaceX-Installer/2026.11.27'})
            with urllib.request.urlopen(request, timeout=120) as response, tmp.open('wb') as out:
                shutil.copyfileobj(response, out)
            if digest(tmp) != entry['sha256']:
                raise ValueError(f'{name}: upstream download differs from the qualified archive')
            tmp.replace(archive)
        finally:
            tmp.unlink(missing_ok=True)
    if digest(archive) != entry['sha256']:
        raise ValueError(f'{archive}: wrong SHA-256; supply the pinned author archive')
    return archive

def prepare(name, archive, destination):
    tree = destination/name
    shutil.copytree(ROOT/'ports'/name, tree)
    specs = json.loads((tree/'files.json').read_text())
    with zipfile.ZipFile(archive) as z:
        for path, spec in specs.items():
            raw = z.read(spec['member'])
            if 'edits' in spec:
                lines = raw.replace(b'\r\n', b'\n').split(b'\n')
                for start, end, insert in reversed(spec['edits']):
                    lines[start:end] = [line.encode('latin1') for line in insert]
                exceptions = set(spec['exceptions'])
                raw = b''.join(line + (b'\r\n' if spec['crlf'] != (i in exceptions) else b'\n')
                               for i,line in enumerate(lines[:-1])) + lines[-1]
            if hashlib.sha256(raw).hexdigest() != spec['sha256']:
                raise ValueError(f'{name}: failed to reconstruct {path}')
            output = tree/path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(raw)
    return tree

def relocate(engine):
    for path in engine.rglob('*'):
        if not path.is_file():
            continue
        with path.open('rb') as stream:
            if stream.read(4) != b'\x7fELF':
                continue
        dynamic = subprocess.check_output(['readelf','-d',path], text=True)
        entries = re.findall(r'\((?:RPATH|RUNPATH)\).*?\[(.*?)\]',dynamic)
        for entry in entries:
            if not any(p.startswith('/') for p in entry.split(':')):
                continue
            # Keep relative package routes, replacing build-machine paths with the shipped libraries.
            relative = os.path.relpath(engine, path.parent)
            base = '$ORIGIN' if relative == '.' else '$ORIGIN/' + relative
            routes = [p for p in entry.split(':') if p.startswith('$ORIGIN')]
            routes.extend([base, base+'/native-lua'])
            subprocess.run(['patchelf','--set-rpath',':'.join(dict.fromkeys(routes)),path],check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    path_arg = lambda s: Path(s).expanduser().resolve()
    parser.add_argument('--output', type=path_arg, default=Path.home()/'Games/Orbiter-SpaceX')
    parser.add_argument('--cache', type=path_arg, default=Path.home()/'.cache/orbiter-spacex/downloads')
    parser.add_argument('--work', type=path_arg, default=Path.home()/'.cache/orbiter-spacex/work')
    for name in ('base','orbiter-source','engine-build'):
        parser.add_argument('--'+name,type=path_arg,help='Optional existing-host mode; supply all three paths together')
    parser.add_argument('--renderer-module',type=path_arg,help='Optional existing-host source-build integration (HOST.md)')
    parser.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    if args.jobs < 1 or args.output.exists():
        parser.error('Choose a new output directory and a positive job count')
    supplied=[args.base,args.orbiter_source,args.engine_build]
    if any(supplied):
        if not all(supplied): parser.error('--base, --orbiter-source and --engine-build must be supplied together')
        install_profile(args,parser)
        return
    if args.renderer_module: parser.error('--renderer-module requires an existing host and engine build')
    if platform.machine()!='x86_64' or sys.platform!='linux':
        parser.error('The packaged host targets Ubuntu 26.04 x86-64')
    for d in [args.work,args.cache]: d.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='native-orbiter-',dir=args.work) as tmp:
        args.base,args.orbiter_source,args.engine_build=fresh.assemble(Path(tmp),args.cache,acquire,digest)
        install_profile(args,parser,prepared=True)

def install_profile(args,parser,prepared=False):
    if args.output.exists() or args.output.is_relative_to(args.base):
        parser.error('--output must be a new directory outside --base')
    if any(p.is_relative_to(args.base) for p in [args.work,args.cache]):
        parser.error('Choose scratch and cache directories outside --base')
    if args.jobs<1:
        parser.error('--jobs must be positive')
    profile=json.loads((args.base/'orbiter-profile.json').read_text())
    for key, val in [('assets','resources'),('planets','planet-archives'),('modules','engine/NativeModules'),
                     ('executable','engine/run-orbiter'),('config','Orbiter.cfg'),('saves','user/Scenarios')]:
        if profile.get(key)!=val:
            parser.error(f'Expected a relocatable native launcher profile with {key}={val}')
    if (args.base/'engine/native-sdk/OrbiterNativeBuild.h').read_bytes() != (args.engine_build/'native-sdk/OrbiterNativeBuild.h').read_bytes():
        parser.error('The SDK and base runtime have different native build identities')
    for file in ('resources/Config/Earth.cfg','resources/Config/Sol.cfg','resources/XRSound/XRSound.cfg','engine/NativeModules/Graphics/OGLClient.so','engine/NativeModules/Plugin/XRSound.so'):
        if not (args.base/file).is_file():
            parser.error(f'Base profile is missing {file}')
    integrate.verify_inputs(args)
    for d in [args.work,args.cache,args.output.parent]:
        d.mkdir(parents=True,exist_ok=True)
    archives=json.loads((ROOT/'data/archives.json').read_text())
    inputs={key:acquire(key,val,args.cache) for key,val in archives.items()}
    with tempfile.TemporaryDirectory(dir=args.work, prefix='spacex-build-') as build, tempfile.TemporaryDirectory(dir=args.output.parent,prefix='.spacex-install-') as install:
        work=Path(build)
        pkg=Path(install)/'runtime'
        if prepared:
            # The fresh profile is private staging. Move it into place on the same
            # filesystem to avoid a second full copy of the planetary archives.
            shutil.move(args.base, pkg)
            args.engine_build = pkg/'engine'
        else:
            shutil.copytree(args.base,pkg,ignore=lambda folder,files: {'user','verification'} if Path(folder)==args.base else set())
        (pkg/'user/Scenarios').mkdir(parents=True,exist_ok=True)
        replay_folder = 'SpaceX Flight Replays'
        shutil.copytree(ROOT/'data'/replay_folder, pkg/profile['saves']/replay_folder)
        integrate.install(args,pkg,work)
        for name in VEHICLES:
            tree=prepare(name,inputs[name],work)
            obj=work/(name+'-build')
            subprocess.run(['cmake','-S',tree,'-B',obj,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
                            '-DORBITER_NATIVE_SOURCE_DIR='+str(args.orbiter_source),
                            '-DORBITER_NATIVE_BUILD_DIR='+str(args.engine_build)],check=True)
            subprocess.run(['cmake','--build',obj,'--parallel',str(args.jobs)],check=True)
            subprocess.run(['cmake','--install',obj,'--prefix',pkg/'engine'],check=True)
            subprocess.run([sys.executable, tree/'native/install_assets.py','--archive',inputs[name],'--assets',pkg/'resources'],check=True)
        # Orbiter reads loose planetary tiles through the profile's planet root.
        # Both Falcon author ZIPs contain the same twelve Surf and Elev_mod tiles.
        with zipfile.ZipFile(inputs['falcon9']) as falcon:
            for member in falcon.infolist():
                rel=Path(member.filename.replace(chr(92), '/'))
                if member.is_dir() or rel.parts[:3] not in (('Textures','Earth','Surf'),('Textures','Earth','Elev_mod')):
                    continue
                if '..' in rel.parts:
                    raise ValueError(f'Invalid planetary tile path {rel}')
                target=pkg/'planet-archives'/rel
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(pkg/'resources'/rel, target)
        for name in ('cape','boca'):
            subprocess.run([sys.executable,ROOT/'host/install_launch_site.py','--archive',inputs[name],'--assets',pkg/'resources','--planets',pkg/'planet-archives'],check=True)
        cfg=pkg/'Orbiter.cfg'
        text=cfg.read_text()
        block=re.search(r'(?ms)^ACTIVE_MODULES[ \t]*\n(.*?)^END_MODULES',text)
        if block is None:
            text+='\nACTIVE_MODULES\n  CrewDragonMFD\nEND_MODULES\n'
        elif 'CrewDragonMFD' not in block[1].split():
            text=text[:block.start(1)]+'  CrewDragonMFD\n'+text[block.start(1):]
        cfg.write_text(text)
        sound=pkg/'resources/XRSound/XRSound.cfg'
        text,count=re.subn(r'(?im)^[ \t]*MasterVolume[ \t]*=.*$', 'MasterVolume = 0.05',sound.read_text())
        if count!=1: raise ValueError('Expected one XRSound MasterVolume setting')
        sound.write_text(text)
        relocate(pkg/'engine')
        if args.output.exists():
            raise FileExistsError(args.output)
        pkg.rename(args.output)
    print('Start the installed profile with',args.output/'launch-orbiter')

if __name__=='__main__':
    main()
