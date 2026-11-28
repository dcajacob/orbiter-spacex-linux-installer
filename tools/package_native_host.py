"""Maintainer tool: export only the Orbiter host, support files and SDK used by the four ports."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tarfile

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('profile','source','engine','builds','output'):
        ap.add_argument('--'+key, type=Path, required=True)
    args = ap.parse_args()
    profile, source, engine = (p.resolve() for p in (args.profile,args.source,args.engine))
    files = {}
    def add(name, path):
        assert path.is_file(), path
        files[str(name)] = path
    def tree(path, dest, pattern='*'):
        for f in path.rglob(pattern):
            if f.is_file():
                add(Path(dest)/f.relative_to(path), f)
    for n in ('Keymap.cfg','Orbiter.cfg','orbiter-profile.json','launch-orbiter'):
        add('profile/'+n, profile/n)
    for n in ('orbiter-launchpad','run-orbiter','orbiter-production','liborbiter_native_atlantis.so',
              'liborbiter_production_boundary.so','liborbiter_production_vessels.so','native-sdk/OrbiterNativeBuild.h',
              'native-lua/liblua.so','NativeModules/Graphics/OGLClient.so','NativeModules/Plugin/XRSound.so',
              'NativeModules/Plugin/LuaInterpreter.so','NativeModules/Plugin/LuaInline.so','NativeModules/Plugin/LuaMFD.so'):
        add('profile/engine/'+n, profile/'engine'/n)
    for d in ['Celbody','Graphics/Licenses','Licenses']:
        tree(profile/'engine/NativeModules'/d,'profile/engine/NativeModules/'+d)
    tree(profile/'resources/Modules/OGLClient','profile/resources/Modules/OGLClient')
    # The modern SPICE module requires its own planet definitions, including its Sol system.
    tree(source/'Src/Celbody/SPICE/Config','profile/resources/Config','*.cfg')
    # Derive the minimal SDK from the C++ compiler's inputs in all four qualified builds.
    for name in ('crew-dragon','falcon9','falcon-heavy','starship'):
        listing=subprocess.check_output(['ninja','-C',args.builds/name,'-t','deps'],text=True)
        for line in listing.splitlines():
            if not line.startswith('    /'):
                continue
            h=Path(line.strip())
            if h.suffix not in ('.h','.hpp','.inl'):
                continue
            if h.is_relative_to(source):
                add(Path('sdk')/h.relative_to(source),h)
            elif h.is_relative_to(engine/'_deps/native_imgui-src'):
                add(Path('profile/engine')/h.relative_to(engine),h)
    notices={
        'Orbiter-LICENSE':source/'LICENSE','XRSound-LICENSE':source/'Sound/XRSound/LICENSE',
        'lua.h':engine/'_deps/original_lua_source-src/lua.h',
        'CSPICE-notice.h':source/'Src/Celbody/SPICE/cspice/linux_x64/include/SpiceUsr.h',
    }
    for n,p in notices.items():
        add('profile/notices/'+n,p)
    add('profile/notices/NOTICE.md', Path(__file__).resolve().parents[1]/'bootstrap/NOTICE.md')
    with tarfile.open(args.output,'w:xz') as tar:
        for name,path in sorted(files.items()):
            item=tar.gettarinfo(str(path),arcname=name)
            item.uid=item.gid=item.mtime=0
            item.uname=item.gname=''
            item.mode=0o755 if name in ('profile/launch-orbiter','profile/engine/run-orbiter','profile/engine/orbiter-launchpad','profile/engine/orbiter-production') else 0o644
            with path.open('rb') as f:
                tar.addfile(item,f)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest(),args.output)

if __name__=='__main__':
    main()
