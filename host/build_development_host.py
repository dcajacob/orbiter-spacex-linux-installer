#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build an opt-in SpaceX development frontend against an existing native engine."""
import argparse,shlex,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--engine',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.source=a.source.resolve();a.engine=a.engine.resolve();a.output=a.output.resolve()
production=a.source/'Src/Orbiter/Production';native=Path(__file__).resolve().parent
copy=a.output/'Src/Orbiter/Production';copy.mkdir(parents=True,exist_ok=True)
shutil.copy2(production/'NativeApplication.cpp',copy/'NativeApplication.cpp')
shutil.copy2(native/'host/SpaceXAdmission.inc',copy/'SpaceXAdmission.inc')
with (native/'host/orbiter-spacex-development.patch').open() as patch:
 subprocess.run(['patch','--batch','--forward','-p1'],cwd=a.output,stdin=patch,check=True)
obj='CMakeFiles/orbiter-production.dir/NativeApplication.cpp.o'
commands=subprocess.check_output(['ninja','-t','commands',obj],cwd=a.engine,text=True).splitlines()
cmd=shlex.split(commands[-1]);cmd[cmd.index('-o')+1]=str(a.output/'NativeApplication.o');cmd[-1]=str(copy/'NativeApplication.cpp')
cmd+=['-DORBITER_SPACEX_DIAGNOSTIC','-I'+str(production),'-I'+str(copy)]
if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(a.output/'NativeApplication.d')
subprocess.run(cmd,cwd=a.engine,check=True)
link=subprocess.check_output(['ninja','-t','commands','orbiter-production'],cwd=a.engine,text=True).splitlines()[-1]
link=link.removeprefix(': && ').removesuffix(' && :');cmd=shlex.split(link)
cmd=[str(a.output/'NativeApplication.o') if value==obj else value for value in cmd]
cmd[cmd.index('-o')+1]=str(a.output/'orbiter-production-spacex')
subprocess.run(cmd,cwd=a.engine,check=True)
print('Development frontend:',a.output/'orbiter-production-spacex')
