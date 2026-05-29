'''结果分析界面'''
import os

import matplotlib
matplotlib.use("Agg")

from PyQt5.QtCore import Qt, QPropertyAnimation, QPoint, pyqtSignal
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import torch
from matplotlib import gridspec
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.font_manager import FontProperties
from scipy.spatial import ConvexHull
from sklearn.neighbors import KernelDensity
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from scipy.fftpack import fft
import lightgbm as lgb
import numpy as np
import seaborn as sns

from components import InputComboBox
from components.buttons import LeftButton, RightButton
from components.texts import *
from components.score import RoundProgress
from components.muscle_direct_img import direct_img
from matplotlib.patches import Polygon
from sklearn.linear_model import LinearRegression
from mne_connectivity.viz import plot_connectivity_circle
import pyqtgraph as pg
import globals

from common import get_abs_path
from GCN import *


class TabView(QTabWidget):
    """左右滑动切换页"""

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.__init_ui()

    def __init_ui(self):
        self.setObjectName('tab_widget')
        self.setStyleSheet('''
        #tab_widget{
            background-color: #ffffff;
        }
        QTabWidget::pane {
            border: none;
            background: #ffffff;
        }
        QTabBar::tab {
            background: transparent;
            color: #333333;
        }
        ''')

    def paintEvent(self, a0: QPaintEvent) -> None:
        opt = QStyleOption()
        opt.initFrom(self)
        painter = QPainter(self)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_Widget, opt, painter, self)


class Tab_analys:
    """根据画布建立滑动窗口的类，其实例在Analysis中"""

    def __init__(self, title_widget, adj_canvas, analys_connect_canvas, static_canvas,
                 dynamic_canvas, wave_Widget, cv_canvas1, cv_canvas2, std_canvas, parent=None):
        super().__init__()

        self.tab_view = TabView(parent=parent)
        self.names = [' Muscle Situation Analysis ', ' Electromyography Analysis ']
        self.title_widget = title_widget

        # =========================
        # 第1页：肌肉情况分析
        # =========================
        self.page1 = QWidget()
        self.page1.setObjectName("page1")
        self.page1.setAttribute(Qt.WA_StyledBackground, True)
        self.page1.setStyleSheet("""
            QWidget#page1 {
                background-color: #F9FAFB;
            }
        """)
        layout1 = QVBoxLayout(self.page1)
        layout1.setContentsMargins(12, 12, 12, 12)
        layout1.setSpacing(12)

        # 上方主图
        card_cv1 = self._make_card(
            cv_canvas1,
            "EMG运动轨迹",
            "展示当前动作轨迹与正常轨迹的对比，用于观察动作是否偏离标准模式。"
        )

        # 下方三张图：统一大小
        bottom_card_size = (360, 330)

        card_cv2 = self._make_card(
            cv_canvas2,
            "异常肌肉提示",
            "显示当前动作中更可能异常的肌肉区域，便于快速定位问题肌群。",
            fixed_card_size=bottom_card_size,
            center_widget=True,
            widget_max_width=280
        )
        card_adj = self._make_card(
            adj_canvas,
            "肌肉关系矩阵",
            "展示各肌肉之间的相似度关系，用于分析肌肉协同激活情况。",
            fixed_card_size=bottom_card_size
        )
        card_connect = self._make_card(
            analys_connect_canvas,
            "肌肉连接图",
            "从网络连接角度呈现肌肉耦合关系，辅助理解肌肉协同模式。",
            fixed_card_size=bottom_card_size
        )

        layout1.addWidget(card_cv1, 4)

        bottom_grid = QGridLayout()
        bottom_grid.setContentsMargins(0, 0, 0, 0)
        bottom_grid.setHorizontalSpacing(12)
        bottom_grid.setVerticalSpacing(12)

        bottom_grid.addWidget(card_cv2, 0, 0, Qt.AlignCenter)
        bottom_grid.addWidget(card_adj, 0, 1, Qt.AlignCenter)
        bottom_grid.addWidget(card_connect, 0, 2, Qt.AlignCenter)

        bottom_grid.setColumnStretch(0, 1)
        bottom_grid.setColumnStretch(1, 1)
        bottom_grid.setColumnStretch(2, 1)

        layout1.addLayout(bottom_grid, 2)

        self.tab_num = 0
        self.current_tab_index = 0

        # =========================
        # 第2页：肌电分析
        # =========================
        self.page2 = QWidget()
        self.page2.setObjectName("page2")
        self.page2.setAttribute(Qt.WA_StyledBackground, True)
        self.page2.setStyleSheet("""
            QWidget#page2 {
                background-color: #F9FAFB;
            }
        """)
        layout2 = QVBoxLayout(self.page2)
        layout2.setContentsMargins(12, 12, 12, 12)
        layout2.setSpacing(12)

        grid2 = QGridLayout()
        grid2.setContentsMargins(0, 0, 0, 0)
        grid2.setHorizontalSpacing(12)
        grid2.setVerticalSpacing(12)

        card_wave = self._make_card(
            wave_Widget,
            "原始肌电波形",
            "查看8通道时域波形变化，用于分析信号幅值、波动和放电特征。"
        )
        card_fft = self._make_card(
            dynamic_canvas,
            "频谱图（FFT）",
            "查看各通道频率成分分布，便于分析不同频段的能量情况。"
        )
        card_static = self._make_card(
            static_canvas,
            "动作轨迹图",
            "对比当前动作轨迹与正常轨迹，用于评估动作是否规范。"
        )
        card_std = self._make_card(
            std_canvas,
            "滑动标准差",
            "反映信号波动与稳定性，便于发现异常抖动或不稳定状态。"
        )

        grid2.addWidget(card_wave, 0, 0)
        grid2.addWidget(card_fft, 0, 1)
        grid2.addWidget(card_static, 1, 0)
        grid2.addWidget(card_std, 1, 1)

        grid2.setColumnStretch(0, 1)
        grid2.setColumnStretch(1, 1)
        grid2.setRowStretch(0, 1)
        grid2.setRowStretch(1, 1)

        layout2.addLayout(grid2)

        # 左右切换按钮
        width, _ = globals.scale_size(40, 40)
        self.button1 = LeftButton(width)
        self.button2 = RightButton(width)
        self.button1.clicked.connect(self.__on_switch_tab_left)
        self.button2.clicked.connect(self.__on_switch_tab_right)

        self.__init_ui()

    def _make_card(self, widget, title, caption, fixed_card_size=None, center_widget=False, widget_max_width=None):
        """统一卡片样式：标题 + 画布 + 说明"""
        card = QFrame()
        card.setObjectName("canvasCard")
        card.setAttribute(Qt.WA_StyledBackground, True)
        card.setStyleSheet("""
            QFrame#canvasCard {
                background: #FFFFFF;
                border: 1px solid #D9E1EA;
                border-radius: 14px;
            }
            QLabel#canvasTitle {
                background: transparent;
                color: #111827;
                font-size: 15px;
                font-weight: 700;
                padding: 4px 4px 2px 4px;
            }
            QLabel#canvasCaption {
                background: transparent;
                color: #6B7280;
                font-size: 12px;
                padding: 2px 8px 8px 8px;
            }
        """)

        if fixed_card_size is not None:
            card.setFixedSize(fixed_card_size[0], fixed_card_size[1])

        layout = QVBoxLayout(card)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setObjectName("canvasTitle")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setWordWrap(True)
        layout.addWidget(title_label, 0)

        if hasattr(widget, "figure"):
            try:
                widget.figure.set_facecolor("white")
            except Exception:
                pass

        try:
            widget.setStyleSheet("background-color: white;")
        except Exception:
            pass

        if widget_max_width is not None:
            try:
                widget.setMaximumWidth(widget_max_width)
            except Exception:
                pass

        if center_widget:
            widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            wrapper = QWidget()
            wrapper.setStyleSheet("background: transparent;")
            wrapper_layout = QHBoxLayout(wrapper)
            wrapper_layout.setContentsMargins(0, 0, 0, 0)
            wrapper_layout.setSpacing(0)
            wrapper_layout.addStretch(1)
            wrapper_layout.addWidget(widget, 0, Qt.AlignCenter)
            wrapper_layout.addStretch(1)
            layout.addWidget(wrapper, 1, Qt.AlignCenter)
        else:
            widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            layout.addWidget(widget, 1)

        caption_label = QLabel(caption)
        caption_label.setObjectName("canvasCaption")
        caption_label.setAlignment(Qt.AlignCenter)
        caption_label.setWordWrap(True)
        layout.addWidget(caption_label, 0)

        return card

    def __init_ui(self):
        self.__add_tab(self.page1, 'config', 'config.png', 'config-w.png')
        self.__add_tab(self.page2, 'vis', 'vis.png', 'vis-w.png')
        self.tab_view.setCurrentIndex(self.current_tab_index)
        self.title_widget.setText(self.names[self.current_tab_index % self.tab_num])

    def __add_tab(self, tab, tab_name, tab_icon, tab_icon_slt):
        self.tab_view.addTab(tab, tab_name)
        self.tab_num = self.tab_num + 1

    def __on_switch_tab_left(self):
        self.current_tab_index -= 1
        self.tab_view.setCurrentIndex(self.current_tab_index % self.tab_num)
        self.title_widget.setText(self.names[self.current_tab_index % self.tab_num])

    def __on_switch_tab_right(self):
        self.current_tab_index += 1
        self.tab_view.setCurrentIndex(self.current_tab_index % self.tab_num)
        self.title_widget.setText(self.names[self.current_tab_index % self.tab_num])

    def animate_slide(self, current_widget):
        anim = QPropertyAnimation(current_widget, b"pos")
        anim.setDuration(5000)
        anim.setStartValue(QPoint(0, 0))
        anim.setEndValue(QPoint(100, 0))
        anim.start()


