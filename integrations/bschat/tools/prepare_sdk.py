"""Derive an import-only SDK from the exact official LL 26.60.7 runtime.

Headers must come from the pristine matching tag. Nothing is installed or patched.
"""
import argparse, hashlib, json, shutil, struct, subprocess, zipfile
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--headers',type=Path,required=True,help='Pristine v26.60.7 checkout')
p.add_argument('--runtime-zip',type=Path,required=True)
p.add_argument('--target',choices=['client','server'],required=True)
p.add_argument('--lib-exe',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--reuse-headers',action='store_true',help='Verify an interrupted header copy byte-for-byte before reusing it')
a=p.parse_args()
expected='dacca851fe5f8b97e292496f702db3a73b118f39'
assert subprocess.check_output(['git','-C',str(a.headers),'rev-parse','HEAD'],text=True).strip()==expected
subprocess.run(['git','-C',str(a.headers),'diff','--exit-code','--','src','src-'+a.target],check=True,capture_output=True)
assert not a.output.exists() or a.reuse_headers,'Refusing to overwrite an SDK'
a.output.mkdir(parents=True,exist_ok=a.reuse_headers)
for base in ['src','src-'+a.target]:
    for sub in ['ll/api','mc']:
        source=a.headers/base/sub
        if source.exists():
            destination=a.output/'include'/sub
            if not a.reuse_headers:shutil.copytree(source,destination,dirs_exist_ok=True)
            else:
                for file in source.rglob('*.h'):
                    target=destination/file.relative_to(source)
                    assert target.is_file() and target.read_bytes()==file.read_bytes(),str(file)
with zipfile.ZipFile(a.runtime_zip) as z:
    data=z.read('LeviLamina/LeviLamina.dll')
    manifest=json.loads(z.read('LeviLamina/manifest.json'))
    assert manifest['version']=='26.60.7'
    # Official runtime manifests omit platform; verify the selected asset name.
    assert '-'+a.target+'-' in a.runtime_zip.name or a.runtime_zip.name=='ll-'+a.target+'-sdk.zip'
    for n in ['COPYING','COPYING.LESSER']:(a.output/n).write_bytes(z.read(n))
off=struct.unpack_from('<I',data,60)[0];opt=off+24;count=struct.unpack_from('<H',data,off+6)[0]
assert struct.unpack_from('<H',data,off+4)[0]==0x8664
sections=[]
for i in range(count):
    q=opt+240+i*40;_,va,size,raw=struct.unpack_from('<IIII',data,q+8)
    sections.append((va,size,raw,struct.unpack_from('<I',data,q+36)[0]))
def fileoff(rva):
    return next(raw+rva-va for va,size,raw,_ in sections if va<=rva<va+size)
def cstring(rva):
    q=fileoff(rva);return data[q:data.index(b'\0',q)].decode('ascii')
exp=fileoff(struct.unpack_from('<I',data,opt+112)[0]);n=struct.unpack_from('<I',data,exp+24)[0]
functions,names,ordinals=struct.unpack_from('<III',data,exp+28);exports=[]
for i in range(n):
    name=cstring(struct.unpack_from('<I',data,fileoff(names)+i*4)[0])
    ordinal=struct.unpack_from('<H',data,fileoff(ordinals)+i*2)[0]
    target=struct.unpack_from('<I',data,fileoff(functions)+ordinal*4)[0]
    executable=any(va<=target<va+size and flags&0x20000000 for va,size,_,flags in sections)
    exports.append(name+('' if executable else ' DATA'))
lib=a.output/'lib';lib.mkdir();definition=lib/'LeviLamina.def'
definition.write_text('LIBRARY LeviLamina.dll\nEXPORTS\n'+'\n'.join(exports)+'\n',encoding='ascii')
subprocess.run([str(a.lib_exe),'/nologo','/machine:x64','/def:'+str(definition),'/out:'+str(lib/'LeviLamina.lib')],check=True,capture_output=True)
meta={'tag':'v26.60.7','commit':expected,'platform':a.target,'runtime_sha256':hashlib.sha256(data).hexdigest(),'exports':n}
(a.output/'provenance.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta))
