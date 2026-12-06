import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication,QPushButton
from desktop_ui import CoverShelf

@pytest.fixture(scope='module')
def qtapp():
 return QApplication.instance() or QApplication([])

def test_library_uses_one_horizontal_shelf(qtapp):
 shelf=CoverShelf();shelf.resize(1000,420);shelf.show();qtapp.processEvents()
 assert not shelf.isWrapping()
 assert shelf.flow()==CoverShelf.LeftToRight
 assert shelf.verticalScrollBarPolicy()==Qt.ScrollBarAlwaysOff
 assert shelf.gridSize().width()>=252
 shelf.close()

def test_migrated_library_renders_and_filters_without_a_rom(qtapp,tmp_path,monkeypatch):
 import app
 monkeypatch.setenv('ACS_DATA_DIR',str(tmp_path));monkeypatch.setattr(app.QTimer,'singleShot',lambda *args:None)
 window=app.Window()
 window.games=[{'id':'legacy-example','title':'Example game','rom':None,'region':'EUR'}]
 window.render();window.show();qtapp.processEvents()
 assert window.list.count()==1
 assert window.list.item(0).text()=='Example game'
 assert {b.text() for b in window.findChildren(QPushButton) if b.objectName()=='filter'}=={'Todos','Descargados','En la nube'}
 window.set_filter('local');qtapp.processEvents();assert window.list.count()==0
 window.set_filter('cloud');qtapp.processEvents();assert window.list.count()==1
 window.close()