class Analys(QWidget):
    """分析界面的类，其实例在Tab类中"""
    updateAnalysis = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.first = True
        self.first2 = True
        self.first_cv = True
        self.myfont = FontProperties(fname=get_abs_path('static/fonts/Baloo2-Regular.ttf'), size=12)

        # =========================
        # 选择评估范式的下拉框
        # =========================
        self.cb = InputComboBox()
        cb_label = TextLabel("paradigm")
        width1, height1 = globals.scale_size(100, 30)
        self.cb.setFixedSize(width1, height1)
        self.cb.activated.connect(self.emit_current_text_changed)

        cb_widget = QWidget()
        cb_widget.setStyleSheet("background: transparent;")
        layout_cb = QHBoxLayout()
        layout_cb.addStretch(1)
        layout_cb.addWidget(cb_label)
        layout_cb.addWidget(self.cb)
        layout_cb.addStretch(1)
        layout_cb.setAlignment(Qt.AlignCenter)
        cb_widget.setLayout(layout_cb)

        # =========================
        # 分数可视化对象
        # =========================
        width1, height1 = globals.scale_size(250, 100)
        self.score = RoundProgress(width1)

        # =========================
        # 分数label
        # =========================
        self.w_scorelabel = QWidget()
        self.w_scorelabel.setStyleSheet("background: transparent;")
        layout_row = QHBoxLayout()
        score_label = ScoreLabel('YOUR SCORE')
        width1, height1 = globals.scale_size(180, 40)
        score_label.setMinimumSize(width1, height1)
        score_label.setAlignment(Qt.AlignCenter)
        layout_row.addStretch(1)
        layout_row.addWidget(score_label)
        layout_row.addStretch(1)
        self.w_scorelabel.setLayout(layout_row)

        # =========================
        # 余弦相似度矩阵的canvas
        # =========================
        adj_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        adj_canvas.figure.set_facecolor('white')
        self._adj_ax = adj_canvas.figure.subplots()
        self._adj_ax.figure.subplots_adjust(left=0.1, right=0.95, top=0.98, bottom=0.1)
        adj_canvas.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        width1, height1 = globals.scale_size(100, 100)
        adj_canvas.setMinimumSize(width1, height1)
        adj_canvas.setStyleSheet("background-color: white;")

        # =========================
        # connectivity矩阵
        # =========================
        self.analys_connect_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self.analys_connect_canvas.figure.set_facecolor('white')
        self._connect_ax = self.analys_connect_canvas.figure.add_subplot(111, polar=True)
        self._connect_ax.figure.subplots_adjust(left=0.1, right=0.95, top=0.98, bottom=0.1)
        self.analys_connect_canvas.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        width1, height1 = globals.scale_size(100, 100)
        self.analys_connect_canvas.setMinimumSize(width1, height1)
        self.analys_connect_canvas.setStyleSheet("background-color: white;")

        # =========================
        # 绘制静态模型推理轨迹
        # =========================
        self.static_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self.static_canvas.figure.set_facecolor('white')
        self._static_ax = self.static_canvas.figure.subplots()
        width1, height1 = globals.scale_size(500, 300)
        self.static_canvas.setMinimumSize(width1, height1)
        self.static_canvas.setStyleSheet("background-color: white;")

        # =========================
        # 绘制滑动窗口标准差
        # =========================
        self.std_canvas = FigureCanvas(Figure(figsize=(4, 3)))
        self.std_canvas.figure.set_facecolor('white')
        self._std_ax = self.std_canvas.figure.subplots()
        self._std_ax.figure.subplots_adjust(left=0.10, right=0.98, top=0.86, bottom=0.24)
        width1, height1 = globals.scale_size(420, 220)
        self.std_canvas.setMinimumSize(width1, height1)
        self.std_canvas.setMaximumHeight(height1 + 10)
        self.std_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.std_canvas.setStyleSheet("background-color: white;")

        # =========================
        # 绘制波形图和频谱图的画布
        # =========================
        self.graphWidget = pg.PlotWidget()
        self.graphWidget.setBackground('w')
        self.graphWidget.setTitle("Oscillogram of Raw Data", fontproperties=self.myfont, color='black')
        self.graphWidget.setYRange(0, 8000, padding=0)
        self.graphWidget.setXRange(0, 4000, padding=0)
        y_ticks = [500, 1500, 2500, 3500, 4500, 5500, 6500, 7500]
        y_tick_labels = ['emg8', 'emg7', 'emg6', 'emg5', 'emg4', 'emg3', 'emg2', 'emg1']
        self.graphWidget.getAxis('left').setTicks([list(zip(y_ticks, y_tick_labels))])
        self.graphWidget.getAxis('left').setPen(pg.mkPen(color='black', width=2))
        self.graphWidget.getAxis('bottom').setPen(pg.mkPen(color='black', width=2))

        self.graphWidget.showAxis('right', True)
        self.graphWidget.getAxis('right').setTicks([])
        self.graphWidget.getAxis('right').setPen(pg.mkPen(color='black', width=2))
        self.graphWidget.showAxis('top', True)
        self.graphWidget.getAxis('top').setTicks([])
        self.graphWidget.getAxis('top').setPen(pg.mkPen(color='black', width=2))

        self.curves = []
        for i in range(8):
            curve = self.graphWidget.plot(pen=pg.mkPen(color=(i, 8), width=1))
            self.curves.append(curve)

        width1, height1 = globals.scale_size(300, 230)
        self.graphWidget.setMinimumSize(width1, height1)
        self.graphWidget.setMaximumHeight(height1)

        # 频谱图：这里必须初始化 self.dynamic_canvas
        self.dynamic_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self.dynamic_canvas.figure.set_facecolor('white')
        self.ax2 = self.dynamic_canvas.figure.subplots()

        # 让图稍微高一点，避免和卡片下方文字太贴近
        self.ax2.figure.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.22)

        width1, height1 = globals.scale_size(300, 320)
        self.dynamic_canvas.setMinimumSize(width1, height1)
        self.dynamic_canvas.setStyleSheet("background-color: white;")

        # =========================
        # 绘制cv-肌肉情况的画布
        # =========================
        self.cv_canvas1 = FigureCanvas(Figure(figsize=(4, 4)))
        self.cv_canvas1.figure.set_facecolor('white')
        self._cv_ax = self.cv_canvas1.figure.subplots()
        self._cv_ax.figure.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.28)
        self._cv_ax.set_xlim(0, 100)
        self._cv_ax.set_ylim(0, 100)
        self._cv_ax.set_title('Visualization of Real Trajectory', fontproperties=self.myfont)
        width1, height1 = globals.scale_size(600, 390)
        self.cv_canvas1.setMinimumSize(width1, height1)
        self.cv_canvas1.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.cv_canvas1.setStyleSheet("background-color: white;")

        self.cv_canvas2 = FigureCanvas(Figure(figsize=(4, 4)))
        self.cv_canvas2.figure.set_facecolor('white')
        self._cv_ax2 = self.cv_canvas2.figure.subplots()
        width1, height1 = globals.scale_size(280, 220)
        self.cv_canvas2.setMinimumSize(width1, height1)
        self.cv_canvas2.setMaximumWidth(width1)
        self.cv_canvas2.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.cv_canvas2.setStyleSheet("background-color: white;")

        self.incorrect_muscle = direct_img(1)
        self.incorrect_muscle.setBackground()
        self.incorrect_muscle.hide_label()
        self.incorrect_muscle.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        width1, height1 = globals.scale_size(280, 220)
        self.incorrect_muscle.setMinimumSize(width1, height1)
        self.incorrect_muscle.setMaximumWidth(width1)

        # =========================
        # （动态模型分类结果）横向柱状图的画布
        # =========================
        score_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        score_canvas.figure.set_facecolor('none')
        score_canvas.figure.set_size_inches(3.5, 3.5)
        self._score_ax = score_canvas.figure.subplots()
        self._score_ax.set_xlim(0, 1)

        self._score_ax.set_xlabel(
            'Probability of each Class',
            fontproperties=FontProperties(fname=get_abs_path('static/fonts/Baloo2-Regular.ttf'), size=12)
        )
        self._score_ax.set_facecolor('none')
        self._score_ax.spines['top'].set_visible(False)
        self._score_ax.spines['right'].set_visible(False)
        self._score_ax.spines['bottom'].set_visible(False)
        self._score_ax.spines['left'].set_visible(False)
        self._score_ax.tick_params(
            axis='both', which='both', bottom=False, top=False, left=False, right=False,
            labelbottom=False, labelleft=True
        )

        # =========================
        # 综合上述画布，形成slide控件
        # =========================
        analize_label = ScoreLabel(' Muscle Situation Analysis ')
        analize_label.setAlignment(Qt.AlignCenter)
        width1, height1 = globals.scale_size(600, 40)
        analize_label.setMinimumSize(width1, height1)
        analize_label.setStyleSheet("background: transparent;")

        self.tab = Tab_analys(
            analize_label,
            adj_canvas,
            self.analys_connect_canvas,
            self.static_canvas,
            self.dynamic_canvas,
            self.graphWidget,
            self.cv_canvas1,
            self.incorrect_muscle,
            self.std_canvas
        )

        # =========================
        # 分数展示控件
        # =========================
        self.w_sc = QWidget()
        self.w_sc.setStyleSheet("background: transparent;")
        layout_sc = QVBoxLayout()
        layout_sc.addStretch(1)
        layout_sc.addWidget(cb_widget)
        layout_sc.addWidget(self.score)
        layout_sc.addWidget(self.w_scorelabel)
        layout_sc.addStretch(2)
        layout_sc.addWidget(score_canvas)
        layout_sc.addStretch(1)
        layout_sc.setSpacing(10)
        layout_sc.setContentsMargins(0, 0, 0, 0)
        layout_sc.setAlignment(Qt.AlignCenter)
        self.w_sc.setLayout(layout_sc)
        width1, _ = globals.scale_size(250, 350)
        self.w_sc.setFixedWidth(width1)

        # =========================
        # 分析页的总布局
        # =========================
        title_widget = QWidget()
        title_widget.setStyleSheet("background: transparent;")
        title_layout = QHBoxLayout()
        title_layout.addWidget(self.tab.button1)
        title_layout.addWidget(analize_label)
        title_layout.addWidget(self.tab.button2)
        title_widget.setLayout(title_layout)

        layout = QGridLayout()
        layout.addWidget(self.w_sc, 0, 0, 2, 1)
        layout.addWidget(title_widget, 0, 1, 1, 1)
        layout.addWidget(self.tab.tab_view, 1, 1, 1, 1)

        layout.setAlignment(Qt.AlignHCenter)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        self.setLayout(layout)

        self.myscore = 0

    def plot_cv(self, path, truth, x, y, timeseq):
        ax2 = self._cv_ax2
        self._cv_ax.clear()
        self._cv_ax.figure.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.28)
        self._cv_ax.set_xlim(0, 100)
        self._cv_ax.set_ylim(0, 100)
        self._cv_ax.set_title('Visualization of Real Trajectory', fontproperties=self.myfont)
        ax = self._cv_ax

        self.background_lines = []
        self.annot = ax.annotate(
            "", xy=(2, 2), xytext=(20, 70), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=1", fc="white", ec="#816F49", lw=2),
            arrowprops=dict(arrowstyle="-", fc="#816F49", ec="#816F49", lw=1, connectionstyle="arc3,rad=0.3")
        )
        self.annot.set_visible(False)

        self.annot2 = ax.annotate(
            "", xy=(2, 2), xytext=(20, 20), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=1", fc="white", ec="#816F49", lw=2),
            arrowprops=dict(arrowstyle="-", fc="#816F49", ec="#816F49", lw=1, connectionstyle="arc3,rad=0.3")
        )
        self.annot2.set_visible(False)

        self.annot3 = ax.annotate(
            "", xy=(2, 2), xytext=(20, 70), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=1", fc="white", ec="#816F49", lw=2),
            arrowprops=dict(arrowstyle="-", fc="#816F49", ec="#816F49", lw=1, connectionstyle="arc3,rad=0.3")
        )
        self.annot3.set_visible(False)

        main_color = '#054771'
        shadow_color = '#89CFF0'
        select_color = '#DC5D3A'
        mycmap = 'RdBu'
        muscle = [
            'upper trapezius', 'deltoid middle fiber', 'biceps', 'triceps',
            'flexor carpi radialis', 'extensor carpi radialis', 'pecs', 'lats'
        ]

        timeseq = np.array(timeseq)
        for i in range(0, 50, 17):
            mask = (timeseq >= i) & (timeseq < min(50, i + 17))
            x_segment = np.array(x)[mask]
            y_segment = np.array(y)[mask]

            if len(x_segment) > 0:
                line, = ax.plot(
                    x_segment, y_segment, marker='', linestyle='-',
                    color=shadow_color, linewidth=20, alpha=0.5
                )
                line.set_solid_capstyle('round')
                line.set_picker(8)
                self.background_lines.append(line)

            ax.plot(x, y, marker='o', linestyle='--', color=main_color, markersize=5, linewidth=2)

        ax.grid(True)
        ax.figure.canvas.draw()

        intensity = self.calculate_energy2(path, 20)
        std_intensity = np.load(get_abs_path('std_data/std_emg/average_fft_40_200.npy'))
        intensity = intensity - std_intensity[truth]
        for i in range(intensity.shape[0]):
            intensity[i] = self.normalize(intensity[i])

        color = 'red'
        largevalue_rows = []
        smallvalue_rows = []
        worst_muscle = []

        for i in range(intensity.shape[0]):
            idx_weak = []
            idx_strong = []

            # 每个窗口中：按“通道所有频带异常总和”判断最异常肌肉
            channel_scores = np.sum(np.abs(intensity[i]), axis=1)  # shape: (8,)

            for j in range(intensity.shape[1]):
                band_abs = np.abs(intensity[i, j, :])

                if np.any(band_abs > 0.9):
                    if np.any(intensity[i, j, :] > 0):
                        idx_strong.append(j)
                    else:
                        idx_weak.append(j)

            worst_id = int(np.argmax(channel_scores))
            largevalue_rows.append(idx_strong)
            smallvalue_rows.append(idx_weak)
            worst_muscle.append(worst_id)

        data_to_plot = intensity[0, :, :]
        band_labels = [f"{i * 20}-{(i + 1) * 20}" for i in range(2, 10)]
        channel_labels = [f"{i + 1}" for i in range(8)]
        norm = TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1)

        if self.first_cv:
            self.first_cv = False
            sns.heatmap(
                data_to_plot, annot=False, cmap=mycmap, norm=norm,
                xticklabels=band_labels, yticklabels=channel_labels, ax=ax2
            )
        else:
            sns.heatmap(
                data_to_plot, annot=False, cmap=mycmap, norm=norm,
                xticklabels=band_labels, yticklabels=channel_labels, ax=ax2, cbar=False
            )

        ax2.tick_params(axis='both', labelsize=8)
        ax2.set_xticklabels(ax2.get_xticklabels(), rotation=0)
        ax2.set_title(f"EMG energy of the 1th sec", fontproperties=self.myfont)
        ax2.set_xlabel("Frequency Band/Hz", fontproperties=self.myfont)
        ax2.set_ylabel("Channel", fontproperties=self.myfont)
        ax2.figure.canvas.draw()

        def update_annot(line, x, y, strong_annot_info, weak_annot_info, worst_id, color):
            """更新注释框"""
            if (strong_annot_info is None or len(strong_annot_info) == 0) and (
                weak_annot_info is None or len(weak_annot_info) == 0
            ):
                self.annot.set_visible(False)
                self.annot3.set_visible(False)
                self.annot2.set_visible(False)
                return

            self.annot.xy = (x, y)
            self.annot2.xy = (x, y)
            self.annot3.xy = (x, y)

            if worst_id in strong_annot_info:
                strong_annot_info.remove(worst_id)
                strong_annot_info.insert(0, worst_id)

            if worst_id in weak_annot_info:
                weak_annot_info.remove(worst_id)
                weak_annot_info.insert(0, worst_id)

            strong_muscles_to_display = [f'Ch {i + 1}: {muscle[i]}' for i in strong_annot_info if 0 <= i < len(muscle)]
            weak_muscles_to_display = [f'Ch {i + 1}: {muscle[i]}' for i in weak_annot_info if 0 <= i < len(muscle)]
            worst_text_to_display = f'Ch {worst_id + 1}: {muscle[worst_id]}'

            if worst_text_to_display in strong_muscles_to_display:
                strong_muscles_to_display.remove(worst_text_to_display)
            if worst_text_to_display in weak_muscles_to_display:
                weak_muscles_to_display.remove(worst_text_to_display)

            worst_text = 'Main Abnormal Muscles:\n' + worst_text_to_display
            strong_muscles_text = 'Overexerted Muscles:\n' + '\n'.join(strong_muscles_to_display)
            weak_muscles_text = 'Overly Relaxed Muscle:\n' + '\n'.join(weak_muscles_to_display)

            self.annot.set_text(strong_muscles_text)
            self.annot3.set_text(weak_muscles_text)
            self.annot2.set_text(worst_text)

            bbox = self.annot.get_bbox_patch()
            bbox.set_alpha(0.8)

            bbox2 = self.annot2.get_bbox_patch()
            bbox2.set_alpha(0.8)

            bbox3 = self.annot3.get_bbox_patch()
            bbox3.set_alpha(0.8)

            font = self.annot2.get_fontproperties().copy()
            font.set_weight('bold')
            font.set_size('large')
            self.annot2.set_fontproperties(font)

            self.annot.set_color('red')
            self.annot3.set_color('blue')
            self.annot2.set_color(color)

            if strong_annot_info is not None and weak_annot_info is not None and len(strong_annot_info) - 1 != 0 and len(weak_annot_info) - 1 != 0:
                xy = (20, 70 + bbox.get_window_extent().height / 1.5)
                self.annot3.set_position(xy)

            self.annot.set_visible(True)
            self.annot2.set_visible(True)
            self.annot3.set_visible(True)

            if strong_annot_info is None or len(strong_annot_info) - 1 <= 0:
                self.annot.set_visible(False)
                self.annot3.set_position((20, 70))

            if weak_annot_info is None or len(weak_annot_info) - 1 <= 0:
                self.annot3.set_visible(False)

            self.cv_canvas1.draw_idle()

        def on_hover(event):
            """悬浮的交互效果"""
            if event.inaxes == ax:
                found = False
                for line in self.background_lines:
                    cont, ind = line.contains(event)
                    idx = self.background_lines.index(line)
                    idx = idx * 2
                    strong_annot_info = largevalue_rows[idx]
                    weak_annot_info = smallvalue_rows[idx]

                    if cont:
                        update_annot(line, event.xdata, event.ydata, strong_annot_info, weak_annot_info, worst_muscle[idx], color)
                        line.set_color(select_color)
                        found = True
                        break

                if not found:
                    for line in self.background_lines:
                        line.set_color(shadow_color)
                    self.annot.set_visible(False)
                    self.annot2.set_visible(False)
                    self.annot3.set_visible(False)
                    self.cv_canvas1.draw_idle()
            else:
                for line in self.background_lines:
                    line.set_color(shadow_color)
                self.annot.set_visible(False)
                self.annot2.set_visible(False)
                self.annot3.set_visible(False)
                self.cv_canvas1.draw_idle()

        def on_pick(event):
            """处理选择事件"""
            artist = event.artist
            if artist in self.background_lines:
                index = self.background_lines.index(artist)

                # 更稳妥的映射：把第几个轨迹段映射到第几个能量窗口
                # 例如 3 段轨迹对应 5 个窗口时，自动映射为 0 / 2 / 4
                if len(self.background_lines) > 1:
                    window_index = int(round(index * (intensity.shape[0] - 1) / (len(self.background_lines) - 1)))
                else:
                    window_index = 0

                window_index = max(0, min(window_index, intensity.shape[0] - 1))
                data_to_plot = intensity[window_index, :, :]

                ax2.clear()

                # 让 FFT/热力图整体稍微往上提一点，底部留白更大
                ax2.figure.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.22)

                sns.heatmap(
                    data_to_plot, annot=False, cmap=mycmap, norm=norm,
                    xticklabels=band_labels, yticklabels=channel_labels, ax=ax2, cbar=False
                )

                ax2.tick_params(axis='both', labelsize=8)
                ax2.set_xticklabels(ax2.get_xticklabels(), rotation=0)
                ax2.set_title(f"EMG energy of the {window_index + 1}th sec", fontproperties=self.myfont)
                ax2.set_xlabel("Frequency Band/Hz", fontproperties=self.myfont)
                ax2.set_ylabel("Channel", fontproperties=self.myfont)
                ax2.figure.canvas.draw_idle()

                print(f"You clicked on line {index}, window {window_index}, worst muscle = {worst_muscle[window_index] + 1}")

                self.incorrect_muscle.hide_label()
                self.incorrect_muscle.show_background()
                self.incorrect_muscle.reset_picture(int(worst_muscle[window_index]) + 1)
                self.incorrect_muscle.update()

        self.cv_canvas1.mpl_connect("motion_notify_event", on_hover)
        self.cv_canvas1.mpl_connect('pick_event', on_pick)

    def normalize(self, matrix):
        min_val = np.min(matrix)
        max_val = np.max(matrix)
        if min_val == max_val:
            return np.zeros_like(matrix)
        normalized = (matrix - min_val) / (max_val - min_val)
        normalized = normalized * 2 - 1
        return normalized

    def calculate_energy2(self, path, band_width=20, sampling_rate=800):
        """
        band_width:频带区间的大小，默认20hz为单位进行积分
        """
        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[0:8]]
                    matrix.append(row_data)
            return matrix

        emg_data = np.array(read_txt_to_matrix(path))
        n_points, n_channels = emg_data.shape

        n_windows = 5
        window_size = int(sampling_rate * 5 / n_windows)
        min_freq = 40
        n_bands = 8

        intensities = np.zeros((n_windows, n_channels, n_bands))

        for i in range(n_windows):
            for ch in range(n_channels):
                data_segment = emg_data[i * window_size:(i + 1) * window_size, ch]
                freq_data = np.fft.rfft(data_segment)
                freqs = np.fft.rfftfreq(window_size, 1 / sampling_rate)

                for band in range(n_bands):
                    low_freq = min_freq + band * band_width
                    high_freq = low_freq + band_width
                    freq_indices = np.where((freqs >= low_freq) & (freqs < high_freq))[0]
                    band_power = np.sum(np.abs(freq_data[freq_indices]) ** 2)
                    intensities[i, ch, band] = band_power

        return intensities

    def set_score(self, path, truth):
        print(f'set_score:path={path}')
        print(f'set_score:truth={truth}')

        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[0:8]]
                    matrix.append(row_data)
            return matrix

        dir_path = os.path.dirname(path)
        target_dir = os.path.basename(dir_path)

        ans = []
        temp_ans = read_txt_to_matrix(path)
        ans.append(temp_ans)
        data_all = np.array(ans)
        data_all = torch.tensor(np.array(data_all), dtype=torch.float)
        print(data_all.shape)

        if target_dir == 'sequential_experiment':
            model_path = 'model/cxh_0.9231_trans_20250614130824.syv'
            target_num = 4
            truth = truth - 1   # labels f1~f4 → indices 0~3
        else:
            model_path = 'model/cxh_0.7302_gcn_20240703234720.syv'
            target_num = 10

        CUDA = True if torch.cuda.is_available() else False
        if CUDA:
            model_long = torch.load(get_abs_path(model_path), map_location='cuda:0')
        else:
            model_long = torch.load(get_abs_path(model_path), map_location='cpu')

        ans = torch.FloatTensor(
            [[0.00000, 0.60457, 0.29371, 0.22743, 0.00000, 0.00000, 0.60686, 0.76914],
             [0.60457, 0.00000, 0.72571, 0.68457, 0.25486, 0.22057, 0.70743, 0.58171],
             [0.29371, 0.58171, 0.00000, 0.79200, 0.64343, 0.63429, 0.00000, 0.00000],
             [0.22743, 0.68457, 0.79200, 0.00000, 0.66629, 0.60914, 0.00000, 0.00000],
             [0.00000, 0.25486, 0.64343, 0.66629, 0.00000, 0.97714, 0.00000, 0.00000],
             [0.00000, 0.22057, 0.63429, 0.60914, 0.97714, 0.00000, 0.00000, 0.00000],
             [0.60686, 0.70743, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.46286],
             [0.76914, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.46286, 0.00000]]
        )

        output = model_long(data_all, ans)[:, :target_num]
        print(f'output.shape = {output.shape}')

        output = torch.exp(output)
        output = output.cpu().detach().numpy()

        self.myscore = output[0][truth] * 100
        self.score.parameterUpdate(output[0][truth] * 100)

        sorted_probas = np.sort(output[0])
        sorted_indices = np.argsort(output[0])

        print(f'probas={output}')
        print(f'setscore={self.score.present}')
        print(f'sorted_probas={sorted_probas}')
        print(f'sorted_indices={sorted_indices}')

        colors = [[116, 27, 127], [116, 27, 127], [116, 27, 127], [116, 27, 127],
                  [0, 35, 245], [50, 130, 246], [83, 191, 108], [255, 253, 85],
                  [240, 134, 80], [235, 51, 36]]
        normalized_colors = [[r / 255, g / 255, b / 255] for r, g, b in colors]

        self._score_ax.clear()
        self._score_ax.set_xlim(0, 1)
        self._score_ax.set_xlabel(
            'Probability of each Class',
            fontproperties=FontProperties(fname=get_abs_path('static/fonts/Baloo2-Regular.ttf'), size=12)
        )
        self._score_ax.set_facecolor('none')
        self._score_ax.spines['top'].set_visible(False)
        self._score_ax.spines['right'].set_visible(False)
        self._score_ax.spines['bottom'].set_visible(False)
        self._score_ax.spines['left'].set_visible(False)
        self._score_ax.tick_params(
            axis='both', which='both', bottom=False, top=False, left=False, right=False,
            labelbottom=False, labelleft=True
        )

        self._score_ax.set_yticks(range(target_num))
        self._score_ax.set_yticklabels(sorted_indices)
        self._score_ax.barh(range(target_num), sorted_probas, linewidth=1, color=normalized_colors[:target_num])
        self._score_ax.figure.canvas.draw()

        color = self.get_back_color()

        if self.myscore >= 80:
            state = 'Focused'
        elif self.myscore >= 50:
            state = 'Unfocused'
        else:
            state = 'Drowsy'

        color1 = color[state]
        self.w_sc.setStyleSheet("background-color: {}; border-radius: 10px;".format(color1))

    def plot_window_std(self, path):
        window_size = 100
        colors = ['lime', 'black', 'blue', 'red', 'magenta', 'cyan', 'brown', 'deepskyblue']

        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[0:8]]
                    matrix.append(row_data)
            return matrix

        data = np.array(read_txt_to_matrix(path))
        self._std_ax.clear()
        self._std_ax.figure.subplots_adjust(left=0.10, right=0.98, top=0.86, bottom=0.24)

        for channel in range(8):
            x = data[:, channel]
            sliding_mean = np.convolve(x, np.ones(window_size) / window_size, mode='valid')
            sliding_var = np.convolve((x[window_size - 1:] - sliding_mean) ** 2,
                                      np.ones(window_size) / window_size, mode='valid')
            sliding_std = np.sqrt(sliding_var)
            self._std_ax.plot(sliding_std, label=f'CH{channel + 1}', color=colors[channel])

        self._std_ax.set_title('Sliding Standard Deviation', fontproperties=self.myfont, pad=14)
        self._std_ax.set_xlabel('Time Step', labelpad=6)
        self._std_ax.set_ylabel('Standard Deviation', labelpad=6)
        fontP = FontProperties()
        fontP.set_size('small')
        self._std_ax.legend(prop=fontP, loc='upper right', fontsize=8)
        self._std_ax.tick_params(axis='both', labelsize=8)
        self._std_ax.figure.canvas.draw()

    def plot_wave(self, path):
        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    matrix.append(row_data)
            return matrix

        emg_data = np.array(read_txt_to_matrix(path))

        x = range(emg_data.shape[0])
        for item in range(emg_data.shape[1]):
            y = emg_data[:, item] + 500 + (7 - item) * 1000
            self.curves[item].setData(x, y)

    def plot_fft(self, path, Fs):
        y = []
        with open(path, 'r') as f:
            for line in f:
                data = line.strip().split()
                data = [float(item) for item in data[:-1]]
                y.append(data)
        yy = np.array(y)

        self.ax2.clear()

        # 关键：整体上移一些，底部留白更多，避免和下方说明文字贴太近
        self.ax2.figure.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.22)

        fft_data = []
        for item in range(yy.shape[1]):
            x, result = self.FFT(Fs, yy[:, item])
            fft_data.append(result)

        self.ax2.get_xaxis().set_visible(False)
        self.ax2.get_yaxis().set_visible(False)

        im = self.ax2.imshow(fft_data, cmap='jet', aspect='auto', vmin=-25, vmax=100)
        self.ax2.set_title('spectrogram(FFT)', fontproperties=self.myfont, pad=10)

        if self.first:
            self.dynamic_canvas.figure.colorbar(im, ax=self.ax2)
            self.first = False

        self.dynamic_canvas.draw_idle()

    def FFT(self, Fs, data):
        """
        对输入信号进行FFT
        :param Fs: 采样频率
        :param data:待FFT的序列
        :return:
        """
        L = len(data)
        N = np.power(2, np.ceil(np.log2(L)))
        result = np.abs(fft(x=data, n=int(N))) / L * 2
        axisFreq = np.arange(int(N / 2)) * Fs / N
        result = result[range(int(N / 2))]
        return axisFreq, result

    def plot_adj(self, path):
        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    matrix.append(row_data)
            return matrix

        ans = []
        temp_ans = read_txt_to_matrix(path)
        ans.append(temp_ans)

        data_all = torch.from_numpy(np.array(ans))
        data_all = data_all.transpose(1, 2)
        print(data_all.shape)
        adj = self.cosine_similarity_adjacency_matrix(data_all)
        print('adj:', adj.shape)

        self._adj_ax.clear()
        self._adj_ax.set_aspect('equal')
        self._adj_ax.get_xaxis().set_visible(True)
        self._adj_ax.get_yaxis().set_visible(True)
        tick_labels = [str(i) for i in range(1, 9)]

        if self.first2:
            self.first2 = False
            sns.heatmap(
                adj.numpy().squeeze(), cmap='RdYlGn', center=0, annot=False,
                ax=self._adj_ax, cbar_kws={"shrink": 0.8},
                xticklabels=tick_labels, yticklabels=tick_labels
            )
        else:
            sns.heatmap(
                adj.numpy().squeeze(), cmap='RdYlGn', center=0, annot=False,
                ax=self._adj_ax, cbar=False,
                xticklabels=tick_labels, yticklabels=tick_labels
            )

        self._adj_ax.set_title('Muscle Relationship Matrix', fontproperties=self.myfont)
        self._adj_ax.figure.canvas.draw()

    def cosine_similarity_adjacency_matrix(self, batch_data):
        batch_data_normalized = torch.nn.functional.normalize(batch_data, dim=2)
        similarity_matrix = torch.matmul(batch_data_normalized, batch_data_normalized.transpose(2, 1))

        diag_idx = torch.arange(batch_data.shape[1], device=batch_data.device).view(1, -1)
        similarity_matrix = similarity_matrix.clone()
        similarity_matrix[:, diag_idx, diag_idx] = 0.0

        adjacency_matrix = similarity_matrix
        return adjacency_matrix

    def plot_connectivity(self, path):
        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[0:8]]
                    matrix.append(row_data)
            return matrix

        def cosine_similarity(v1, v2):
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            if norm_v1 == 0 or norm_v2 == 0:
                similarity = 0
            else:
                similarity = dot_product / (norm_v1 * norm_v2)
            return similarity

        def build_similarity_matrix(data):
            n_points, n_channels = data.shape
            similarity_matrix = np.zeros((n_channels, n_channels))

            for i in range(n_channels):
                for j in range(n_channels):
                    if i != j:
                        similarity_matrix[i, j] = cosine_similarity(data[:, i], data[:, j])
                    else:
                        similarity_matrix[i, j] = 0
            return similarity_matrix

        emg_data = np.array(read_txt_to_matrix(path))
        adj = build_similarity_matrix(emg_data)
        adj = np.clip(np.exp(adj) - 0.7, None, 1)

        self.analys_connect_canvas.figure.clf()
        self.analys_connect_canvas.figure.set_facecolor('white')
        self._connect_ax = self.analys_connect_canvas.figure.add_subplot(111, polar=True)
        self._connect_ax.set_title('Muscle Connectivity Graph', fontproperties=self.myfont)

        labels = ['1', '2', '3', '4', '5', '6', '7', '8']
        plot_connectivity_circle(
            con=adj,
            node_names=labels,
            n_lines=10,
            ax=self._connect_ax,
            facecolor='#F8F4E1',
            textcolor='black',
            fontsize_names=10,
            fontsize_title=10,
            show=True,
            interactive=True,
            vmin=0,
            vmax=1,
            colormap='Blues',
            node_edgecolor='#1D3734',
            linewidth=2,
        )
        self.analys_connect_canvas.draw()

    def plot_move(self, path, position):
        print('--Plotting move(analys_ui)--')
        self._static_ax.clear()

        color = self.get_attention_color()

        if self.myscore >= 80:
            state = 'Focused'
        elif self.myscore >= 50:
            state = 'Unfocused'
        else:
            state = 'Drowsy'

        color1 = color[state]

        def read_txt_to_sequences(file_path, chunk_size=250):
            sequences = []
            current_sequence = []

            line_counter = 0
            with open(file_path, 'r') as file:
                all_lines = []
                for line in file:
                    all_lines.append(line)

            while line_counter < len(all_lines):
                line_counter += 1

                if line_counter <= 400:
                    continue

                row_data = all_lines[line_counter - 1].strip().split()
                row_data = [float(item) for item in row_data[0:8]]
                current_sequence.append(row_data)

                if len(current_sequence) == chunk_size:
                    sequences.append(current_sequence)
                    current_sequence = []
                    line_counter -= 200

                if line_counter > 31800:
                    break

            return sequences

        CUDA = True if torch.cuda.is_available() else False
        if CUDA:
            model_short = torch.load(
                get_abs_path('model/cxh_GCN_diy_zlx_short_20240703230901.syv'),
                map_location='cuda:0'
            )
        else:
            model_short = torch.load(
                get_abs_path('model/cxh_GCN_diy_zlx_short_20240703230901.syv'),
                map_location='cpu'
            )

        ans = torch.FloatTensor(
            [[0.00000, 0.60457, 0.29371, 0.22743, 0.00000, 0.00000, 0.60686, 0.76914],
             [0.60457, 0.00000, 0.72571, 0.68457, 0.25486, 0.22057, 0.70743, 0.58171],
             [0.29371, 0.58171, 0.00000, 0.79200, 0.64343, 0.63429, 0.00000, 0.00000],
             [0.22743, 0.68457, 0.79200, 0.00000, 0.66629, 0.60914, 0.00000, 0.00000],
             [0.00000, 0.25486, 0.64343, 0.66629, 0.00000, 0.97714, 0.00000, 0.00000],
             [0.00000, 0.22057, 0.63429, 0.60914, 0.97714, 0.00000, 0.00000, 0.00000],
             [0.60686, 0.70743, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.46286],
             [0.76914, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.46286, 0.00000]]
        )

        data = read_txt_to_sequences(path, 300)
        print(f'window-sequence shape = {np.array(data).shape}')
        flattened_data = torch.tensor(np.array(data), dtype=torch.float)
        output = model_short(flattened_data, ans)
        print(f'output.shape = {output.shape}')

        output = output.cpu().detach().numpy()

        x = []
        y = []
        for i in range(output.shape[0]):
            all_p = output[i][0] + output[i][1] + output[i][2] + output[i][3] + output[i][4]
            x_pos = (output[i][3] - output[i][4]) / all_p
            x.append(x_pos)
            y_pos = (output[i][2] - output[i][1]) / all_p
            y.append(y_pos)

        self._static_ax.get_xaxis().set_visible(False)
        self._static_ax.get_yaxis().set_visible(False)
        self._static_ax.plot(x, y, marker='o', markersize=5, color=color1)
        self._static_ax.set_title("Your Motion Feature Map vs Normal Individual's", fontproperties=self.myfont)

        x = []
        y = []
        with open(get_abs_path(r'normal_trajectory/avg_x' + str(position) + '.txt'), 'r') as file:
            for line in file:
                x.append(float(line.strip()))
        with open(get_abs_path(r'normal_trajectory/avg_y' + str(position) + '.txt'), 'r') as file:
            for line in file:
                y.append(float(line.strip()))

        points = np.column_stack((x, y))

        def sliding_window_linear_trends(points, window_size=5, threshold_multiplier=2.0):
            trends = []
            current_trend = []
            trend_points = []
            i = 0

            def calculate_distance_from_line(point, model):
                distances = []
                point_x, point_y = point
                a = -model.coef_[0]
                b = 1
                c = -model.intercept_
                distance = abs(a * point_x + b * point_y + c) / (a ** 2 + b ** 2) ** 0.5
                distances.append(distance)
                return np.array(distances)

            while i < len(points) - window_size + 1:
                window = points[i:i + window_size]

                model = LinearRegression()
                model.fit(window[:, 0].reshape(-1, 1), window[:, 1])

                for j in window:
                    trend_points.append(j)
                    i += 1

                while i < len(points) - window_size:
                    sample_distances = calculate_distance_from_line(points[i + window_size], model)
                    if sample_distances < 0.035:
                        trend_points.append(points[i])
                        i += 1
                    else:
                        break

                    if i >= len(points) - window_size + 1:
                        break

                trends.append(np.array(trend_points))
                trend_points = []
                i += window_size

            if len(trend_points) > 0:
                trends.append(np.array(trend_points))

            return trends

        trend_clusters = sliding_window_linear_trends(points)

        colors = ['red', 'green', 'blue', 'purple', 'orange', 'yellow', 'pink', 'cyan', 'magenta', 'grey']

        for i, trend in enumerate(trend_clusters):
            self._static_ax.plot(
                trend[:, 0], trend[:, 1], color=colors[i % len(colors)],
                marker='o', markersize=5, label=f'Trend {i + 1}'
            )
            if i > 0:
                prev_trend = trend_clusters[i - 1]
                self._static_ax.plot(
                    [prev_trend[-1, 0], trend[0, 0]],
                    [prev_trend[-1, 1], trend[0, 1]],
                    color='black', linestyle='--'
                )

        self._static_ax.figure.canvas.draw()

    def get_attention_color(self):
        return {
            'Focused': '#53ba20',
            'Unfocused': '#f69e35',
            'Drowsy': '#ba2020',
        }

    def get_back_color(self):
        return {
            'Focused': '#D5FFC0',
            'Unfocused': '#FFE3C0',
            'Drowsy': '#FFC0C0',
        }

    def add_items_from_directory(self, directory, cur_num):
        """扫描目录下全部 .txt 文件，填充下拉框"""
        self.cb.blockSignals(True)
        self.cb.clear()
        items = []
        if os.path.isdir(directory):
            for fname in os.listdir(directory):
                if fname.endswith('.txt'):
                    label = os.path.splitext(fname)[0]
                    items.append(label)
        items.sort(key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else x))
        for item in items:
            self.cb.addItem(str(item))
        if str(cur_num) in items:
            self.cb.setCurrentText(str(cur_num))
        elif items:
            self.cb.setCurrentText(items[0])
        self.cb.blockSignals(False)

    def emit_current_text_changed(self):
        """发射当前文本变化的信号"""
        print(f'----------update analysis page----------------')
        self.updateAnalysis.emit(self.cb.currentText())
