"""Official release staging and monitored process. Never replaces user data."""
import os,platform,re,shutil,stat,sys,uuid,zipfile,plistlib,time
from pathlib import Path,PurePosixPath
from urllib.parse import urlparse
import requests
from core import SyncError,atomic_json
from games import file_hash
from paths import root,save_config
from launcher import ensure_closed

def release():
 r=requests.get('https://api.github.com/repos/azahar-emu/azahar/releases/latest',timeout=(10,45));r.raise_for_status();data=r.json()
 if data.get('draft') or data.get('prerelease'):raise SyncError('GitHub no ha devuelto una versión estable.')
 return data

def asset_for(data,system=None,machine=None):
 system=system or sys.platform;machine=(machine or platform.machine()).lower();v=data['tag_name']
 if system=='win32':
  if machine not in ('amd64','x86_64'):raise SyncError('Azahar oficial para Windows requiere x86-64.')
  name=f'azahar-windows-mxe-{v}.zip'
 elif system=='darwin':name=f'azahar-macos-universal-{v}.zip'
 else:raise SyncError('El instalador de esta aplicación admite Windows y macOS.')
 choices=[x for x in data['assets'] if x['name']==name]
 if len(choices)!=1:raise SyncError('No se encuentra un paquete oficial compatible. No se elegirá otro al azar.')
 return choices[0]

def extract_release(archive,dest):
 dest=Path(dest).resolve();dest.mkdir(parents=True,exist_ok=True);links=[];seen=set()
 with zipfile.ZipFile(archive) as z:
  if sum(i.file_size for i in z.infolist())>8*1024**3:raise SyncError('Paquete de Azahar demasiado grande.')
  for info in z.infolist():
   name=info.orig_filename;parts=PurePosixPath(name).parts
   if not parts or name.startswith('/') or '..' in parts or '\\' in name or ':' in name or name.casefold() in seen:raise SyncError('Ruta inválida o duplicada en el paquete oficial.')
   seen.add(name.casefold());p=dest.joinpath(*parts);mode=info.external_attr>>16
   if stat.S_ISLNK(mode):
    target=z.read(info).decode();resolved=(p.parent/target).resolve()
    if Path(target).is_absolute() or not resolved.is_relative_to(dest):raise SyncError('Enlace externo en el paquete.')
    links.append((p,target));continue
   if info.is_dir():p.mkdir(parents=True,exist_ok=True);continue
   p.parent.mkdir(parents=True,exist_ok=True)
   with z.open(info) as src,p.open('wb') as out:shutil.copyfileobj(src,out)
   if mode&0o111:p.chmod(0o755)
 for p,target in links:p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(target)

def locate(folder):
 folder=Path(folder)
 if sys.platform=='darwin':
  apps=list(folder.rglob('*.app'))
  apps=[p for p in apps if 'azahar' in p.name.lower() and (p/'Contents/Info.plist').is_file()]
  if len(apps)!=1:raise SyncError('El paquete no contiene una única aplicación Azahar.')
  app=apps[0];info=plistlib.loads((app/'Contents/Info.plist').read_bytes());name=info['CFBundleExecutable']
  if Path(name).name!=name:raise SyncError('Ejecutable del paquete inválido.')
  binary=app/'Contents/MacOS'/name
  if not binary.is_file() or binary.stat().st_size==0:raise SyncError('Ejecutable de Azahar vacío o ausente.')
  return app
 choices=[p for p in folder.rglob('*.exe') if p.name.lower() in {'azahar.exe','azahar-qt.exe'} and p.stat().st_size>0]
 if len(choices)!=1:raise SyncError('El paquete no contiene un único ejecutable de Azahar.')
 return choices[0]

