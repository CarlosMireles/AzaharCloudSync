"""Start the packaged application without OAuth, emulator or user save files."""
import os,sys,subprocess,tempfile
from pathlib import Path
if sys.platform=='win32':binary=Path('dist/AzaharCloudSync/AzaharCloudSync.exe')
else:binary=Path('dist/AzaharCloudSync.app/Contents/MacOS/AzaharCloudSync')
assert binary.is_file(),binary
with tempfile.TemporaryDirectory(prefix='acs-smoke-') as tmp:
 env=os.environ.copy();env['ACS_DATA_DIR']=tmp;env['QT_QPA_PLATFORM']='offscreen'
 result=subprocess.run([str(binary.resolve()),'--self-test'],env=env,timeout=60)
 assert result.returncode==0,f'Native smoke test failed: {result.returncode}'
print('Packaged native application starts successfully')
