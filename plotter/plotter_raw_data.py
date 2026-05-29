from PyQt5.QtGui import QFont

from PyQt5.QtWidgets import *
import pyqtgraph as pg
import numpy as np

from common import CHANNEL_CURVE_COLORS, get_plot_font, MAX_TIME_WINDOW
from config import CONFIG


class pgplot(QWidget):

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout()

        self.curve = []

        self.plt = pg.PlotWidget()
        # self.setCentralWidget(plt)

        self.plt.setBackground('w')
        self.plt.setTitle('emg')

        # 自定义坐标轴标签
        self.plt.setLabel('bottom', "time")
        self.plt.setLabel('left', "emg")

        # 设置网格线
        self.plt.hideButtons()
        self.plt.showGrid(x=True, y=True, alpha=0.2)

        self.plt.getAxis('left').setStyle(tickFont=get_plot_font())
        self.plt.getAxis('left').setWidth(60)
        self.plt.getAxis('left').setPen(color='#ffffff')

        y_axis = self.plt.getAxis("left")
        y_ticks = [(500, "emg1"),
                   (1500, "emg2"),
                   (2500, "emg3"),
                   (3500, "emg4"),
                   (4500, "emg5"),
                   (5500, "emg6"),
                   (6500, "emg7"),
                   (7500, "emg8")]
        y_axis.setTicks([y_ticks])

        self.xrange = np.array([0.,5.])

        self.plt.setXRange(*self.xrange, padding=0.02)
        self.plt.setYRange(0,8000, padding=0.02)

        self.plt.getAxis('bottom').setStyle(tickTextOffset=10, tickFont=get_plot_font())
        self.plt.getAxis('bottom').setHeight(50)

        self.__set_channel_curves()

        layout.addWidget(self.plt)
        self.setLayout(layout)

    def __set_channel_curves(self):
        for i in range(8):
            self.curve.append(
                pg.PlotDataItem(pen=pg.mkPen(color=CHANNEL_CURVE_COLORS[i % len(CHANNEL_CURVE_COLORS)], width=2)))
            self.plt.addItem(self.curve[i])
            print(i)

    def setX(self, min, max):
        self.plt.setXRange(min,max)

    def plot_data(self, x, y):
        # self.plt.clear()
        # 计算新的x轴范围
        # x_range = np.array([x.min(), x.max()])
        # if x_range[1] > self.plt.viewRange()[0][1]-0.3:
        #     self.xrange += (x_range[1] - x_range[0])
        # self.setX(*self.xrange)
        # print(self.xrange)

        # for item in range(y.shape[1]):
        #     # pen = pg.mkPen(color=item, width=2)  # 创建画笔对象，设置颜色和粗细
        #     pen = pg.mkPen(color=CHANNEL_CURVE_COLORS[item % len(CHANNEL_CURVE_COLORS)], width=2)
        #     print('plot')
        #     self.plt.plot(x, y[:,item] + 500 + (7 - item) * 1000, pen = pen)
        for item in range(y.shape[1]):
            self.curve[item].setData(x, y[:, item] + 500 + (7 - item) * 1000)  # 设置曲线数据

    def clear_plot(self):
        # 清空画布
        self.plt.clear()

        # 还原 x 轴范围
        self.xrange = np.array([0., 5.])
        self.setX(*self.xrange)