def install(config,data=None,progress=lambda s:None):
 ensure_closed();data=data or release();asset=asset_for(data);version=data['tag_name']
 if not re.fullmatch(r'[A-Za-z0-9_.-]{1,60}',version):raise SyncError('Versión inválida.')
 expected=asset.get('digest','')
 if not re.fullmatch(r'sha256:[0-9a-f]{64}',expected):raise SyncError('El paquete no publica SHA-256. No se instalará automáticamente.')
 if urlparse(asset['browser_download_url']).hostname!='github.com':raise SyncError('Origen de descarga no oficial.')
 installs=root()/'emulator/installations';installs.mkdir(parents=True,exist_ok=True);dest=installs/version
 if dest.exists():app=locate(dest)
 else:
  staging=installs/('.staging-'+uuid.uuid4().hex);archive=root()/'emulator/downloads'/asset['name'];archive.parent.mkdir(parents=True,exist_ok=True)
  try:
   progress('Descargando Azahar desde su repositorio oficial…')
   with requests.get(asset['browser_download_url'],stream=True,timeout=(15,60)) as r:
    r.raise_for_status();count=0
    with archive.open('wb') as f:
     for b in r.iter_content(1024*1024):
      count+=len(b)
      if count>5*1024**3:raise SyncError('Descarga demasiado grande.')
      f.write(b)
   if count!=asset['size'] or file_hash(archive)!=expected[7:]:raise SyncError('La descarga no supera la verificación SHA-256.')
   progress('Verificando e instalando la actualización…');extract_release(archive,staging);locate(staging);ensure_closed();os.replace(staging,dest);app=locate(dest)
  finally:
   if staging.exists():shutil.rmtree(staging)
   archive.unlink(missing_ok=True)
 config['previous_emulator']=config.get('emulator');config['emulator']=str(app);config['emulator_version']=version;save_config(config)
 return version

def start(emulator,rom,log):
 import psutil
 ensure_closed();emulator=Path(emulator);rom=Path(rom)
 if not rom.is_file() or not emulator.exists():raise SyncError('Falta el emulador o el archivo del juego.')
 log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
 if sys.platform=='darwin':
  if emulator.suffix.lower()!='.app':raise SyncError('Selecciona el paquete Azahar.app.')
  args=['/usr/bin/open','-W','-n','-a',str(emulator.resolve()),'--args',str(rom.resolve())]
 else:args=[str(emulator.resolve()),str(rom.resolve())]
 # open -W waits for the actual macOS app; do not infer closure from an asynchronous `open`.
 env=os.environ.copy()
 for key in ('QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH','QT_QPA_PLATFORM','PYTHONHOME','PYTHONPATH'):env.pop(key,None)
 for key in ('LD_LIBRARY_PATH','DYLD_LIBRARY_PATH'):
  original=env.pop(key+'_ORIG',None)
  if original is not None:env[key]=original
  else:env.pop(key,None)
 if getattr(sys,'frozen',False):
  bundle=str(Path(sys._MEIPASS).resolve());env['PATH']=os.pathsep.join(p for p in env.get('PATH','').split(os.pathsep) if not p.startswith(bundle))
 if sys.platform=='win32' and getattr(sys,'frozen',False):
  import ctypes
  ctypes.windll.kernel32.SetDllDirectoryW(None)
 try:
  with log.open('ab') as stream:process=psutil.Popen(args,stdout=stream,stderr=stream,env=env)
 finally:
  if sys.platform=='win32' and getattr(sys,'frozen',False):ctypes.windll.kernel32.SetDllDirectoryW(sys._MEIPASS)
 return process

def wait_session(process):
 children={};code=None
 while True:
  try:
   for p in process.children(recursive=True):children[(p.pid,p.create_time())]=p
  except Exception:pass
  code=process.poll()
  alive=[]
  for p in children.values():
   try:
    if p.is_running() and p.status()!='zombie':alive.append(p)
   except Exception:pass
  if code is not None and not alive:break
  time.sleep(1)
 # Check all observed Azahar instances as well; never sync while another instance can write.
 while True:
  try:ensure_closed();break
  except SyncError:time.sleep(1)
 return code
