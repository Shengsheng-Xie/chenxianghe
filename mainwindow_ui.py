'''系统主界面的ui实现'''
import os
import sys
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from data_colect_ui import Ui_Form
from analys_ui import Analys
from components import *
from views import TopBar, Tab
import globals

from common.utils import get_abs_path

class MainWindow(QMainWindow):

    switch = pyqtSignal()

    def __init__(self, imformation):
        super(MainWindow,self).__init__()

        self.setWindowTitle("EMG 肌电采集")
        self.setWindowIcon(QIcon(get_abs_path("img/logo.png")))

        screen = QDesktopWidget().screenGeometry()  # @@根据不同的pc分辨率确定系统的size，弹性化
        syswidth = screen.width()
        sysheight = screen.height()

        self.setMinimumSize(syswidth-400, sysheight-200 )
        self.width=syswidth-180
        self.height=sysheight-100
        posx=(syswidth-self.width)//2
        posy=(sysheight-self.height)//2
        self.setGeometry(posx,posy, self.width, self.height)

        self.widget = QWidget(self)
        self.layout = QGridLayout()

        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setHorizontalSpacing(0)
        self.layout.setVerticalSpacing(3)

        #顶栏
        self.top_bar_widget = TopBar(parent=self)
        #边页
        self.tab_widget = Tab(imformation,parent=self)

        # 为了能使TopBar的阴影生效，后添加TopBar
        self.layout.addWidget(self.tab_widget.tab_bar, 1, 0, 1, 1) #边栏
        self.layout.addWidget(self.tab_widget.tab_view, 1, 1, 1, 1) #边页

        self.layout.addWidget(self.top_bar_widget, 0, 0, 1, 2) #顶栏

        self.widget.setLayout(self.layout)
        self.setCentralWidget(self.widget)

        self.top_bar_widget.bind.connect(self.bind_device)

    #关闭时关闭设备连接
    def closeEvent(self, event):
        self.tab_widget.page1.mydevice.close_bind()
        print("关闭连接")


    #连接设备
    def bind_device(self):
        self.tab_widget.page1.mydevice.ready_socket()
        print("建立连接")

    def scale_size(self, width, height, scale_factor):
        return int(width * scale_factor), int(height * scale_factor)


