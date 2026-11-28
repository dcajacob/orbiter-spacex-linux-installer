#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the native XRSound client bridge without modifying the existing SDK."""
import argparse,shlex,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--engine',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.source=a.source.resolve();a.engine=a.engine.resolve();a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
source=a.source/'Sound/XRSound/src';copy=a.output/'Sound/XRSound/src';copy.mkdir(parents=True,exist_ok=True)
shutil.copy2(source/'NativeXRSound.cpp',copy/'NativeXRSound.cpp')
with (Path(__file__).with_name('host')/'orbiter-xrsound-client.patch').open() as patch:
 subprocess.run(['patch','--batch','--forward','-p1'],cwd=a.output,stdin=patch,check=True)
targets=subprocess.check_output(['ninja','-t','targets','all'],cwd=a.engine,text=True)
objects=[line.split(': ',1)[0] for line in targets.splitlines() if line.startswith('CMakeFiles/native_xrsound.dir/') and line.split(': ',1)[0].endswith('/NativeXRSound.cpp.o')]
if len(objects)!=1: raise ValueError('Expected a configured native_xrsound target in the engine build')
obj=objects[0]
commands=subprocess.check_output(['ninja','-t','commands',obj],cwd=a.engine,text=True).splitlines()
cmd=shlex.split(commands[-1]);cmd[cmd.index('-o')+1]=str(a.output/'NativeXRSound.o');cmd[-1]=str(copy/'NativeXRSound.cpp');cmd+=['-I'+str(source)]
if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(a.output/'NativeXRSound.d')
subprocess.run(cmd,cwd=a.engine,check=True)
link=subprocess.check_output(['ninja','-t','commands','native_xrsound'],cwd=a.engine,text=True).splitlines()[-1].removeprefix(': && ').removesuffix(' && :')
cmd=[str(a.output/'NativeXRSound.o') if x==obj else x for x in shlex.split(link)]
cmd[cmd.index('-o')+1]=str(a.output/'XRSound.so');subprocess.run(cmd,cwd=a.engine,check=True)
print('Native sound client bridge:',a.output/'XRSound.so')
