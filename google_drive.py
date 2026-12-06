"""Google Drive transport. Tokens stay in the operating system credential store."""
import hashlib
import json
from pathlib import Path
import re
from core import SyncError

SCOPE = 'https://www.googleapis.com/auth/drive.file'
APP_MARKER = 'azahar-cloud-sync-v1'

def picker_options(file_ids):
    if not file_ids: return {}
    return {'trigger_onepick':'true', 'allow_multiple':'true',
            'allow_folder_selection':'true', 'file_ids':','.join(dict.fromkeys(file_ids))}



def connect(credentials_path, allow_browser=False, pick_ids=None):
    import keyring
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.exceptions import RefreshError
    from googleapiclient.discovery import build
    from google_auth_httplib2 import AuthorizedHttp
    import httplib2

    path = Path(credentials_path).expanduser()
    data = json.loads(path.read_text(encoding='utf-8'))
    installed = data.get('installed')
    if not installed or not installed.get('client_id') or not installed.get('project_id'):
        raise SyncError('Selecciona el JSON de un cliente OAuth de tipo Aplicación de escritorio.')
    key = hashlib.sha256(installed['client_id'].encode()).hexdigest()
    backend = keyring.get_keyring()
    # Only native credential vaults, never a plaintext/keyrings.alt fallback.
    if not backend.__class__.__module__.startswith(('keyring.backends.Windows', 'keyring.backends.macOS')):
        raise SyncError('No está disponible el almacén nativo de credenciales de Windows/macOS.')
    encoded = keyring.get_password('AzaharCloudSync.Google', key)
    credentials = None
    if encoded:
        try:
            token = json.loads(encoded)
            if token.get('client_id') == installed['client_id']:
                credentials = Credentials.from_authorized_user_info(token, [SCOPE])
                if not credentials.valid and credentials.refresh_token:
                    credentials.refresh(Request())
        except (ValueError, RefreshError):
            credentials = None
    if credentials is None or not credentials.valid or pick_ids:
        if not allow_browser:
            raise SyncError('Pulsa Iniciar sesión en Google para autorizar o renovar el acceso.')
        flow = InstalledAppFlow.from_client_config(data, [SCOPE], autogenerate_code_verifier=True)
        picker = picker_options(pick_ids)
        credentials = flow.run_local_server(host='127.0.0.1', port=0,
                    access_type='offline', prompt='consent', timeout_seconds=300, **picker)
    if not credentials.has_scopes([SCOPE]):
        raise SyncError('No se ha concedido el permiso drive.file.')
    keyring.set_password('AzaharCloudSync.Google', key, credentials.to_json())
    api = build('drive', 'v3', http=AuthorizedHttp(credentials, http=httplib2.Http(timeout=30)),
                cache_discovery=False)
    account = api.about().get(fields='user(permissionId,emailAddress)').execute()['user']
    return api, account, installed['project_id']


class Drive:
    def __init__(self, api, profile):
        self.api = api
        self.profile = profile
        self.folder_id = None

    def listing(self, query):
        items, token = [], None
        while True:
            page = self.api.files().list(q=query, spaces='drive', pageSize=1000,
                pageToken=token, fields='nextPageToken,incompleteSearch,files(id,name,mimeType,md5Checksum,size,appProperties)').execute()
            if page.get('incompleteSearch'): raise SyncError('Drive devuelve un inventario incompleto. No se modificarán partidas.')
            items.extend(page.get('files', []))
            token = page.get('nextPageToken')
            if not token:
                return items

    def root_folder(self):
        folders = self.listing("trashed = false and mimeType = 'application/vnd.google-apps.folder' "
            "and appProperties has { key='acs_app' and value='" + APP_MARKER + "' } "
            "and appProperties has { key='acs_root' and value='1' }")
        if len(folders) > 1:
            raise SyncError('Hay varias carpetas raíz de la aplicación en Drive. Revisa los duplicados.')
        if folders:
            return folders[0]['id']
        return self.api.files().create(body={'name': 'azahar',
            'mimeType': 'application/vnd.google-apps.folder',
            'appProperties': {'acs_app': APP_MARKER, 'acs_root': '1'}}, fields='id').execute()['id']

    def folder(self):
        root_id = self.root_folder()
        query = ("trashed = false and mimeType = 'application/vnd.google-apps.folder' "
                 "and appProperties has { key='acs_app' and value='" + APP_MARKER + "' } "
                 "and appProperties has { key='acs_profile' and value='" + self.profile + "' } "
                 "and '" + root_id + "' in parents")
        folders = self.listing(query)
        if len(folders) > 1:
            raise SyncError('Hay carpetas duplicadas para este perfil en Drive. No se elegirá una automáticamente.')
        if not folders:
            folder = self.api.files().create(body={
                'name': self.profile, 'parents': [root_id],
                'mimeType': 'application/vnd.google-apps.folder',
                'appProperties': {'acs_app': APP_MARKER, 'acs_profile': self.profile}},
                fields='id').execute()
            self.folder_id = folder['id']
        else:
            self.folder_id = folders[0]['id']
        return self.folder_id

    def index(self):
        folder_id = self.folder_id or self.folder()
        files = self.listing("trashed = false and '" + folder_id + "' in parents")
        result = {}
        for item in files:
            name = item.get('name', '')
            if not re.fullmatch(r'[0-9a-f]{32}\.zip', name):
                continue
            if name in result:
                if result[name].get('md5Checksum') != item.get('md5Checksum'):
                    raise SyncError('Existen versiones con el mismo nombre y distinto contenido en Drive.')
                continue
            result[name] = item
        return result

    def download(self, item, destination):
        from googleapiclient.http import MediaIoBaseDownload
        with Path(destination).open('wb') as stream:
            request = self.api.files().get_media(fileId=item['id'])
            download = MediaIoBaseDownload(stream, request)
            done = False
            while not done:
                _, done = download.next_chunk(num_retries=3)

    def upload(self, path):
        from googleapiclient.http import MediaFileUpload
        path = Path(path)
        media = MediaFileUpload(str(path), mimetype='application/zip', resumable=True)
        request = self.api.files().create(body={'name': path.name,
            'parents': [self.folder_id or self.folder()],
            'appProperties': {'acs_app': APP_MARKER}}, media_body=media,
            fields='id,name,md5Checksum')
        response = None
        while response is None:
            _, response = request.next_chunk(num_retries=3)
        return response
