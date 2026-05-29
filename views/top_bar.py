'''系统顶栏相关控件'''
import os
import subprocess
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QColor
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QAction, QGraphicsDropShadowEffect
from common import TOP_BAR_HEIGHT, get_abs_path
from components import *
from config import CONFIG


class TopBar(QWidget):

    switch = pyqtSignal()
    bind = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.band_widget = BandTextLabel(text='EMG Collect&Analize')
        self.ext_menu = MenuIconButton(icon='menu.png', parent=self)
        self.layout = QHBoxLayout()
        self.top_menu = DropMenu()
        self.__init_ui()

    def __init_ui(self):
        self.layout.addWidget(self.band_widget, alignment=Qt.AlignCenter)
        self.layout.addStretch(1)
        self.layout.addWidget(self.ext_menu, alignment=Qt.AlignCenter)
        self.layout.setContentsMargins(15, 0, 10, 0)
        self.setLayout(self.layout)
        self.setObjectName('top_bar')
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet('''
            #top_bar{
                background-color:#ffffff;
            }
        ''')
        self.setFixedHeight(TOP_BAR_HEIGHT)

        # 给TopBar添加底部阴影
        shadow = QGraphicsDropShadowEffect()
        shadow.setColor(QColor(222, 222, 222))
        shadow.setBlurRadius(8)
        shadow.setOffset(0, 3)
        self.setGraphicsEffect(shadow)

        # self.export_config_action = QAction('export config')
        self.import_config_action = QAction('打开配置')
        self.import_config_action.triggered.connect(self.open_config)
        self.import_config_action.setIcon(QIcon(get_abs_path('static/img/import.svg')))
        # self.import_config_action = QAction('import config')

        self.link_config_action = QAction('连接设备')
        self.link_config_action.triggered.connect(self.bind_device)
        self.link_config_action.setIcon(QIcon(get_abs_path('static/img/check.syg')))

        self.export_config_action = QAction('返回')
        self.export_config_action.triggered.connect(self.back)
        self.export_config_action.setIcon(QIcon(get_abs_path('static/img/export.svg')))

        self.top_menu.addAction(self.import_config_action)
        self.top_menu.addAction(self.link_config_action)
        self.top_menu.addAction(self.export_config_action)
        self.ext_menu.setMenu(self.top_menu)

    def open_config(self):
        subprocess.Popen(get_abs_path("SDK安装包/控制面板/Release/yw-wirlesssdk.exe"))

    def bind_device(self):
        self.bind.emit()

    def back(self):
        self.switch.emit()
