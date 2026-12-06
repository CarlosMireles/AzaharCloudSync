"""Native Qt application for Windows and macOS. No webview or embedded emulator."""
import sys,json,shutil,tempfile,traceback,os
from pathlib import Path
from PySide6.QtCore import Qt,QObject,Signal,QThread,Slot,QSize,QLockFile,QTimer
from PySide6.QtGui import QIcon,QPixmap
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QListWidget,QListWidgetItem,QAbstractItemView,QDialog,QLineEdit,QFileDialog,QMessageBox,QCheckBox,QFormLayout,QDialogButtonBox,QProgressBar,QScrollArea)
from paths import root,resources,distribution,credentials,load_config,save_config,default_user_data
from core import SyncError
from service import Service
from games import title_id
import catalog,emulator,requests

from desktop_ui import STYLE,CoverShelf,icon

class Worker(QObject):
 ok=Signal(object);error=Signal(str);status=Signal(str);finished=Signal()
 def __init__(self,fn):super().__init__();self.fn=fn
 @Slot()
 def run(self):
  try:self.ok.emit(self.fn(self.status.emit))
  except Exception as e:self.error.emit(str(e))
  finally:self.finished.emit()

def label(text,kind=None):
 w=QLabel(text);w.setWordWrap(True)
 if kind:w.setObjectName(kind)
 return w

def button(text,callback,primary=False):
 b=QPushButton(text);b.clicked.connect(callback)
 if primary:b.setObjectName('primary')
 return b

