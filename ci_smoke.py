"""Start the packaged application without OAuth, emulator or user save files."""
import os,sys,subprocess,tempfile
from pathlib import Path
if sys.platform=='win32':binary=Path('dist/AzaharCloudSync/AzaharCloudSync.exe')
else:binary=Path('dist/AzaharCloudSync.app/Contents/MacOS/AzaharCloudSync')
assert binary.is_file(),binary
with tempfile.TemporaryDirectory(prefix='acs-smoke-') as tmp:
 # Simulate the zero-byte legacy v0.3 lock that caused false already-open errors.
 Path(tmp,'app.lock').write_bytes(b'')
 env=os.environ.copy();env['ACS_DATA_DIR']=tmp;env['QT_QPA_PLATFORM']='offscreen'
 result=subprocess.run([str(binary.resolve()),'--self-test'],env=env,timeout=60)
 assert result.returncode==0,f'Native smoke test failed: {result.returncode}'
 assert Path(tmp,'app.lock').read_bytes()==b'', 'Legacy lock must remain untouched'
 assert not Path(tmp,'instance-v2.lock').exists(), 'Qt lock must be released on clean exit'
print('Packaged native application starts successfully')
