"""Read the 3DS Program ID, never infer identity from a filename or cover."""
import hashlib,re,struct
from pathlib import Path
from core import SyncError

def file_hash(path,algorithm='sha256'):
 h=hashlib.new(algorithm)
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()

def title_id(path):
 p=Path(path)
 if p.suffix.lower() not in {'.cci','.3ds','.cxi'}:
  raise SyncError('Esta versión importa imágenes .cci, .3ds o .cxi. Instala/convierte los CIA o formatos comprimidos desde Azahar primero.')
 with p.open('rb') as f:
  header=f.read(0x200)
  if len(header)<0x200: raise SyncError('El archivo está incompleto.')
  if header[0x100:0x104]==b'NCSD':
   offset=struct.unpack_from('<I',header,0x120)[0]*0x200
   if offset<0x200 or offset+0x200>p.stat().st_size: raise SyncError('Partición NCSD inválida.')
   f.seek(offset);header=f.read(0x200)
  if header[0x100:0x104]!=b'NCCH': raise SyncError('No se encuentra una cabecera 3DS válida. No se asignará un ID inventado.')
  result=struct.unpack_from('<Q',header,0x118)[0]
  if result>>32 != 0x00040000: raise SyncError('Se requiere el juego base; actualizaciones y DLC no se importan como juegos.')
  return f'{result:016x}'

def find_save(user,title):
 if not re.fullmatch(r'00040000[0-9a-f]{8}',title): raise SyncError('Title ID de juego base inválido.')
 user=Path(user).resolve();hi,lo=title[:8],title[8:]
 candidates=[]
 for base in (user/'sdmc'/'Nintendo 3DS',user/'nand'):
  if not base.exists(): continue
  for d in base.glob(f'*/*/title/{hi}/{lo}/data/00000001'):
   if d.is_dir() and not d.is_symlink(): candidates.append(d)
 # Common NAND structure uses a single ID directory.
 for d in (user/'nand').glob(f'*/title/{hi}/{lo}/data/00000001'):
  if d not in candidates and d.is_dir() and not d.is_symlink(): candidates.append(d)
 if len(candidates)>1: raise SyncError('Hay varias carpetas de partida para este juego. Selecciona la correcta en Ajustes del juego.')
 if candidates:return candidates[0]
 return None

def new_save(user,title):
 # Azahar's default virtual SD card uses zero IDs. Do not select another console identity implicitly.
 z='0'*32;base=Path(user)/'sdmc/Nintendo 3DS'
 if base.exists() and any(p.is_dir() and p.name!=z for p in base.iterdir()):
  raise SyncError('Hay una identidad SDMC distinta. Abre el juego una vez en Azahar y guarda para detectar su carpeta.')
 d=base/z/z/'title'/title[:8]/title[8:]/'data/00000001';d.mkdir(parents=True,exist_ok=True);return d
