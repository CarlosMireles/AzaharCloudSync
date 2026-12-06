"""Drive v2 layout. Immutable save DAGs avoid overwriting concurrent progress."""
import io,json,re,hashlib,os,uuid
from pathlib import Path
from googleapiclient.http import MediaFileUpload,MediaIoBaseUpload
from google_drive import Drive
from core import SyncError,atomic_json
from games import file_hash
FOLDER='application/vnd.google-apps.folder'
ID_RE=re.compile(r'[A-Za-z0-9_-]{1,160}')

def valid_id(s):
 if not isinstance(s,str) or not ID_RE.fullmatch(s):raise SyncError('Identificador de Drive inválido.')
 return s

class Library:
 def __init__(self,api,root_id):self.api=api;self.root_id=valid_id(root_id);self.transport=Drive(api,'unused')
 def children(self,parent):
  return self.transport.listing("trashed=false and '"+valid_id(parent)+"' in parents")
 def unique(self,parent,name,mime=None,create=False):
  found=[x for x in self.children(parent) if x['name']==name and (not mime or x['mimeType']==mime)]
  if len(found)>1:raise SyncError('Hay duplicados en Drive: '+name+'. No se elegirá uno automáticamente.')
  if found:return found[0]
  if create:
   return self.api.files().create(body={'name':name,'mimeType':FOLDER,'parents':[parent]},fields='id,name,mimeType').execute()
  return None
 def folder(self,parent,name):return self.unique(parent,name,FOLDER,True)['id']
 def games_folder(self):return self.folder(self.root_id,'games')
 def get_json(self,item):
  raw=self.api.files().get_media(fileId=item['id']).execute()
  if len(raw)>1024*1024:raise SyncError('Metadatos demasiado grandes.')
  return json.loads(raw)
 def publish_json(self,parent,name,value):
  # Metadata edits are deliberately immutable in this release.
  if self.unique(parent,name):raise SyncError('Ese archivo ya existe: '+name)
  data=json.dumps(value,ensure_ascii=False,indent=2).encode()
  return self.api.files().create(body={'name':name,'parents':[parent]},media_body=MediaIoBaseUpload(io.BytesIO(data),mimetype='application/json'),fields='id,name,md5Checksum').execute()
 def upload(self,parent,path,name=None):
  path=Path(path);name=name or path.name
  if self.unique(parent,name):raise SyncError('No se sustituirá el archivo existente: '+name)
  req=self.api.files().create(body={'name':name,'parents':[parent]},media_body=MediaFileUpload(str(path),resumable=True),fields='id,name,md5Checksum,size')
  out=None
  while out is None:_,out=req.next_chunk(num_retries=3)
  if out.get('md5Checksum')!=file_hash(path,'md5'):raise SyncError('No se ha podido verificar la subida de '+name)
  return out
 def download(self,item,target):
  target=Path(target);target.parent.mkdir(parents=True,exist_ok=True);temp=target.with_name(target.name+'.'+uuid.uuid4().hex+'.part')
  try:
   self.transport.download(item,temp)
   checksum=item.get('md5Checksum')
   if not checksum:
    checksum=self.api.files().get(fileId=item['id'],fields='md5Checksum').execute().get('md5Checksum')
   if not checksum or file_hash(temp,'md5')!=checksum:raise SyncError('Descarga dañada. Se mantiene la copia anterior.')
   os.replace(temp,target)
  finally:temp.unlink(missing_ok=True)
 def list_games(self):
  games=[];gf=self.games_folder()
  for folder in self.children(gf):
   if folder['mimeType']!=FOLDER:continue
   item=self.unique(folder['id'],'metadata.json')
   if not item:continue # incomplete import remains unpublished
   m=self.get_json(item);valid_id(m['id'])
   if m['id']!=folder['name']:raise SyncError('Los metadatos no corresponden a su carpeta.')
   if m.get('schema')!=2:raise SyncError('Biblioteca con un formato no compatible.')
   bindings=[x for x in self.children(folder['id']) if re.fullmatch(r'binding-00040000[0-9a-f]{8}\.json',x['name'])]
   if len(bindings)>1:raise SyncError('Hay varios Title ID vinculados al mismo juego. Revisa la migración.')
   if bindings:
    binding=self.get_json(bindings[0]);m['title_id']=binding['title_id'];m['rom']=binding['rom']
   if m.get('title_id') and not re.fullmatch(r'00040000[0-9a-f]{8}',m['title_id']):raise SyncError('Title ID de Drive inválido.')
   m['folder_id']=folder['id'];games.append(m)
  return games
 def remote(self,game):
  folder=self.folder(self.folder(game['folder_id'],'saves'),'versions')
  d=Drive(self.api,game['id']);d.folder_id=folder;return d
 def add(self,game,rom,cover=None):
  parent=self.games_folder();existing=self.unique(parent,game['id'])
  if existing and self.unique(existing['id'],'metadata.json'):raise SyncError('El juego ya está en la biblioteca.')
  folder=existing['id'] if existing else self.folder(parent,game['id'])
  rf=self.folder(folder,'rom');self.folder(self.folder(folder,'saves'),'versions')
  name='game'+('.cxi' if Path(rom).suffix.lower()=='.cxi' else '.cci')
  item=self.unique(rf,name)
  if item:
   if item.get('md5Checksum')!=file_hash(rom,'md5'):raise SyncError('Hay una importación parcial de otra ROM. Se conserva para revisarla.')
  else:item=self.upload(rf,rom,name)
  game=dict(game,rom={'id':item['id'],'name':name,'sha256':file_hash(rom),'size':Path(rom).stat().st_size})
  if cover:
   ci=self.unique(folder,'cover.png') or self.upload(folder,cover,'cover.png');game['cover_id']=ci['id']
  self.publish_json(folder,'metadata.json',game)
  game['folder_id']=folder;return game
 def bind(self,game,rom,title):
  if game.get('title_id') and game['title_id']!=title:raise SyncError('La ROM no corresponde al Title ID del juego.')
  if game.get('expected_title_id') and game['expected_title_id']!=title:raise SyncError('La edición de la ROM no corresponde a la partida migrada.')
  folder=self.folder(game['folder_id'],'rom');name='game'+('.cxi' if Path(rom).suffix.lower()=='.cxi' else '.cci')
  item=self.unique(folder,name)
  if item and item.get('md5Checksum')!=file_hash(rom,'md5'):raise SyncError('Ya existe una ROM diferente en esa carpeta.')
  item=item or self.upload(folder,rom,name)
  binding={'title_id':title,'rom':{'id':item['id'],'name':name,'sha256':file_hash(rom),'size':Path(rom).stat().st_size}}
  self.publish_json(game['folder_id'],'binding-'+title+'.json',binding);return binding

def new_root(api):
 d=Drive(api,'unused');roots=d.listing("trashed=false and mimeType='"+FOLDER+"' and appProperties has { key='acs_v2_root' and value='1' }")
 if len(roots)>1:raise SyncError('Hay más de una biblioteca de Cloud Sync. Selecciona la que quieres utilizar.')
 if roots:return roots[0]['id']
 return api.files().create(body={'name':'azahar','mimeType':FOLDER,'appProperties':{'acs_v2_root':'1'}},fields='id').execute()['id']
