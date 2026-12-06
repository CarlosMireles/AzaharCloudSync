"""OS-specific locations; executable bundle never holds mutable application state."""
import os,sys,json
from pathlib import Path
from core import atomic_json

def root():
 if override:=os.environ.get('ACS_DATA_DIR'): return Path(override).expanduser().resolve()
 if sys.platform=='win32': return Path(os.environ['LOCALAPPDATA'])/'AzaharCloudSync'
 if sys.platform=='darwin': return Path.home()/'Library/Application Support/AzaharCloudSync'
 return Path.home()/'.local/share/AzaharCloudSync' # development/tests only

def resources(): return Path(getattr(sys,'_MEIPASS',Path(__file__).parent))
def distribution():
 if not getattr(sys,'frozen',False): return Path(__file__).parent
 p=Path(sys.executable)
 if sys.platform=='darwin': return p.parents[3] # directory containing .app
 return p.parent

def default_user_data():
 if sys.platform=='win32': return Path(os.environ['APPDATA'])/'Azahar'
 if sys.platform=='darwin':
  xdg=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'azahar-emu'
  return xdg if xdg.exists() else Path.home()/'Library/Application Support/Azahar'
 return Path.home()/'.local/share/azahar-emu'

def credentials():
 filename='credentials-mac.json' if sys.platform=='darwin' else 'credentials-windows.json'
 for p in (distribution()/'credentials'/filename,resources()/'credentials'/filename):
  if p.is_file(): return p
 return distribution()/'credentials'/filename

def load_config():
 p=root()/'config.json'
 return json.loads(p.read_text('utf-8')) if p.exists() else {'schema':2,'auto_update':True}

def save_config(c): atomic_json(root()/'config.json',c)

def detected_user_data(config):
 emulator=Path(config.get('emulator',''))
 portable=(emulator.parent/'user')
 if config.get('emulator') and portable.is_dir():return portable
 return default_user_data()
