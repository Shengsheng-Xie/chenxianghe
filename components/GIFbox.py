# import pyttsx3
from PyQt5.QtWidgets import QApplication, QLabel
from PyQt5.QtGui import QMovie
from PyQt5.QtCore import Qt
from PyQt5.QtCore import QSize
from config import *


class ImageBox(QLabel):
    def __init__(self, path):
        super().__init__()
        self.setMinimumSize(1, 1)                     # 允许任意小
        self.setScaledContents(False)                 # 关闭拉伸
        self.setAlignment(Qt.AlignCenter)             # 居中显示

        self.movie = QMovie(path)
        self.movie.setCacheMode(QMovie.CacheAll)      # 缓存所有帧，方便缩放
        self.setMovie(self.movie)

        self.orig_size = QSize()                      # 记录原始 GIF 尺寸
        self.movie.frameChanged.connect(self.on_frame_changed)   # **持续监听每一帧**

    def on_frame_changed(self, frame):
        """每一帧都等比缩放并更新显示"""
        # 第一帧时记录原始尺寸
        if self.orig_size.isEmpty():
            pix = self.movie.currentPixmap()
            if not pix.isNull():
                self.orig_size = pix.size()
        if self.orig_size.isEmpty():
            return

        pix = self.movie.currentPixmap()
        if pix.isNull():
            return

        # 计算目标尺寸：宽度 = 当前控件宽度（固定），高度等比
        target_w = self.width() if self.width() > 0 else self.orig_size.width()
        max_h = self.maximumHeight()

        scaled_h = int(self.orig_size.height() * target_w / self.orig_size.width())
        if max_h > 0 and scaled_h > max_h:
            # 超高时改为按高度缩放
            scaled_h = max_h
            target_w = int(self.orig_size.width() * max_h / self.orig_size.height())

        scaled_pix = pix.scaled(target_w, scaled_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.setPixmap(scaled_pix)

        # 调整控件高度，完整显示缩放后的图像
        self.setFixedHeight(scaled_h)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 尺寸变化时强制刷新一帧（movie 正在播放，下一帧会自动触发）
        if not self.orig_size.isEmpty():
            self.on_frame_changed(0)

    def changeGIF(self, gif_file):
        self.movie.stop()
        self.orig_size = QSize()      # 重置原始尺寸
        self.movie.setFileName(gif_file)
        self.movie.start()

    def play(self):
        self.movie.stop()
        self.movie.start()

    def rewind(self):
        self.movie.stop()
        self.movie.jumpToFrame(0)
        self.movie.stop()

