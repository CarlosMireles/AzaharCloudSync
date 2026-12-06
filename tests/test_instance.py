from pathlib import Path
import pytest
from PySide6.QtCore import QLockFile
from app import acquire_instance
from core import SyncError

@pytest.mark.parametrize('legacy',[b'',b'0'])
def test_legacy_lock_does_not_block_qt_instance(tmp_path,legacy):
 p=tmp_path/'app.lock';p.write_bytes(legacy)
 lock=acquire_instance(tmp_path)
 try:
  assert (tmp_path/'instance-v2.lock').exists()
  assert p.read_bytes()==legacy
 finally:lock.unlock()
 assert not (tmp_path/'instance-v2.lock').exists()

def test_live_instance_is_still_protected(tmp_path):
 first=acquire_instance(tmp_path)
 try:
  with pytest.raises(SyncError,match='ya está abierto'):acquire_instance(tmp_path)
 finally:first.unlock()
 second=acquire_instance(tmp_path);second.unlock()

def test_permission_failure_is_not_reported_as_an_open_instance(tmp_path):
 class NoPermission:
  def __init__(self,path):pass
  def setStaleLockTime(self,value):pass
  def tryLock(self,timeout):return False
  def error(self):return QLockFile.PermissionError
 with pytest.raises(SyncError,match='No hay permisos'):acquire_instance(tmp_path,NoPermission)

def test_invalid_lock_is_not_reported_as_an_open_instance(tmp_path):
 class Invalid:
  def __init__(self,path):pass
  def setStaleLockTime(self,value):pass
  def tryLock(self,timeout):return False
  def error(self):return QLockFile.LockFailedError
  def getLockInfo(self):return 0,'',''
 with pytest.raises(SyncError,match='No se ha podido validar'):acquire_instance(tmp_path,Invalid)

def test_process_start_with_legacy_lock_releases_its_own_lock(tmp_path):
 import os,subprocess,sys
 app_path=Path(__file__).resolve().parents[1]/'app.py'
 old=tmp_path/'app.lock';old.write_bytes(b'')
 env=os.environ.copy();env['ACS_DATA_DIR']=str(tmp_path);env['QT_QPA_PLATFORM']='offscreen'
 result=subprocess.run([sys.executable,str(app_path),'--self-test'],env=env,capture_output=True,timeout=30)
 assert result.returncode==0,result.stderr.decode(errors='replace')
 assert old.read_bytes()==b''
 assert not (tmp_path/'instance-v2.lock').exists()