class Window(QMainWindow):
 def __init__(self):
  super().__init__();self.config=load_config();self.busy=False;self.jobs=[];self.games=[];self.filter='all';self.mode='library';self.dialogs=[]
  self.setWindowTitle('Azahar Cloud Sync');self.setWindowIcon(QIcon(str(resources()/'assets/logo.png')));self.resize(1150,770);self.setMinimumSize(820,600)
  body=QWidget();self.setCentralWidget(body);v=QVBoxLayout(body);v.setContentsMargins(45,28,45,20);v.setSpacing(28)
  top=QHBoxLayout();top.setSpacing(12);logo=QLabel();logo.setPixmap(QPixmap(str(resources()/'assets/logo.png')).scaled(44,44,Qt.KeepAspectRatio,Qt.SmoothTransformation));top.addWidget(logo)
  brand=QWidget();brand_layout=QVBoxLayout(brand);brand_layout.setContentsMargins(0,0,0,0);brand_layout.setSpacing(0);brand_layout.addWidget(label('azahar','brand'));brand_layout.addWidget(label('CLOUD','cloudWord'));top.addWidget(brand);top.addStretch()
  self.login_button=button('Conectar Google',lambda:self.login());self.login_button.setObjectName('account');self.login_button.setIcon(icon('cloud','#249879'));top.addWidget(self.login_button)
  self.space_button=button('',self.storage);self.space_button.setObjectName('utility');self.space_button.setIcon(icon('space'));self.space_button.setIconSize(QSize(21,21));self.space_button.setToolTip('Espacio');self.space_button.setAccessibleName('Espacio');top.addWidget(self.space_button)
  self.settings_button=button('',self.settings);self.settings_button.setObjectName('utility');self.settings_button.setIcon(icon('settings'));self.settings_button.setIconSize(QSize(21,21));self.settings_button.setToolTip('Ajustes');self.settings_button.setAccessibleName('Ajustes');top.addWidget(self.settings_button);v.addLayout(top)
  self.content=QWidget();self.content_layout=QVBoxLayout(self.content);self.content_layout.setContentsMargins(0,0,0,0);v.addWidget(self.content,1)
  self.progress=QProgressBar();self.progress.setRange(0,0);self.progress.hide();v.addWidget(self.progress)
  self.status=label('Conecta Google Drive para recuperar tu biblioteca. Guarda siempre desde el juego antes de cerrar Azahar.','muted');v.addWidget(self.status)
  self.games=Service(self.config).cache();self.render()
  QTimer.singleShot(100,self.startup)
 def startup(self):
  if list((root()/'sync').rglob('pending.json')):self.status.setText('Hay sesiones pendientes. Conecta Google y pulsa Sincronizar en la ficha del juego. No se ha eliminado ningún guardado.')
  if self.config.get('account_id'):self.run('Recuperando tu biblioteca…',lambda emit:Service(self.config,emit).refresh(),self.loaded)
 def clear(self):
  while self.content_layout.count():
   i=self.content_layout.takeAt(0)
   if i.widget():i.widget().hide();i.widget().deleteLater()
   elif i.layout():
    while i.layout().count():
     j=i.layout().takeAt(0)
     if j.widget():j.widget().deleteLater()
 def run(self,text,fn,done=None):
  if self.busy:return
  self.busy=True;self.job_done=done;self.status.setText(text);self.progress.show();self.login_button.setEnabled(False);self.space_button.setEnabled(False);self.settings_button.setEnabled(False)
  thread=QThread();worker=Worker(fn);worker.moveToThread(thread);pair=(thread,worker);self.jobs.append(pair)
  worker.status.connect(self.status.setText,Qt.QueuedConnection)
  worker.ok.connect(self.job_success,Qt.QueuedConnection)
  worker.error.connect(self.job_failed,Qt.QueuedConnection)
  worker.finished.connect(self.job_finished,Qt.QueuedConnection)
  worker.finished.connect(thread.quit);worker.finished.connect(worker.deleteLater);thread.finished.connect(thread.deleteLater);thread.finished.connect(lambda:self.jobs.remove(pair) if pair in self.jobs else None);thread.started.connect(worker.run);thread.start()
 @Slot(object)
 def job_success(self,value):
  try:
   if self.job_done:self.job_done(value)
   elif isinstance(value,str):self.status.setText(value)
  except Exception as e:self.job_failed(str(e))
 @Slot(str)
 def job_failed(self,message):
  self.status.setText('Operación detenida. '+message);QMessageBox.warning(self,'No se ha completado',message+'\n\nLas copias de seguridad y los guardados pendientes se conservan.')
 @Slot()
 def job_finished(self):
  self.busy=False;self.progress.hide();self.login_button.setEnabled(True);self.space_button.setEnabled(True);self.settings_button.setEnabled(True)
 def loaded(self,games):self.games=games;self.render();self.status.setText('Biblioteca actualizada. '+str(len(games))+' juegos.');self.login_button.setText(self.config.get('account_email','Google conectado'))
 def login(self,force_picker=False):
  if not Path(self.config.get('credentials',str(credentials()))).is_file():
   p,_=QFileDialog.getOpenFileName(self,'Selecciona las credenciales OAuth de escritorio',str(distribution()/'credentials'),'Google OAuth (*.json)')
   if not p:return
   self.config['credentials']=p;save_config(self.config)
  requested=self.config.get('pending_authorize_ids')
  if not requested and (force_picker or not self.config.get('account_id')):requested=self.config.get('authorize_ids')
  if requested and QMessageBox.question(self,'Autorizar biblioteca migrada','Google abrirá un selector para autorizar los elementos pendientes de la migración. Selecciona también las carpetas que aparezcan. El permiso sigue limitado a drive.file. ¿Continuar?')!=QMessageBox.Yes:return
  def work(emit):
   s=Service(self.config,emit);s.connect(True,requested);return s.refresh()
  self.run('Iniciando sesión en Google…',work,self.loaded)
 def render(self):
  self.clear();row=QWidget();h=QHBoxLayout(row);h.setContentsMargins(0,8,0,0)
  filters=QWidget();filters.setObjectName('filters');group=QHBoxLayout(filters);group.setContentsMargins(4,4,4,4);group.setSpacing(3)
  for key,text in [('all','Todos'),('local','Descargados'),('cloud','En la nube')]:
   b=button(text,lambda checked=False,k=key:self.set_filter(k));b.setObjectName('filter');b.setProperty('active',key==self.filter);b.setCheckable(True);b.setChecked(key==self.filter);group.addWidget(b)
  h.addWidget(filters);h.addStretch();add=button('Añadir juego',self.add_dialog);add.setObjectName('addGame');add.setIcon(icon('plus','#ffffff',16));h.addWidget(add);self.content_layout.addWidget(row)
  self.content_layout.addSpacing(65)
  self.list=CoverShelf()
  for g in self.games:
   local=bool(Service(self.config).local_rom(g))
   if (self.filter=='local' and not local) or (self.filter=='cloud' and local):continue
   p=Service(self.config).local(g)/'cover.png';art=QIcon(str(p if p.exists() else resources()/'assets/logo.png'))
   item=QListWidgetItem(art,g['title']);item.setData(Qt.UserRole,g);item.setData(Qt.UserRole+1,local);item.setToolTip(g['title']);self.list.addItem(item)
  self.list.itemClicked.connect(lambda item:self.details(item.data(Qt.UserRole)));self.list.itemActivated.connect(lambda item:self.details(item.data(Qt.UserRole)))
  if self.list.count():
   self.content_layout.addWidget(self.list);self.content_layout.addStretch(1)
  else:
   self.content_layout.addWidget(self.list);self.list.hide()
   empty=QWidget();ev=QVBoxLayout(empty);ev.setSpacing(12)
   art=QLabel();art.setPixmap(icon('cloud','#87b8d6',50).pixmap(50,50));art.setAlignment(Qt.AlignCenter);ev.addWidget(art)
   title=label('Tu próxima partida empieza aquí' if not self.games else 'No hay juegos en este filtro','emptyTitle');title.setAlignment(Qt.AlignCenter);ev.addWidget(title)
   note=label('Conecta Google para recuperar tus juegos y partidas.' if not self.games else 'Prueba con Todos para ver tu biblioteca.','muted');note.setAlignment(Qt.AlignCenter);ev.addWidget(note)
   self.content_layout.addWidget(empty);self.content_layout.addStretch(1)
 def set_filter(self,key):self.filter=key;self.render()
 def dialog(self,title):
  d=QDialog(self);d.setWindowTitle(title);d.resize(560,500);v=QVBoxLayout(d);v.setContentsMargins(26,24,26,24);v.setSpacing(16);v.addWidget(label(title,'heading'));self.dialogs.append(d);d.finished.connect(lambda:self.dialogs.remove(d) if d in self.dialogs else None);return d,v
 def details(self,g):
  if self.busy:return
  d,v=self.dialog(g['title']);p=Service(self.config).local(g)/'cover.png';image=QLabel();image.setPixmap(QPixmap(str(p if p.exists() else resources()/'assets/logo.png')).scaled(180,180,Qt.KeepAspectRatio,Qt.SmoothTransformation));v.addWidget(image)
  v.addWidget(label(g.get('region','')+' · '+('Descargado en este equipo' if Service(self.config).local_rom(g) else 'Disponible en Drive'),'muted'))
  v.addWidget(label('Guarda desde el menú del juego y cierra Azahar. Cloud Sync subirá la partida al terminar. Mantén esta aplicación abierta.'))
  def action(text,fn,done=None):d.accept();self.run(text,fn,done)
  if not g.get('rom'):
   v.addWidget(label('Este guardado está protegido, pero falta vincular la ROM y comprobar su edición.','muted'))
   v.addWidget(button('Vincular mi ROM',lambda:self.bind_dialog(g,d),True))
  else:v.addWidget(button('Jugar en Azahar',lambda:action('Preparando la sesión…',lambda emit:Service(self.config,emit).play(g)),True))
  v.addWidget(button('Sincronizar / reintentar subida',lambda:action('Sincronizando…',lambda emit:Service(self.config,emit).sync(g))))
  v.addWidget(button('Historial y resolución de conflictos',lambda:action('Consultando historial…',lambda emit:Service(self.config,emit).history(g),lambda rows:self.history_dialog(g,rows))))
  v.addWidget(button('Elegir carpeta de partida',lambda:self.choose_save(g)))
  v.addWidget(button('Importar una partida local',lambda:self.import_save(g,d)))
  if Service(self.config).local_rom(g):v.addWidget(button('Liberar espacio',lambda:self.release_game(g,d)))
  v.addWidget(button('Cerrar',d.reject));d.open()
 def choose_save(self,g):
  p=QFileDialog.getExistingDirectory(self,'Carpeta exacta de guardado de '+g['title'])
  if p:self.config.setdefault('save_overrides',{})[g['id']]=p;save_config(self.config)
 def bind_dialog(self,g,d):
  p,_=QFileDialog.getOpenFileName(self,'Selecciona tu ROM de esta misma edición','','Juegos 3DS (*.cci *.cxi *.3ds)')
  if not p:return
  try:tid=title_id(p)
  except Exception as e:QMessageBox.warning(self,'ROM no identificada',str(e));return
  if QMessageBox.question(self,'Confirmar edición',f'Title ID detectado: {tid}\n\n¿Confirmas que esta ROM corresponde a {g["title"]} y a la misma región de la partida? No se sustituirá el guardado original.')!=QMessageBox.Yes:return
  d.accept();self.run('Vinculando ROM…',lambda emit:Service(self.config,emit).bind(g,p),self.loaded)
 def release_game(self,g,d):
  if QMessageBox.question(self,'Liberar espacio','Se eliminará solo la ROM descargada de este equipo. Drive, partidas e historial se conservan. ¿Continuar?')!=QMessageBox.Yes:return
  Service(self.config).release(g);d.accept();self.render();self.status.setText('Copia local del juego eliminada. Tus partidas siguen protegidas.')
 def import_save(self,g,d):
  if not g.get('title_id'):QMessageBox.information(self,'Falta la ROM','Vincula la ROM antes de importar una partida.');return
  p=QFileDialog.getExistingDirectory(self,'Selecciona la carpeta que contiene los archivos de la partida')
  if p and QMessageBox.question(self,'Importar partida','Se aplicará la carpeta elegida como un nuevo avance. La partida local anterior y las versiones de Drive se conservarán. ¿Continuar?')==QMessageBox.Yes:
   d.accept();self.run('Importando partida…',lambda emit:Service(self.config,emit).import_save(g,p))
 def history_dialog(self,g,rows):
  d,v=self.dialog('Historial de '+g['title']);lst=QListWidget()
  for info in rows:
   item=QListWidgetItem(info['created']+' · '+info['device']+'\n'+info['id']);item.setData(Qt.UserRole,info['id']);lst.addItem(item)
  v.addWidget(lst)
  def choose(local=False):
   item=lst.currentItem()
   if not local and not item:return
   if QMessageBox.question(self,'Conservar avance','Se creará una nueva versión con este avance, respaldando la partida local anterior. ¿Continuar?')!=QMessageBox.Yes:return
   sid=None if local else item.data(Qt.UserRole);d.accept();self.run('Aplicando avance…',lambda emit:Service(self.config,emit).resolve(g,sid))
  v.addWidget(button('Restaurar versión seleccionada',choose,True));v.addWidget(button('Conservar y subir mi avance local',lambda:choose(True)));v.addWidget(button('Cerrar',d.reject));d.open()
 def add_dialog(self):
  if self.busy:return
  d,v=self.dialog('Añadir juego');file=QLineEdit();file.setReadOnly(True);query=QLineEdit();title=QLineEdit();region=QLineEdit();region.setPlaceholderText('Región confirmada');lst=QListWidget();keep=QCheckBox('Conservar una copia en este equipo');keep.setChecked(True);picked={'item':None}
  def browse():
   p,_=QFileDialog.getOpenFileName(d,'Selecciona tu ROM','','Juegos 3DS (*.cci *.cxi *.3ds)')
   if not p:return
   try:tid=title_id(p)
   except Exception as e:QMessageBox.warning(d,'No se puede importar',str(e));return
   file.setText(p);query.setText(Path(p).stem);title.setText(Path(p).stem);note.setText('Title ID: '+tid+' · Busca y confirma la edición de la portada.')
  v.addWidget(button('Seleccionar archivo',browse));v.addWidget(file);v.addWidget(query)
  def results(rows):
   lst.clear();picked['item']=None
   for row in rows:
    item=QListWidgetItem(row['title']+' · '+row['region']);item.setData(Qt.UserRole,row);lst.addItem(item)
   if not rows:QMessageBox.information(d,'Sin coincidencias','Puedes corregir la consulta o escribir el título y la región manualmente.')
  v.addWidget(button('Buscar título y carátula online',lambda:self.run('Consultando catálogo…',lambda emit:catalog.search(query.text()),results)));v.addWidget(lst)
  preview=QLabel();v.addWidget(preview)
  def select(item):
   row=item.data(Qt.UserRole);picked['item']=row;title.setText(row['title']);region.setText(row['region'])
   def load(emit):
    r=requests.get(row['cover_url'],timeout=(10,30));r.raise_for_status()
    if len(r.content)>10*1024*1024:raise SyncError('Carátula demasiado grande.')
    return r.content
   def show(b):
    pix=QPixmap();pix.loadFromData(b);preview.setPixmap(pix.scaled(100,100,Qt.KeepAspectRatio,Qt.SmoothTransformation))
   self.run('Cargando carátula…',load,show)
  lst.itemClicked.connect(select)
  v.addWidget(label('Título y región (confirma la edición)'));v.addWidget(title);v.addWidget(region);v.addWidget(keep);note=label('La ROM identifica el juego. La carátula se confirma por separado.','muted');v.addWidget(note)
  def add():
   if not file.text() or not title.text().strip() or not region.text().strip():QMessageBox.information(d,'Faltan datos','Selecciona la ROM y confirma título y región.');return
   path=file.text();name=title.text().strip();reg=region.text().strip();local=keep.isChecked();selected=picked['item'];d.accept()
   def work(emit):
    with tempfile.TemporaryDirectory() as tmp:
     cover=None
     if selected:
      r=requests.get(selected['cover_url'],timeout=(10,30));r.raise_for_status()
      if len(r.content)>10*1024*1024:raise SyncError('Carátula demasiado grande.')
      cover=Path(tmp)/'cover.png';cover.write_bytes(r.content)
     return Service(self.config,emit).add(path,name,reg,cover,local)
   self.run('Subiendo el juego a Drive…',work,self.loaded)
  v.addWidget(button('Añadir a mi biblioteca',add,True));v.addWidget(button('Cancelar',d.reject));d.resize(600,800);d.open()
 def storage(self):
  if self.busy:return
  self.clear();self.content_layout.addWidget(label('Tu espacio, a tu ritmo','heading'));self.content_layout.addWidget(button('Volver a la biblioteca',self.render))
  scroll=QScrollArea();scroll.setWidgetResizable(True);container=QWidget();layout=QVBoxLayout(container);total=0
  for g in self.games:
   rom=Service(self.config).local_rom(g)
   if not rom:continue
   size=rom.stat().st_size;total+=size;row=QWidget();h=QHBoxLayout(row);image=QLabel();p=Service(self.config).local(g)/'cover.png';image.setPixmap(QPixmap(str(p if p.exists() else resources()/'assets/logo.png')).scaled(90,90,Qt.KeepAspectRatio,Qt.SmoothTransformation));h.addWidget(image);h.addWidget(label(g['title']+'\n'+f'{size/1024**3:.2f} GB'));h.addStretch();h.addWidget(button('Liberar espacio',lambda checked=False,game=g:self.release_from_storage(game)));layout.addWidget(row)
  layout.addStretch();scroll.setWidget(container);self.content_layout.addWidget(label(f'{total/1024**3:.2f} GB en juegos descargados. Las partidas se conservan al liberar espacio.','muted'));self.content_layout.addWidget(scroll)
 def release_from_storage(self,g):
  if QMessageBox.question(self,'Liberar espacio','¿Eliminar solo la copia local de '+g['title']+'? Las partidas y Drive se conservan.')==QMessageBox.Yes:Service(self.config).release(g);self.storage()
 def settings(self):
  if self.busy:return
  d,v=self.dialog('Preparar Cloud Sync');v.addWidget(label('1. Conecta Google. 2. Instala Azahar. 3. Recupera tu biblioteca.','muted'))
  v.addWidget(button('Seleccionar JSON OAuth',lambda:self.choose_credentials()))
  v.addWidget(button('Importar configuración de migración',lambda:self.import_settings()))
  v.addWidget(button('Autorizar archivos de la biblioteca',lambda:(d.accept(),self.login(True))))
  v.addWidget(button('Actualizar biblioteca',lambda:(d.accept(),self.run('Actualizando biblioteca…',lambda emit:Service(self.config,emit).refresh(),self.loaded))))
  auto=QCheckBox('Actualizar Azahar automáticamente antes de jugar');auto.setChecked(self.config.get('auto_update',True));v.addWidget(auto)
  def install():
   self.config['auto_update']=auto.isChecked();save_config(self.config);d.accept();self.run('Preparando Azahar…',lambda emit:'Azahar '+emulator.install(self.config,progress=emit)+' instalado. Se conserva la versión anterior.')
  v.addWidget(button('Descargar / actualizar Azahar oficial',install,True))
  if self.config.get('previous_emulator'):
   def rollback():
    emulator.ensure_closed();self.config['emulator'],self.config['previous_emulator']=self.config['previous_emulator'],self.config.get('emulator');self.config['emulator_version']='restaurada';self.config['auto_update']=False;save_config(self.config);d.accept();self.status.setText('Versión anterior restaurada. Actualizaciones automáticas desactivadas.')
   v.addWidget(button('Volver a la versión anterior',rollback))
  v.addWidget(button('Elegir Azahar ya instalado',self.choose_emulator));v.addWidget(button('Elegir carpeta de datos de Azahar',self.choose_data));v.addWidget(label('Esta ruta debe ser la que utiliza Azahar. Seleccionarla aquí no cambia la configuración del emulador.','muted'));v.addWidget(label('Datos de Azahar: '+self.config.get('user_data',str(default_user_data())),'muted'))
  def close():self.config['auto_update']=auto.isChecked();save_config(self.config);d.accept()
  v.addWidget(button('Guardar ajustes',close));d.open()
 def choose_credentials(self):
  p,_=QFileDialog.getOpenFileName(self,'JSON OAuth de escritorio','','JSON (*.json)')
  if p:self.config['credentials']=p;save_config(self.config)
 def choose_emulator(self):
  if sys.platform=='darwin':p=QFileDialog.getExistingDirectory(self,'Selecciona Azahar.app','/Applications',QFileDialog.ShowDirsOnly|QFileDialog.DontResolveSymlinks)
  else:p,_=QFileDialog.getOpenFileName(self,'Selecciona azahar.exe','','Azahar (*.exe)')
  if p:self.config['emulator']=p;save_config(self.config)
 def choose_data(self):
  p=QFileDialog.getExistingDirectory(self,'Carpeta de datos de Azahar',str(default_user_data()))
  if p:self.config['user_data']=p;save_config(self.config)
 def import_settings(self):
  p,_=QFileDialog.getOpenFileName(self,'Configuración de migración',str(distribution()),'JSON (*.json)')
  if not p:return
  try:
   data=json.loads(Path(p).read_text('utf-8'));from library import valid_id
   valid_id(data['root_id']);ids=[valid_id(x) for x in data.get('authorize_ids',[])]
   if self.config.get('root_id') and self.config['root_id']!=data['root_id']:raise SyncError('Ya hay otra biblioteca configurada. Usa un perfil de datos separado.')
   self.config['root_id']=data['root_id'];self.config['authorize_ids']=ids;save_config(self.config);self.status.setText('Migración seleccionada. Conecta Google para autorizar los archivos existentes.')
  except Exception as e:QMessageBox.warning(self,'Configuración inválida',str(e))
 def closeEvent(self,event):
  if self.busy:QMessageBox.information(self,'Operación en curso','Mantén Cloud Sync abierto hasta cerrar Azahar y terminar la sincronización.');event.ignore()
  else:event.accept()

