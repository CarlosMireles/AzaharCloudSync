import json
from types import SimpleNamespace
import pytest
from googleapiclient.errors import HttpError
from google_drive import picker_options
from service import check_access
from core import SyncError

class FakeAPI:
 def __init__(self,statuses):self.statuses=statuses;self.seen=[]
 def files(self):return self
 def get(self,fileId,fields):self.current=fileId;self.seen.append(fileId);return self
 def execute(self):
  status=self.statuses.get(self.current)
  if isinstance(status,Exception):raise status
  if status:
   code,reason=status
   raise HttpError(SimpleNamespace(status=code,reason=reason),json.dumps({'error':{'errors':[{'reason':reason}]}}).encode())
  return {'id':self.current}

def test_picker_allows_folders_and_keeps_scope_independent():
 options=picker_options(['root-folder','zip-file','root-folder'])
 assert options=={'trigger_onepick':'true','allow_multiple':'true','allow_folder_selection':'true','file_ids':'root-folder,zip-file'}
 assert picker_options([])=={}

def test_access_reports_only_missing_entries_and_checks_every_entry():
 api=FakeAPI({'folder-b':(404,'notFound'),'file-c':(403,'appNotAuthorizedToFile')})
 assert check_access(api,['folder-a','folder-b','file-c','zip-d'])==['folder-b','file-c']
 assert api.seen==['folder-a','folder-b','file-c','zip-d']

@pytest.mark.parametrize('status,reason',[(403,'rateLimitExceeded'),(403,'accessNotConfigured'),(500,'backendError'),(429,'rateLimitExceeded')])
def test_api_failure_is_not_mislabeled_as_missing_permission(status,reason):
 with pytest.raises(SyncError,match=f'HTTP {status}'):check_access(FakeAPI({'root':(status,reason)}),['root'])

def test_expired_session_is_not_mislabeled_as_missing_permission():
 with pytest.raises(SyncError,match='sesión de Google'):check_access(FakeAPI({'root':(401,'authError')}),['root'])

def test_network_error_is_not_mislabeled_as_missing_permission():
 with pytest.raises(SyncError,match='conexión'):check_access(FakeAPI({'root':TimeoutError()}),['root'])

def test_invalid_config_id_is_not_mislabeled_as_google_permission():
 with pytest.raises(SyncError,match='Identificador'):check_access(FakeAPI({}),['../../invalid'])

def test_migrated_game_with_no_rom_is_valid_for_library_display(tmp_path,monkeypatch):
 from service import Service
 monkeypatch.setenv('ACS_DATA_DIR',str(tmp_path))
 assert Service({}).local_rom({'id':'legacy-example','title_id':None,'rom':None}) is None


def test_connect_retains_only_pending_ids_then_clears_them(monkeypatch):
 import service
 api=FakeAPI({'folder-b':(404,'notFound')})
 monkeypatch.setattr(service,'connect',lambda *args,**kwargs:(api,{'permissionId':'account-a'},'project'))
 saved=[]
 monkeypatch.setattr(service,'save_config',lambda config:saved.append(json.loads(json.dumps(config))))
 config={'root_id':'root','authorize_ids':['root','folder-b','zip-c']}
 with pytest.raises(SyncError,match='1 archivo'):service.Service(config).connect()
 assert saved[-1]['pending_authorize_ids']==['folder-b']
 assert saved[-1]['root_id']=='root'
 api.statuses.clear()
 service.Service(config).connect()
 assert 'pending_authorize_ids' not in saved[-1]
