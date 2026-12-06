"""Application use cases. GUI operations run on a single background worker."""
import json,shutil,time,os,uuid
from pathlib import Path
from core import Store,SyncError,atomic_json,scan
from sync_service import CloudSync
from google_drive import connect,Drive
from library import Library,new_root,valid_id
from paths import root,save_config,default_user_data,credentials,detected_user_data
from games import title_id,file_hash,find_save,new_save
import emulator

class LegacyRemote(Drive):
 def __init__(self,api,destination,source=None):
  super().__init__(api,'unused');self.folder_id=destination;self.source=source
 def index(self):
  result=super().index()
  if self.source:
   old=Drive(self.api,'unused');old.folder_id=self.source
   for name,item in old.index().items():
    if name in result and item.get('md5Checksum')!=result[name].get('md5Checksum'):raise SyncError('La versión antigua y nueva contienen una copia distinta del mismo guardado.')
    result.setdefault(name,item)
  return result

def check_access(api,file_ids):
 """Audit all requested entries; distinguish denied access from transport/API failures."""
 from googleapiclient.errors import HttpError
 missing=[]
 for file_id in dict.fromkeys(file_ids):
  valid_id(file_id)
  try:api.files().get(fileId=file_id,fields='id').execute()
  except HttpError as exc:
   status=int(exc.resp.status)
   try:reasons={e.get('reason') for e in json.loads(exc.content).get('error',{}).get('errors',[])}
   except (ValueError,TypeError):reasons=set()
   if status==401:raise SyncError('La sesión de Google ha caducado o no es válida. Vuelve a conectar Google.') from exc
   if status==404 or (status==403 and reasons & {'insufficientFilePermissions','appNotAuthorizedToFile','forbidden'}):
    missing.append(file_id)
   else:raise SyncError(f'Google Drive no pudo completar la comprobación (HTTP {status}). No se interpretará como un permiso pendiente; vuelve a intentarlo cuando se resuelva el error de API.') from exc
  except OSError as exc:raise SyncError('No se pudo contactar con Google Drive. Comprueba la conexión; tus permisos no se han modificado.') from exc
 return missing


