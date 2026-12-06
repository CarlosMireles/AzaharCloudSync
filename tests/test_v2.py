import io,json,struct,zipfile,stat,sys,os
from pathlib import Path
import pytest
from core import Store,SyncError,read_snapshot,write_snapshot
from games import title_id,find_save,new_save
from emulator import asset_for,extract_release
from library import valid_id

TID='0004000000123400'
def rom(path,container=False):
 h=bytearray(0x200);h[0x100:0x104]=b'NCCH';struct.pack_into('<Q',h,0x118,int(TID,16))
 if container:
  top=bytearray(0x200);top[0x100:0x104]=b'NCSD';struct.pack_into('<I',top,0x120,1);h=top+h
 path.write_bytes(h);return path
@pytest.mark.parametrize('container',[False,True])
def test_title_id_is_read_from_binary_not_name(tmp_path,container):
 assert title_id(rom(tmp_path/'Wrong-Game-Name.cci',container))==TID

def test_refuses_title_id_for_bad_or_dlc_file(tmp_path):
 p=tmp_path/'game.cci';p.write_bytes(b'bad')
 with pytest.raises(SyncError):title_id(p)
 rom(p);h=bytearray(p.read_bytes());struct.pack_into('<Q',h,0x118,0x0004000e00123400);p.write_bytes(h)
 with pytest.raises(SyncError):title_id(p)

def test_save_detection_and_ambiguity(tmp_path):
 d=new_save(tmp_path,TID);assert find_save(tmp_path,TID)==d
 other=tmp_path/'sdmc/Nintendo 3DS'/('a'*32)/('b'*32)/'title'/TID[:8]/TID[8:]/'data/00000001';other.mkdir(parents=True)
 with pytest.raises(SyncError):find_save(tmp_path,TID)

def test_nonzero_console_identity_never_guessed(tmp_path):
 (tmp_path/'sdmc/Nintendo 3DS'/('a'*32)).mkdir(parents=True)
 with pytest.raises(SyncError):new_save(tmp_path,TID)

def test_asset_selection_rejects_installer_and_prerelease_name():
 data={'tag_name':'1.2','assets':[{'name':'azahar-windows-mxe-1.2-installer.exe'},{'name':'azahar-windows-mxe-1.2.zip'},{'name':'azahar-macos-universal-1.2.zip'}]}
 assert asset_for(data,'win32','AMD64')['name'].endswith('mxe-1.2.zip')
 assert 'universal' in asset_for(data,'darwin','arm64')['name']
 with pytest.raises(SyncError):asset_for(data,'win32','arm64')

@pytest.mark.parametrize('name',['../outside','/absolute','C:/bad','folder\\bad'])
def test_release_zip_traversal_is_rejected(tmp_path,name):
 archive=tmp_path/'a.zip'
 with zipfile.ZipFile(archive,'w') as z:z.writestr(name,b'x')
 # ZipInfo normalizes backslashes on Windows while writing. Patch raw ZIP names
 # so all operating systems exercise an actual malicious backslash entry.
 archive.write_bytes(archive.read_bytes().replace(name.replace('\\','/').encode(),name.encode()))
 with pytest.raises(SyncError):extract_release(archive,tmp_path/'dest')
 assert not (tmp_path/'outside').exists()

def test_external_symlink_in_release_is_rejected(tmp_path):
 archive=tmp_path/'a.zip';i=zipfile.ZipInfo('link');i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16
 with zipfile.ZipFile(archive,'w') as z:z.writestr(i,'../../secret')
 with pytest.raises(SyncError):extract_release(archive,tmp_path/'dest')

def test_snapshot_validation_blocks_portability_collisions(tmp_path):
 info=write_snapshot(tmp_path,{'CON':b'unsafe'},[])
 with pytest.raises(SyncError):read_snapshot(tmp_path/(info['id']+'.zip'))

@pytest.mark.parametrize('value',['../../data','bad/id','',None,'a\\b'])
def test_drive_identifiers_are_not_filesystem_paths(value):
 with pytest.raises(SyncError):valid_id(value)

def test_restore_retains_previous_local_progress(tmp_path):
 save=tmp_path/'save';save.mkdir();(save/'ina3O_save.dat').write_bytes(b'old')
 store=Store(save,tmp_path/'cloud',tmp_path/'local');store.install({'ina3O_save.dat':b'new'})
 copies=list((tmp_path/'local/backups').glob('*.zip'));assert len(copies)==1
 assert read_snapshot(copies[0])[1]['ina3O_save.dat']==b'old'
 assert (save/'ina3O_save.dat').read_bytes()==b'new'

def test_mac_launcher_waits_and_sanitizes_qt_environment(tmp_path,monkeypatch):
 import emulator,psutil
 monkeypatch.setattr(emulator.sys,'platform','darwin');monkeypatch.setattr(emulator,'ensure_closed',lambda:None)
 app=tmp_path/'Azahar.app';app.mkdir();game=rom(tmp_path/'game.cci');calls=[]
 monkeypatch.setenv('QT_PLUGIN_PATH','wrong-plugins');monkeypatch.setenv('LD_LIBRARY_PATH','wrong-libraries');monkeypatch.setenv('LD_LIBRARY_PATH_ORIG','original')
 monkeypatch.setattr(psutil,'Popen',lambda args,**kw:calls.append((args,kw)) or object())
 emulator.start(app,game,tmp_path/'logs/session.log');args,kw=calls[0]
 assert args[:4]==['/usr/bin/open','-W','-n','-a']
 assert 'QT_PLUGIN_PATH' not in kw['env'];assert kw['env']['LD_LIBRARY_PATH']=='original';assert kw.get('shell') is not True

def test_windows_launcher_uses_argument_array(tmp_path,monkeypatch):
 import emulator,psutil
 monkeypatch.setattr(emulator.sys,'platform','win32');monkeypatch.setattr(emulator,'ensure_closed',lambda:None)
 exe=tmp_path/'azahar.exe';exe.write_bytes(b'fake');game=rom(tmp_path/'name with spaces.cci');calls=[]
 monkeypatch.setattr(psutil,'Popen',lambda args,**kw:calls.append(args) or object())
 emulator.start(exe,game,tmp_path/'logs/session.log');assert calls[0]==[str(exe.resolve()),str(game.resolve())]

def test_qt_background_callbacks_run_on_main_thread(tmp_path,monkeypatch):
 monkeypatch.setenv('ACS_DATA_DIR',str(tmp_path));monkeypatch.setenv('QT_QPA_PLATFORM','offscreen')
 from PySide6.QtWidgets import QApplication
 from PySide6.QtCore import QEventLoop,QThread,QTimer
 from app import Window
 app=QApplication.instance() or QApplication([]);window=Window();loop=QEventLoop();results=[]
 def done(value):
  results.append((value,QThread.currentThread()==app.thread()));QTimer.singleShot(100,loop.quit)
 window.run('test',lambda emit:42,done);QTimer.singleShot(5000,loop.quit);loop.exec()
 assert results==[(42,True)];assert not window.busy;window.close()
