from PyQt5.QtWidgets import *
import pyqtgraph as pg
import numpy as np

from common import CHANNEL_CURVE_COLORS, get_plot_font, MAX_TIME_WINDOW
from config import CONFIG


class pgplot_bar(QWidget):

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout()

        self.plt = pg.PlotWidget()
        # self.setCentralWidget(plt)

        self.plt.setBackground('w')
        self.plt.setTitle('emg')

        # 设置网格线
        self.plt.hideButtons()
        self.plt.showGrid(x=False, y=False, alpha=0.2)

        self.plt.getAxis('left').setStyle(tickTextOffset=20, tickLength=0, tickFont=get_plot_font())
        self.plt.getAxis('left').setWidth(60)
        self.plt.getAxis('left').setPen(color='#ffffff')

        self.plt.setYRange(0,10, padding=0.02)

        self.plt.getAxis('bottom').setStyle(tickTextOffset=10, tickFont=get_plot_font())
        self.plt.getAxis('bottom').setHeight(50)

        layout.addWidget(self.plt)
        self.setLayout(layout)

    def setX(self, min, max):
        self.plt.setXRange(min,max)

    def plot_data(self, x, y):
        # self.plt.clear()
        # 计算新的x轴范围
        bg = pg.BarGraphItem(x=x, height=y, width=0.5, brush='r')
        self.plt.addItem(bg)

    def clear_plot(self):
        # 清空画布
        self.plt.clear()

        # 还原 x 轴范围
        self.xrange = np.array([0., 1.])
        self.setX(*self.xrange)