class Service:
 def __init__(self,config,progress=lambda s:None):self.config=config;self.progress=progress
 def connect(self,login=False,pick_ids=None):
  path=self.config.get('credentials',str(credentials()))
  api,account,project=connect(path,allow_browser=login,pick_ids=pick_ids)
  identity=account['permissionId']
  if self.config.get('account_id') not in (None,identity):raise SyncError('La cuenta de Google ha cambiado. Usa un perfil de datos separado para evitar mezclar bibliotecas.')
  self.config['account_id']=identity;self.config['account_email']=account.get('emailAddress','')
  if not self.config.get('root_id'):self.config['root_id']=new_root(api)
  pending=check_access(api,self.config.get('authorize_ids',[]))
  if pending:
   self.config['pending_authorize_ids']=pending;save_config(self.config)
   shown='\n'.join(pending[:8]);extra=f'\n… y {len(pending)-8} más.' if len(pending)>8 else ''
   raise SyncError(f'Falta acceso a {len(pending)} archivo(s) o carpeta(s) de la migración. Usa Ajustes → Autorizar archivos: el selector mostrará solo los pendientes y permitirá elegir carpetas.\n\nIdentificadores pendientes:\n{shown}{extra}\n\nNo se ha cambiado ningún guardado.')
  self.config.pop('pending_authorize_ids',None)
  valid_id(self.config['root_id']);api.files().get(fileId=self.config['root_id'],fields='id,mimeType').execute()
  save_config(self.config);self.lib=Library(api,self.config['root_id']);return self.lib
 def local(self,game):return root()/'games'/valid_id(game['id'])
 def runtime(self,game):return root()/'sync'/valid_id(self.config['account_id'])/valid_id(self.config['root_id'])/valid_id(game['id'])
 def refresh(self):
  lib=self.connect();games=lib.list_games()
  for g in games:
   d=self.local(g);d.mkdir(parents=True,exist_ok=True)
   if g.get('cover_id') and not (d/'cover.png').exists():
    lib.download({'id':valid_id(g['cover_id'])},d/'cover.png')
   atomic_json(d/'metadata.json',g)
  atomic_json(root()/'library.json',{'schema':2,'games':games});return games
 def cache(self):
  p=root()/'library.json';return json.loads(p.read_text('utf-8')).get('games',[]) if p.exists() else []
 def local_rom(self,game):
  name=(game.get('rom') or {}).get('name')
  if name not in ('game.cci','game.cxi'):return None
  p=self.local(game)/'rom'/name;return p if p.is_file() else None
 def download_rom(self,game):
  if not game.get('title_id') or not game.get('rom'):raise SyncError('Vincula la ROM de este juego antes de jugar.')
  p=self.local_rom(game)
  if p and file_hash(p)==game['rom']['sha256']:return p
  target=self.local(game)/'rom'/game['rom']['name'];self.progress('Descargando y verificando el juego…');self.lib.download({'id':valid_id(game['rom']['id'])},target)
  if file_hash(target)!=game['rom']['sha256']:raise SyncError('La ROM descargada no coincide con su SHA-256. No se iniciará.')
  if title_id(target)!=game['title_id']:raise SyncError('El Title ID de la ROM no coincide con la biblioteca.')
  return target
 def add(self,path,title,region,cover_path=None,keep=True):
  lib=self.connect();tid=title_id(path)
  game={'schema':2,'id':tid,'title_id':tid,'title':title,'region':region}
  g=lib.add(game,path,cover_path)
  if keep:
   dest=self.local(g)/'rom'/g['rom']['name'];dest.parent.mkdir(parents=True,exist_ok=True)
   if Path(path).resolve()!=dest.resolve():shutil.copy2(path,dest)
  return self.refresh()
 def bind(self,game,path):
  self.connect();tid=title_id(path)
  for g in self.lib.list_games():
   if g['id']!=game['id'] and g.get('title_id')==tid:raise SyncError('Ese Title ID ya está vinculado a otro juego.')
  self.lib.bind(game,path,tid);return self.refresh()
 def save_path(self,game):
  custom=self.config.get('save_overrides',{}).get(game['id'])
  if custom:
   p=Path(custom).expanduser().resolve()
   if not p.is_dir():raise SyncError('La carpeta de partida configurada no existe.')
   return p
  user=Path(self.config.get('user_data',str(detected_user_data(self.config))))
  found=find_save(user,game['title_id'])
  return found or new_save(user,game['title_id'])
 def cloud(self,game):
  save=self.save_path(game);runtime=self.runtime(game)
  d=self.lib.remote(game)
  source=game.get('legacy',{}).get('folder_id')
  remote=LegacyRemote(self.lib.api,d.folder_id,valid_id(source) if source else None)
  return CloudSync(Store(save,runtime/'versions',runtime/'local'),remote)
 def play(self,game):
  emulator.ensure_closed();self.connect();g=next((x for x in self.lib.list_games() if x['id']==game['id']),None)
  if not g:raise SyncError('El juego ya no está disponible en Drive.')
  if not g.get('title_id'):raise SyncError('Vincula primero tu ROM al juego migrado.')
  if not self.config.get('emulator') or not Path(self.config['emulator']).exists():emulator.install(self.config,progress=self.progress)
  elif self.config.get('auto_update',True):
   try:
    data=emulator.release()
    if data['tag_name']!=self.config.get('emulator_version'):emulator.install(self.config,data,self.progress)
   except Exception as e:self.progress('No se pudo actualizar Azahar; se utilizará la versión instalada. '+str(e))
  rom=self.download_rom(g);cloud=self.cloud(g)
  self.progress('Preparando la última partida…');cloud.pull()
  if cloud.store.history() or scan(cloud.store.save):cloud.sync()
  pending=self.runtime(g)/'pending.json';atomic_json(pending,{'schema':2,'game_id':g['id'],'save':str(cloud.store.save),'stage':'starting'})
  self.progress('Azahar está abierto. Guarda desde el juego y ciérralo para sincronizar. Mantén Cloud Sync abierto.')
  try:
   process=emulator.start(self.config['emulator'],rom,root()/'logs/azahar-session.log')
   atomic_json(pending,{'schema':2,'game_id':g['id'],'save':str(cloud.store.save),'pid':process.pid,'stage':'playing'})
   code=emulator.wait_session(process)
   # Snapshot before reconnecting. This survives loss of network and app restart.
   cloud.store.backup(scan(cloud.store.save));cloud.store.sync()
   self.progress('Azahar se ha cerrado. Subiendo la partida a Drive…');cloud.sync();pending.unlink(missing_ok=True)
   return 'Partida sincronizada.' if code==0 else 'Azahar terminó de forma anómala; se han sincronizado los archivos que llegó a guardar. Comprueba el avance.'
  except Exception:
   # pending.json and immutable versions remain for the explicit retry action.
   raise
 def sync(self,game):
  emulator.ensure_closed();self.connect();cloud=self.cloud(game);message=cloud.sync();(self.runtime(game)/'pending.json').unlink(missing_ok=True);return message
 def history(self,game):
  emulator.ensure_closed();self.connect();cloud=self.cloud(game);cloud.pull();return sorted(cloud.store.history().values(),key=lambda i:i['created'],reverse=True)
 def resolve(self,game,snapshot=None):
  emulator.ensure_closed();self.connect();return self.cloud(game).choose(snapshot)
 def release(self,game):
  emulator.ensure_closed();p=self.local_rom(game)
  if not p:return
  p.unlink() # only the managed ROM, never saves or Drive originals
 def import_save(self,game,folder):
  emulator.ensure_closed();self.connect();cloud=self.cloud(game);files=scan(folder)
  if not files:raise SyncError('La carpeta seleccionada no contiene archivos de partida.')
  # Explicit user-selected source; Store.install always snapshots the prior destination.
  cloud.pull();cloud.store.install(files);cloud.store.choose();cloud.push();return 'Partida importada como una nueva versión; se conservan todas las anteriores.'
