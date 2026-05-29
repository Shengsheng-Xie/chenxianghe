import multiprocessing
from init_to_mainwindow_controller import Controller
import sys
from PyQt5.QtWidgets import *
from PyQt5.Qt import QPixmap, QPoint, Qt, QPainter, QIcon
from PyQt5 import QtCore, QtGui
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import *
import os
import globals
from initial_logo_splash import MySplashScreen
import time
from PyQt5.QtGui import QFontDatabase
from common import get_abs_path

os.environ['KMP_DUPLICATE_LIB_OK']='True'
extra = {
    'font_size': '20px'
}

if __name__ == '__main__':
    app = QApplication(sys.argv)    # qt对象
    globals.initialize_scale_factor()   # 初始化全局缩放因子

    # app.setStyleSheet(qdarkstyle.load_stylesheet(qt_api='pyqt5'))
    # apply_stylesheet(app, theme='light_blue.xml', extra = extra)
    QFontDatabase.addApplicationFont(get_abs_path('static/fonts/Baloo2-Regular.ttf'))   # 添加字体文件
    QFontDatabase.addApplicationFont(get_abs_path('static/fonts/Goldman-Regular.ttf'))
    QFontDatabase.addApplicationFont(get_abs_path('static/fonts/ChillDuanSans_Regular.otf'))

    # 设置启动界面
    splash = MySplashScreen()
    # 设置背景图片
    splash.setPixmap(QPixmap(get_abs_path('img/img/logo.png')))
    # 显示启动界面
    splash.show()


    # 处理主进程事件
    app.processEvents()
    time.sleep(1.5)

    my_controller = Controller()
    my_controller.show_main_ui()
    # 隐藏启动界面
    splash.finish(my_controller.main_ui)
    splash.deleteLater()

    app.exec_()

