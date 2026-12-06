"""Console-style library shared by the Windows and macOS native builds."""
from PySide6.QtCore import Qt,QRectF,QSize
from PySide6.QtGui import QColor,QIcon,QPainter,QPen,QPixmap,QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyledItemDelegate,QStyle,QListWidget

STYLE='''
QWidget{font-family:"Segoe UI","Helvetica Neue",Arial;font-size:14px;color:#303745;background:#f1f3f5}
QLabel#brand{font-size:29px;font-weight:800;letter-spacing:-1px}
QLabel#cloudWord{font-size:9px;font-weight:700;letter-spacing:4px;color:#87909d}
QLabel#heading{font-size:23px;font-weight:700} QLabel#muted{color:#87909d;font-size:12px}
QLabel#emptyTitle{font-size:21px;font-weight:700;color:#455062}
QPushButton{background:white;border:1px solid #e1e5ea;border-radius:10px;padding:11px 16px;min-height:18px}
QPushButton:hover{border-color:#9bd6e5;background:#edf8fc} QPushButton:focus{border-color:#25b7dc}
QPushButton:disabled{color:#a6afbb;background:#e8edf2}
QPushButton#primary{background:#1698ca;color:white;border:0}
QPushButton#addGame{background:#303c4d;color:white;border:0;font-weight:600}
QPushButton#addGame:hover{background:#42516a}
QWidget#filters{background:#e6e9ed;border-radius:11px}
QPushButton#filter{background:transparent;border:0;padding:8px 17px;color:#87909d;border-radius:8px}
QPushButton#filter[active=true]{background:white;color:#313e4e}
QPushButton#account{background:transparent;border:0;font-size:13px;color:#66778a;padding:9px}
QPushButton#utility{background:transparent;border:0;border-radius:19px;padding:8px;min-height:20px}
QPushButton#utility:hover{background:#e2e8ee}
QLineEdit{background:white;border:1px solid #d7dfe8;border-radius:8px;padding:10px}
QListWidget{background:transparent;border:0;outline:0}
QListWidget::item{border:0;padding:0;background:transparent}
QScrollBar:horizontal{height:5px;background:transparent;margin:0 6px}
QScrollBar::handle:horizontal{background:#b9c9d5;min-width:40px;border-radius:2px}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0}
QScrollBar::add-page:horizontal,QScrollBar::sub-page:horizontal{background:transparent}
QDialog{background:#f6f8fa}
QProgressBar{border:0;background:#e5edf2;border-radius:3px;height:5px} QProgressBar::chunk{background:#3da8cb}
QCheckBox{spacing:9px}
'''

PATHS={
 'space':'<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M3 14h18m-5 3h2"/>',
 'settings':'<path d="m9 3-.8 2.4-2.5.5-1.6 2.8 1.7 1.9v2.8l-1.7 1.9 1.6 2.8 2.5.5L9 21h6l.8-2.4 2.5-.5 1.6-2.8-1.7-1.9v-2.8l1.7-1.9-1.6-2.8-2.5-.5L15 3Z"/><circle cx="12" cy="12" r="3"/>',
 'cloud':'<path d="M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19.7 10 4 4 0 0 1 19 18Z"/>',
 'check':'<path d="m5 12 4 4L19 6"/>',
 'plus':'<path d="M12 5v14M5 12h14"/>',
}
def icon(name,color='#87909d',size=24):
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{PATHS[name]}</svg>'
 pix=QPixmap(size*2,size*2);pix.fill(Qt.transparent);p=QPainter(pix);QSvgRenderer(svg.encode()).render(p);p.end();pix.setDevicePixelRatio(2)
 return QIcon(pix)

class CoverDelegate(QStyledItemDelegate):
 def sizeHint(self,option,index):return self.parent().gridSize()
 def paint(self,painter,option,index):
  painter.save();painter.setRenderHint(QPainter.Antialiasing)
  r=option.rect;side=r.width()-22;x=r.x()+7;y=r.y()+7
  selected=bool(option.state & QStyle.State_Selected);hover=bool(option.state & QStyle.State_MouseOver)
  if selected or hover:
   painter.setBrush(Qt.NoBrush);painter.setPen(QPen(QColor('#25b7dc' if selected else '#7fd5e8'),3))
   painter.drawRoundedRect(QRectF(x-5,y-5,side+10,side+10),4,4)
  painter.fillRect(x,y,side,side,QColor('white'))
  pix=index.data(Qt.DecorationRole).pixmap(QSize(side*2,side*2))
  if not pix.isNull():
   fitted=pix.size().scaled(side,side,Qt.KeepAspectRatio)
   painter.drawPixmap(x+(side-fitted.width())//2,y+(side-fitted.height())//2,fitted.width(),fitted.height(),pix)
  local=bool(index.data(Qt.UserRole+1));badge=QRectF(x+side-39,y+side-39,28,28)
  painter.setPen(Qt.NoPen);painter.setBrush(QColor('#f8ffffff'));painter.drawEllipse(badge)
  symbol=icon('check' if local else 'cloud','#4b9d88' if local else '#87909d',16)
  symbol.paint(painter,int(badge.x()+6),int(badge.y()+6),16,16)
  font=QFont(option.font);font.setPixelSize(16);font.setWeight(QFont.Bold);painter.setFont(font)
  painter.setPen(QColor('#1688ad' if selected else '#455062'))
  text=painter.fontMetrics().elidedText(index.data(Qt.DisplayRole),Qt.ElideRight,side)
  painter.drawText(x,y+side+29,text)
  font.setPixelSize(12);font.setWeight(QFont.Normal);painter.setFont(font);painter.setPen(QColor('#939ca8'))
  g=index.data(Qt.UserRole);caption=g.get('region','')+(' · Descargado' if local else ' · En la nube')
  painter.drawText(x,y+side+51,caption.strip(' ·'))
  painter.restore()

class CoverShelf(QListWidget):
 def __init__(self,parent=None):
  super().__init__(parent);self.setViewMode(QListWidget.IconMode);self.setFlow(QListWidget.LeftToRight);self.setWrapping(False)
  self.setMovement(QListWidget.Static);self.setResizeMode(QListWidget.Adjust);self.setSpacing(0)
  self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.setHorizontalScrollMode(QListWidget.ScrollPerPixel)
  self.setMouseTracking(True);self.setItemDelegate(CoverDelegate(self));self.setAccessibleName('Biblioteca de juegos')
  self.adapt_size()
 def adapt_size(self):
  side=max(230,min(308,round(self.width()*.25)))
  self.setGridSize(QSize(side+22,side+85));self.setMinimumHeight(side+100)
 def resizeEvent(self,event):super().resizeEvent(event);self.adapt_size()
