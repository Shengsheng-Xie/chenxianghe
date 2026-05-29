from PyQt5.QtGui import QPalette, QBrush

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

import sys
from PyQt5.QtWidgets import *
from PyQt5.Qt import QPixmap, QPoint, Qt, QPainter, QIcon
from PyQt5 import QtCore, QtGui
from PyQt5.QtGui import QPalette, QColor, QFont
from PyQt5.QtCore import *

from common.utils import get_abs_path

import globals
from PyQt5.QtWidgets import QWidget, QLabel
from PyQt5.QtGui import QPainter, QPixmap, QColor, QFont
from PyQt5.QtCore import Qt
from common.utils import get_abs_path
import globals


class direct_img(QWidget):
    def __init__(self, flag):
        super(direct_img, self).__init__()
        self.flag = flag

        width1, height1 = self.scale_size(300, 200, globals.scale_factor)
        self.setMinimumSize(width1, height1)

        self._background = None
        self.background_visible = False

        self.init_label = QLabel('Muscles with\nincorrect exertion', self)
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        self.init_label.setFont(font)
        self.init_label.setAlignment(Qt.AlignCenter)
        self.init_label.setStyleSheet("color: #333; background: transparent;")
        self.init_label.hide()

    def scale_size(self, width, height, scale_factor):
        return int(width * scale_factor), int(height * scale_factor)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_label_geometry()

    def _update_label_geometry(self):
        if self.init_label:
            self.init_label.setGeometry(0, 0, self.width(), self.height())

    def setBackground(self):
        if self.flag == 1:
            self._background = QPixmap(get_abs_path("./img/img/8channel/1.jpg"))
        else:
            self._background = QPixmap(get_abs_path("./img/img/front.png"))
        self.update()

    def reset_picture(self, number):
        self._background = QPixmap(get_abs_path("./img/img/8channel/{}.jpg".format(number)))
        self.update()

    def paintEvent(self, event):
        if self._background and self.background_visible:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            # 不再填充白色，保持透明，避免遮盖标题
            pixmap = self._background
            if not pixmap.isNull():
                margin = 15  # 控制图像与边框的距离
                target_rect = self.rect().adjusted(margin, margin, -margin, -margin)
                if target_rect.width() <= 0 or target_rect.height() <= 0:
                    target_rect = self.rect()
                scaled = pixmap.scaled(target_rect.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                x = target_rect.x() + (target_rect.width() - scaled.width()) // 2
                y = target_rect.y() + (target_rect.height() - scaled.height()) // 2
                painter.drawPixmap(x, y, scaled)

    def show_background(self):
        self.init_label.hide()
        self.background_visible = True
        self.update()

    def hide_background(self):
        self.background_visible = False
        self.init_label.show()
        self.update()

    def show_label(self):
        self.init_label.show()

    def hide_label(self):
        self.init_label.hide()

    def change_color(self, n, sub):
        if sub < 51 and sub > 10:
            red = int(3.5*sub)+80
            green = int(255-5*sub)+80
            blue = 0
        elif sub >= 51:
            red = 255
            green = 80
            blue = 0
        elif sub <= 10:
            red = 80
            green = 255
            blue = 0
        color = QColor(red,green,blue)
        if n == 1:
            self.innerWidget_1.setStyleSheet("background-color: {};border-radius: 15px".format(color.name()))
        elif n == 2:
            self.innerWidget_2.setStyleSheet("background-color: {};border-radius: 15px".format(color.name()))
        elif n == 3:
            self.innerWidget_3.setStyleSheet("background-color: {};border-radius: 15px".format(color.name()))
        elif n == 4:
            self.innerWidget_4.setStyleSheet("background-color: {};border-radius: 15px".format(color.name()))

    def reset_color(self):
        self.innerWidget_1.setStyleSheet("background-color: green;border-radius: 15px")
        self.innerWidget_2.setStyleSheet("background-color: green;border-radius: 15px")
        self.innerWidget_3.setStyleSheet("background-color: green;border-radius: 15px")
        self.innerWidget_4.setStyleSheet("background-color: green;border-radius: 15px")