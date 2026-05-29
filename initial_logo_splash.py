from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import Qt
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
# from PyQt5 import QtSvg
import time
import sys
#重写QSplashScreen类
class MySplashScreen(QSplashScreen):
    # 鼠标点击事件
    def mousePressEvent(self, event):
        print('a')
        pass

    def load_svg(self, svg_file):
        # 将 SVG 图像小部件设置为 QSplashScreen 的窗口
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        pixmap = QPixmap(svg_file.size())
        pixmap.fill(Qt.transparent)
        svg_file.render(pixmap)

        self.setPixmap(pixmap)