"""Assemble a native Orbiter base from the shipped host and verified public stock data."""
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent
STOCK = {
    'orbiter-2024-x64': {
        'url':'https://github.com/orbitersim/orbiter/releases/download/2024/Orbiter-x64.zip',
        'sha256':'2dda8537ef3064a4ebb5bd0b1ececb922f65e43d0e5236e80619c369ef94e54c'
    },
    'orbiter-stock-data-v1': {
        'url':'https://github.com/dcajacob/orbiter-cross-platform/releases/download/production-inputs-v2/production-stock-data-v1.zip',
        'sha256':'b70a4065ceda469e4b0f35d3d8935138483873fdb8d8eb2dd6b99829f8ce0cb3'
    },
    'orbiter-2016': {
        'url':'https://cdn.orbithangar.com/orbiter/Orbiter2016.zip',
        'sha256':'bdbf747dd930ced34a3cca34b69dc7e2d9733e0b9498ee8d6224090cf008dc30'
    }
}

def routes(name, path):
    top = path.parts[0]
    if name=='orbiter-2024-x64':
        # This optional Windows model has no native module in the qualified host.
        # Venus.cfg already defines the atmosphere used by the SpaceX profile.
        if path.as_posix() == 'Config/Venus/Atmosphere.cfg':
            return
        if top in ('Config','Meshes','Textures','Textures2','Images','XRSound','Html','Script','Fonts'):
            yield Path('resources')/path
        if path.as_posix() in ('Config/Earth/Data/Vsop87B.dat','Config/Moon/Data/ELP82.dat'):
            yield Path('celestial-data')/path
    elif name=='orbiter-stock-data-v1':
        if top in ('GravityModels','Kernels'):
            yield Path('celestial-data')/path
        if top in ('Textures','Textures2','Fonts'):
            yield Path('resources')/path
    elif name=='orbiter-2016':
        if len(path.parts)==4 and top=='Textures' and path.parts[1] in ('Earth','Moon','Mars') and path.parts[2]=='Archive' and path.suffix=='.tree':
            yield Path('planet-archives')/path
        if path.as_posix()=='Doc/Orbiter.pdf':
            yield Path('notices')/name/path
    if path.as_posix().lower() in ('license','readme.txt') or top.lower()=='licenses':
        yield Path('notices')/name/path

def assemble(directory, cache, acquire, digest):
    base = directory/'profile'
    for name, item in STOCK.items():
        archive = acquire(name,item,cache)
        print(f'Installing stock files from {name}',flush=True)
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                path = PurePosixPath(entry.filename.replace(chr(92),'/'))
                if path.is_absolute() or '..' in path.parts:
                    raise ValueError(f'Unsafe path in {name}: {path}')
                if entry.is_dir() or path.suffix.lower() in ('.dll','.exe','.so'):
                    continue
                for dest in routes(name,path):
                    target=base/dest
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(entry) as src,target.open('wb') as out:
                        shutil.copyfileobj(src,out,1024*1024)
    kit=ROOT/'bootstrap/ubuntu-26.04-x86_64.tar.xz'
    expected=(ROOT/'bootstrap/host.sha256').read_text().split()[0]
    if digest(kit)!=expected:
        raise ValueError('The bundled native host/SDK checksum differs from the release')
    with tarfile.open(kit,'r:xz') as tar:
        for member in tar:
            if not member.isfile() or PurePosixPath(member.name).parts[0] not in ('sdk','profile'):
                raise ValueError(f'Unexpected host kit member {member.name}')
            tar.extract(member,directory,filter='data')
    # The stock-data release includes Roboto. Select it for Orbiter's manuscript UI.
    with (base/'Orbiter.cfg').open('a') as config:
        config.write('\nImGui_ManuscriptFontFile = Fonts/Roboto-Medium.ttf\n')
    (base/'user/Scenarios').mkdir(parents=True,exist_ok=True)
    return base, directory/'sdk',base/'engine'
