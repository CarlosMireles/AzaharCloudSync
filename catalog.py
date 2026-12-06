"""Public online catalogue with explicit user selection; no claim of perfect matching."""
import re,unicodedata
from urllib.parse import quote
import requests
from core import SyncError
BASE='https://raw.githubusercontent.com/libretro-thumbnails/Nintendo_-_Nintendo_3DS/master/'
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c))).strip()
def search(text):
 r=requests.get('https://api.github.com/repos/libretro-thumbnails/Nintendo_-_Nintendo_3DS/git/trees/master',params={'recursive':1},timeout=(10,45));r.raise_for_status();tree=r.json()
 if tree.get('truncated'):raise SyncError('El catálogo está incompleto; vuelve a intentarlo.')
 q=norm(re.sub(r'\([^)]*\)|\[[^]]*\]','',text));words=set(q.split());out=[];seen=set()
 for item in tree.get('tree',[]):
  path=item['path']
  if not path.startswith('Named_Boxarts/') or not path.endswith('.png'):continue
  name=path.split('/')[-1];title=re.sub(r'\s*\([^)]*\)','',name[:-4]);title=re.sub(r'^(.*), The(?= -|$)',r'The \1',title)
  key=norm(title);ratio=len(words&set(key.split()))/max(1,len(words));score=150 if key==q else 100 if q and q in key else ratio*70 if ratio>=.75 else 0
  region='EUR' if '(Europe)' in name else 'USA' if '(USA)' in name else 'JPN' if '(Japan)' in name else 'Otra'
  if score and (title,region) not in seen:
   seen.add((title,region));out.append({'title':title,'region':region,'cover_url':BASE+quote(path,safe='/'),'score':score+(4 if region=='EUR' else 0)})
 return sorted(out,key=lambda a:-a['score'])[:20]