def acquire_instance(directory,lock_factory=QLockFile):
 """Use a Qt-only lock, independent of the legacy v0.3 OS-lock file."""
 directory=Path(directory)
 try:directory.mkdir(parents=True,exist_ok=True)
 except OSError as exc:raise SyncError('No se puede escribir en la carpeta de datos: '+str(directory)) from exc
 lock=lock_factory(str(directory/'instance-v2.lock'))
 # PID/name checks detect crashed owners. Never expire an active long game session by age.
 lock.setStaleLockTime(0)
 if lock.tryLock(0):return lock
 if lock.error()==QLockFile.PermissionError:
  raise SyncError('No hay permisos para crear el bloqueo en '+str(directory)+'. Comprueba los permisos de esta carpeta.')
 if lock.error()==QLockFile.LockFailedError:
  pid,host,name=lock.getLockInfo()
  if pid>0:
   raise SyncError(f'Cloud Sync ya está abierto (proceso {pid}). Busca su ventana o comprueba ese proceso en Monitor de Actividad / Administrador de tareas.')
  raise SyncError('No se ha podido validar el bloqueo de Cloud Sync: '+str(directory/'instance-v2.lock')+'. No se puede afirmar que la aplicación esté abierta. Cierra las instancias existentes y revisa ese archivo.')
 raise SyncError('No se puede crear el bloqueo de Cloud Sync en '+str(directory)+'. Revisa el espacio disponible y los permisos.')

def main():
 app=QApplication(sys.argv);app.setApplicationName('AzaharCloudSync');app.setStyle('Fusion');app.setStyleSheet(STYLE)
 try:lock=acquire_instance(root())
 except SyncError as exc:QMessageBox.warning(None,'No se puede iniciar Cloud Sync',str(exc));return 1
 try:
  window=Window();window.show();return app.exec()
 finally:lock.unlock()

if __name__=='__main__':
 if '--self-test' in sys.argv:
  application=QApplication([]);application.setApplicationName('AzaharCloudSync');instance=acquire_instance(root());window=Window()
  assert not window.windowIcon().isNull(), 'Packaged application icon missing'
  QTimer.singleShot(0,application.quit)
  try:code=application.exec()
  finally:instance.unlock()
  sys.exit(code)
 sys.exit(main())
