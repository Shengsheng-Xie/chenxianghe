from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget, QPushButton
from PyQt5.QtGui import QMovie
import sys
from common.utils import get_abs_path


class LoadingWindow(QWidget):
    def __init__(self):
        super(LoadingWindow, self).__init__()

        # 创建GUI组件
        self.loading_label = QLabel(self)
        self.loading_label.setAlignment(Qt.AlignCenter)  # 居中显示
        self.loading_label.setMinimumSize(200, 200)  # 设置最小尺寸以确保显示动画
        self.loading_label.setMaximumSize(600,600)
        self.loading_label.setScaledContents(True)  # 图片自适应Label大小

        # 创建布局
        layout = QVBoxLayout()
        layout.addWidget(self.loading_label)
        layout.setAlignment(Qt.AlignCenter)
        self.setLayout(layout)
        self.show_loading()

    def show_loading(self):
        # 显示GIF动画
        # movie = QMovie("img/img/圆环-2.gif")
        movie = QMovie(get_abs_path("img/img/loading5-color-data.gif"))
        self.loading_label.setMovie(movie)
        movie.start()

