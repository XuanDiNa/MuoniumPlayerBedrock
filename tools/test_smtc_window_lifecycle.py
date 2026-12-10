"""Compile a supplied shipped SMTC source and test its hidden window lifecycle."""
from pathlib import Path
import subprocess, sys

root=Path(__file__).resolve().parents[1]
source=Path(sys.argv[1]).resolve()
output=Path(sys.argv[2]).resolve();output.mkdir(parents=True,exist_ok=True)
windows=Path('C:/Windows')
compiler=windows/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
refs=[windows/'System32/WinMetadata'/name for name in
      ['Windows.Foundation.winmd','Windows.Media.winmd','Windows.Storage.winmd']]
for name in ['System.Runtime','System.Runtime.InteropServices.WindowsRuntime']:
    refs.append(next((windows/'Microsoft.NET/assembly/GAC_MSIL'/name).glob('*/'+name+'.dll')))
helper=output/'MuoniumSmtcWatcher.exe'
subprocess.run([str(compiler),'-nologo','-target:exe','-platform:anycpu','-out:'+str(helper),
                *['-r:'+str(p) for p in refs],str(source)],check=True)
fixture=output/'SmtcWindowLifecycle.exe'
subprocess.run([str(compiler),'-nologo','-target:exe','-out:'+str(fixture),str(root/'tests/SmtcWindowLifecycle.cs')],check=True)
subprocess.run([str(fixture),str(helper)],check=True,timeout=20)
