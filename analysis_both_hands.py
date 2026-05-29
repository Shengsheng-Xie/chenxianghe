'''结果分析界面'''
import os
from PyQt5.QtCore import Qt, QPropertyAnimation, QPoint, pyqtSignal
import matplotlib as plt
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
import torch
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.font_manager import FontProperties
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
from sklearn.linear_model import LinearRegression
from mne_connectivity.viz import plot_connectivity_circle
import pyqtgraph as pg
import globals
from experiment.both_hands.both_hands import both_hands

from common.utils import get_abs_path

from GCN2 import *

plt.use('agg')


class TabView(QTabWidget):
    # 左右滑动切换页
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.__init_ui()

    def __init_ui(self):
        self.setObjectName('tab_widget')
        self.setStyleSheet('''
            #tab_widget{
                background-color: #ffffff;
            }
        ''')

    def paintEvent(self, a0: QPaintEvent) -> None:
        opt = QStyleOption()
        opt.initFrom(self)
        painter = QPainter(self)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_Widget, opt, painter, self)


class Tab_analys:
    ''' 根据画布建立滑动窗口的类，其实例在Analysis中 '''

    def __init__(self, title_widget, adj_canvas, analys_connect_canvas, incorrect_muscle,
                 dynamic_canvas, wave_Widget, cv_canvas1, cv_canvas2, std_canvas, parent=None):
        super().__init__()
        self.tab_view = TabView(parent=parent)
        self.names = [' Muscle Situation Analysis ', ' Electromyography Analysis ']  # slide的名字
        self.title_widget = title_widget  # 也就是我~

        # 第1页：cv轨迹分析肌肉情况
        self.page1 = QWidget()
        layout1 = QVBoxLayout()
        grid = QGridLayout()
        components = QWidget()

        grid.addWidget(cv_canvas1, 0, 0, 1, 1, Qt.AlignCenter)
        grid.addWidget(cv_canvas2, 1, 0, 1, 1, Qt.AlignCenter)
        grid.addWidget(incorrect_muscle, 0, 1, 1, 1, Qt.AlignCenter)
        grid.addWidget(std_canvas, 1, 1, 1, 1, Qt.AlignCenter)
        grid.setSpacing(5)  # 设置网格中的间距
        grid.setContentsMargins(0, 0, 0, 0)  # 设置内容边距

        components.setLayout(grid)
        layout1.addWidget(components)
        layout1.setAlignment(Qt.AlignHCenter)
        self.page1.setLayout(layout1)

        self.tab_num = 0
        self.current_tab_index = 0

        # 第2页：反应运动轨迹
        self.page2 = QWidget()
        layout2 = QVBoxLayout()
        grid2 = QGridLayout()
        components2 = QWidget()
        grid2.addWidget(wave_Widget, 0, 0, 1, 1, Qt.AlignCenter)
        grid2.addWidget(dynamic_canvas, 1, 0, 1, 1, Qt.AlignCenter)
        grid2.addWidget(adj_canvas, 0, 1, 1, 1, Qt.AlignCenter)
        grid2.addWidget(analys_connect_canvas, 1, 1, 1, 1, Qt.AlignCenter)
        grid2.setSpacing(5)  # 设置网格中的间距
        grid2.setContentsMargins(0, 0, 0, 0)  # 设置内容边距

        components2.setLayout(grid2)
        layout2.addWidget(components2)
        layout2.setAlignment(Qt.AlignHCenter)
        self.page2.setLayout(layout2)

        # 左右切换
        width, _ = globals.scale_size(40, 40)
        self.button1 = LeftButton(width)
        self.button2 = RightButton(width)
        self.button1.clicked.connect(self.__on_switch_tab_left)
        self.button2.clicked.connect(self.__on_switch_tab_right)

        self.__init_ui()

    def __init_ui(self):
        self.__add_tab(self.page1, 'config', 'config.png', 'config-w.png')
        self.__add_tab(self.page2, 'vis', 'vis.png', 'vis-w.png')
        self.tab_view.setCurrentIndex(self.current_tab_index)

        self.title_widget.setText(self.names[self.current_tab_index % self.tab_num])

    def __add_tab(self, tab, tab_name, tab_icon, tab_icon_slt):
        # add tab for QTabWidget
        self.tab_view.addTab(tab, tab_name)
        tab_index = self.tab_num
        # add tab button
        self.tab_num = self.tab_num + 1

    def __on_switch_tab_left(self):
        self.current_tab_index -= 1
        self.tab_view.setCurrentIndex(self.current_tab_index % self.tab_num)

        self.title_widget.setText(self.names[self.current_tab_index % self.tab_num])

    def __on_switch_tab_right(self):
        self.current_tab_index += 1
        self.tab_view.setCurrentIndex(self.current_tab_index % self.tab_num)

        self.title_widget.setText(self.names[self.current_tab_index % self.tab_num])

    # Todo
    def animate_slide(self, current_widget):
        anim = QPropertyAnimation(current_widget, b"pos")
        anim.setDuration(5000)
        anim.setStartValue(QPoint(0, 0))
        anim.setEndValue(QPoint(100, 0))
        anim.start()


class Analysis_both_hands(QWidget):
    ''' 分析界面的类，其实例在Tab类中 '''
    updateAnalysis = pyqtSignal(str)

    def __init__(self, information, parent=None):
        super().__init__(parent=parent)

        self.first = True
        self.first2 = True
        self.first_cv = True
        self.myfont = FontProperties(fname=get_abs_path('static/fonts/Baloo2-Regular.ttf'), size=12)
        self.information=information
        self.experience = both_hands()

        ''' 导联设置 '''
        self.bad_hand=information[4]
        self.ch_num = information[5]  # 总导联数
        self.lt_ch = information[6]  # 左手导联默认值
        self.rt_ch = [i for i in range(self.ch_num) if i not in information[6]]  # 右手导联默认值
        print(f'rt_ch={self.rt_ch}')

        ''' 选择评估范式的下拉框 '''
        self.cb = InputComboBox()
        cb_label = TextLabel("paradigm")
        width1, height1 = globals.scale_size(100, 30)
        self.cb.setFixedSize(width1, height1)
        self.cb.activated.connect(self.emit_current_text_changed)  # 更改cb项，则引发analysis的更新

        cb_widget = QWidget()
        layout_cb = QHBoxLayout()
        layout_cb.addStretch(1)
        layout_cb.addWidget(cb_label)
        layout_cb.addWidget(self.cb)
        layout_cb.addStretch(1)
        layout_cb.setAlignment(Qt.AlignCenter)
        cb_widget.setLayout(layout_cb)

        ''' 实例化分数可视化对象 '''
        width1, _ = globals.scale_size(250, 100)
        self.score = RoundProgress(width1)

        ''' 分数label '''
        self.w_scorelabel = QWidget()
        layout_row = QHBoxLayout()
        score_label = ScoreLabel('YOUR SCORE')
        width1, height1 = globals.scale_size(180, 40)
        score_label.setMinimumSize(width1, height1)
        score_label.setAlignment(Qt.AlignCenter)  # 设置文本水平居中对齐
        layout_row.addStretch(1)
        layout_row.addWidget(score_label)
        layout_row.addStretch(1)
        self.w_scorelabel.setLayout(layout_row)

        ''' 余弦相似度矩阵的canvas '''
        adj_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self._adj_ax = adj_canvas.figure.subplots()
        adj_canvas.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        width1, height1 = globals.scale_size(100, 100)
        adj_canvas.setMinimumSize(width1, height1)  # 设置最小尺寸

        ''' connectivity矩阵 '''
        self.analys_connect_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self._connect_ax = self.analys_connect_canvas.figure.subplots()
        self.analys_connect_canvas.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        width1, height1 = globals.scale_size(100, 100)
        self.analys_connect_canvas.setMinimumSize(width1, height1)  # 设置最小尺寸

        ''' 绘制静态模型推理轨迹 '''
        self.static_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self._static_ax = self.static_canvas.figure.subplots()
        width1, height1 = globals.scale_size(500, 300)
        self.static_canvas.setMinimumSize(width1, height1)

        ''' 绘制滑动窗口标准差 '''
        self.std_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self._std_ax = self.std_canvas.figure.subplots()
        width1, height1 = globals.scale_size(600, 400)
        self.std_canvas.setMinimumSize(width1, height1)

        ''' 绘制波形图和频谱图的画布 '''
        # 波形图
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

        width1, height1 = globals.scale_size(300, 300)
        self.graphWidget.setMinimumSize(width1, height1)

        # 频谱图
        self.dynamic_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        self.ax2 = self.dynamic_canvas.figure.subplots()

        width1, height1 = globals.scale_size(300, 350)
        self.dynamic_canvas.setMinimumSize(width1, height1)
        ''' 绘制cv-肌肉情况的画布 '''

        self.cv_canvas1 = FigureCanvas(Figure(figsize=(4, 4)))
        self._cv_ax = self.cv_canvas1.figure.subplots()
        self._cv_ax.set_xlim(0, 50)  # 坐标归一到0~50
        self._cv_ax.set_ylim(0, 100)
        self._cv_ax.set_title('Visualization of Real Trajectory', fontproperties=self.myfont)
        width1, height1 = globals.scale_size(600, 350)
        self.cv_canvas1.setMinimumSize(width1, height1)  # 设置最小尺寸

        self.cv_canvas2 = FigureCanvas(Figure(figsize=(4, 4)))
        self._cv_ax2 = self.cv_canvas2.figure.subplots()
        width1, height1 = globals.scale_size(600, 350)
        self.cv_canvas2.setMinimumSize(width1, height1)  # 设置最小尺寸

        incorrect_w=QWidget()
        incorrect_layout=QVBoxLayout()

        ''' 异常肌肉图片 '''
        img_label = TextLabel('Main Abnormal Muscle')
        font = QFont()
        font.setPointSize(10)
        img_label.setFont(font)
        img_label.setAlignment(Qt.AlignHCenter)  # 设置文本水平居中对齐

        self.incorrect_muscle = direct_img(1)
        self.incorrect_muscle.setBackground()

        incorrect_layout.addWidget(img_label)
        incorrect_layout.addStretch(2)
        incorrect_layout.addWidget(self.incorrect_muscle)
        incorrect_w.setLayout(incorrect_layout)

        ''' （动态模型分类结果）横向柱状图的画布 '''
        score_canvas = FigureCanvas(Figure(figsize=(4, 4)))
        score_canvas.figure.set_facecolor('none')
        # 减小图的总高度
        score_canvas.figure.set_size_inches(3.5, 3.5)
        self._score_ax = score_canvas.figure.subplots()
        self._score_ax.xlim = (0, 1)

        self._score_ax.set_xlabel('Probability of each Class'
                                  , fontproperties=FontProperties(fname=get_abs_path('static/fonts/Baloo2-Regular.ttf'), size=12))
        self._score_ax.set_facecolor('none')
        self._score_ax.spines['top'].set_visible(False)
        self._score_ax.spines['right'].set_visible(False)
        self._score_ax.spines['bottom'].set_visible(False)
        self._score_ax.spines['left'].set_visible(False)
        self._score_ax.tick_params(axis='both', which='both', bottom=False, top=False, left=False, right=False,
                                   labelbottom=False, labelleft=True)

        ''' 综合上述画布，形成slide控件 '''
        analize_label = ScoreLabel(' Muscle Situation Analysis ')
        analize_label.setAlignment(Qt.AlignCenter)
        width1, height1 = globals.scale_size(600, 40)
        analize_label.setMinimumSize(width1, height1)

        self.tab = Tab_analys(analize_label,adj_canvas, self.analys_connect_canvas,incorrect_w, self.dynamic_canvas,
                              self.graphWidget,self.cv_canvas1,self.cv_canvas2, self.std_canvas)
        # self.tab = Tab_analys(analize_label, adj_canvas, self.analys_connect_canvas, self.static_canvas,
        #                       self.dynamic_canvas,
        #                       self.graphWidget, self.cv_canvas1, self.incorrect_muscle, self.std_canvas)

        ''' 综合上述分数呈现相关的控件，形成分数展示控件 '''
        self.w_sc = QWidget()
        layout_sc = QVBoxLayout()
        layout_sc.addStretch(1)
        layout_sc.addWidget(cb_widget)
        layout_sc.addWidget(self.score)
        layout_sc.addWidget(self.w_scorelabel)
        layout_sc.addStretch(20)

        layout_sc.setSpacing(10)
        layout_sc.setContentsMargins(0, 0, 0, 0)
        layout_sc.setAlignment(Qt.AlignCenter)
        self.w_sc.setLayout(layout_sc)
        width1, _ = globals.scale_size(250, 350)
        self.w_sc.setFixedWidth(width1)

        ''' 分析页的总布局 '''
        title_widget = QWidget()
        title_layout = QHBoxLayout()
        title_layout.addWidget(self.tab.button1)
        title_layout.addWidget(analize_label)
        title_layout.addWidget(self.tab.button2)
        title_widget.setLayout(title_layout)

        layout = QGridLayout()
        layout.addWidget(self.w_sc, 0, 0, 2, 1)  # 第一行第一列，占据2行1列
        layout.addWidget(title_widget, 0, 1, 1, 1)
        layout.addWidget(self.tab.tab_view, 1, 1, 1, 1)

        # 设置布局的对齐方式和间距
        layout.setAlignment(Qt.AlignHCenter)
        layout.setContentsMargins(5, 5, 5, 5)  # 设置内容边距
        layout.setSpacing(5)

        self.setLayout(layout)

        self.myscore = 0


    def plot_cv_both_hands(self, path, bad_hand, x1, y1, time1, x2, y2, time2):
        '''
        双手实验的轨迹分析函数
        bad_hand='right' or 'left' 表示康异常手臂
        x1--left手臂数据
        x2--right手臂数据
        '''
        # 使x1总是表示患病手臂，x2总是表示健康手臂
        if bad_hand == 'right':
            x1, x2 = x2, x1
            y1, y2 = y2, y1
            time1, time2 = time2, time1

        ax2 = self._cv_ax2
        # 清除
        self._cv_ax.clear()
        self._cv_ax.set_xlim(0, 50)  # 坐标归一到0~100
        self._cv_ax.set_ylim(0, 100)
        self._cv_ax.set_title('Visualization of Real Trajectory', fontproperties=self.myfont)
        ax = self._cv_ax

        self.background_lines = []  # 收集背景线
        # 注释框属性
        self.annot = ax.annotate("", xy=(2, 2), xytext=(20, 70), textcoords="offset points",
                                 bbox=dict(boxstyle="round,pad=1", fc="white", ec="#816F49", lw=2),  # ec是边缘颜色，lw是线宽
                                 arrowprops=dict(arrowstyle="-", fc="#816F49", ec="#816F49", lw=1,
                                                 connectionstyle="arc3,rad=0.3"))  # arrowprops=None)  # 设置 arrowprops 为 None 移除箭头
        self.annot.set_visible(False)

        self.annot2 = ax.annotate("", xy=(2, 2), xytext=(20, 20), textcoords="offset points",  # 偏移位置不同
                                  bbox=dict(boxstyle="round,pad=1", fc="white", ec="#816F49", lw=2),
                                  arrowprops=dict(arrowstyle="-", fc="#816F49", ec="#816F49", lw=1,
                                                  connectionstyle="arc3,rad=0.3"))
        self.annot2.set_visible(False)

        ''' step1 绘制患病手臂轨迹 '''
        main_color = '#054771'  # 淡蓝色
        shadow_color = '#89CFF0'  # 同色系，用于背景加粗效果
        select_color = '#DC5D3A'
        mycmap = 'RdBu'  # 'BrBG'
        muscle = ['upper trapezius', 'deltoid middle fiber', 'biceps', 'triceps', 'flexor carpi radialis',
                  'extensor carpi radialis',
                  'pecs', 'lats']

        # 绘制正常轨迹
        main_color2='#FF7F3E'
        ax.plot(x2, y2, marker='o', linestyle='--', color=main_color2, markersize=5, linewidth=2)

        # 绘制患病轨迹
        # 画背景线
        time1 = np.array(time1)
        for i in range(0, 49, 10):
            # 找到当前时间段内的数据点
            mask = (time1 >= i) & (time1 < i + 10)
            x_segment = np.array(x1)[mask]
            y_segment = np.array(y1)[mask]

            if len(x_segment) > 0:  # 确保时间段内有数据点
                # 画背景加粗效果
                line, = ax.plot(x_segment, y_segment, marker='', linestyle='-', color=shadow_color, linewidth=20,
                                alpha=0.5)
                line.set_solid_capstyle('round')  # 设置线条两端为圆润形状
                line.set_picker(8)  # 设置响应的距离
                self.background_lines.append(line)
        # 画主轨迹
        ax.plot(x1, y1, marker='o', linestyle='--', color=main_color, markersize=5, linewidth=2)
        ax.grid(True)
        ax.figure.canvas.draw()

        ''' step2 计算 '''
        intensity1, intensity2 = self.calculate_energy_both_hands(path, 20)  # 5*8*8 频带能量（5秒，8导，8频带区域）
        # if self.bad_hand == 'left'
        intensity = intensity1 - intensity2

        for i in range(intensity.shape[0]):
            intensity[i] = self.normalize(intensity[i])  # 归一化

        largevalue_rows = []  # 将离群肌肉找出
        worst_muscle = []  # 每一段最差的肌肉
        for i in range(intensity.shape[0]):
            idx = []
            worst = -1
            worst_id = -1
            for j in range(intensity.shape[1]):
                if np.any(np.abs(intensity[i, j]) > 0.8):  # 阈值
                    idx.append(j)
                    if np.any(worst < np.abs(intensity[i, j])):
                        worst_id = j
            largevalue_rows.append(idx)
            worst_muscle.append(worst_id)

        ''' step3 绘制heatmap '''
        data_to_plot = intensity[0, :, :]  # 默认画0秒
        # band_labels = [f"{i * 50}-{(i + 1) * 50}" for i in range(8)]
        band_labels = [f"{i * 20}-{(i + 1) * 20}" for i in range(2, 10)]
        channel_labels = [f"{i + 1}" for i in range(8)]
        norm = TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1)
        if self.first_cv:
            self.first_cv = False
            sns.heatmap(data_to_plot, annot=False, cmap=mycmap, norm=norm,
                        xticklabels=band_labels, yticklabels=channel_labels, ax=ax2)
        else:
            sns.heatmap(data_to_plot, annot=False, cmap=mycmap, norm=norm,
                        xticklabels=band_labels, yticklabels=channel_labels, ax=ax2, cbar=False)

        ax2.tick_params(axis='both', labelsize=8)  # 设置x轴和y轴标签的字体大小为10
        ax2.set_xticklabels(ax2.get_xticklabels(), rotation=0)
        ax2.set_title(f"EMG energy of the 1th sec", fontproperties=self.myfont)
        ax2.set_xlabel("Frequency Band/Hz", fontproperties=self.myfont)
        ax2.set_ylabel("Channel", fontproperties=self.myfont)
        ax2.figure.canvas.draw()

        ''' 内部用到的槽函数 '''

        def update_annot(line, x, y, annot_info, worst_id):
            ''' 更新注释框 '''
            if annot_info is None or len(annot_info) == 0:
                self.annot.set_visible(False)
                self.annot2.set_visible(False)  # 隐藏第二个注释框
                return

            self.annot.xy = (x, y)
            self.annot2.xy = (x, y)  # 第二个注释框的位置

            # 找到 worst_id 对应的注释并确保它在注释列表的首位
            if worst_id in annot_info:
                annot_info.remove(worst_id)
                annot_info.insert(0, worst_id)

            muscles_to_display = [f'Ch {i + 1}: {muscle[i]}' for i in annot_info if 0 <= i < len(muscle)]
            worst_text_to_display = f'Ch {worst_id + 1}: {muscle[worst_id]}'

            # 移除worst_text并将其作为单独的注释处理
            muscles_to_display.remove(worst_text_to_display)

            worst_text = 'Main Abnormal:\n' + ''.join(worst_text_to_display)
            muscles_text = 'Others:\n' + '\n'.join(muscles_to_display)  # 其他注释

            # 设置两个注释框的文本
            self.annot.set_text(muscles_text)
            self.annot2.set_text(worst_text)

            # 设置第二个注释框的样式
            bbox = self.annot.get_bbox_patch()
            bbox.set_alpha(0.8)

            bbox2 = self.annot2.get_bbox_patch()
            bbox2.set_alpha(0.8)

            font = self.annot2.get_fontproperties().copy()
            font.set_weight('bold')
            font.set_size('large')
            self.annot2.set_fontproperties(font)

            self.annot.set_visible(True)
            self.annot2.set_visible(True)
            self.cv_canvas1.draw_idle()

        def on_hover(event):
            ''' 悬浮的交互效果 '''
            if event.inaxes == ax:
                found = False
                for line in self.background_lines:
                    cont, ind = line.contains(event)  # 到达某条线
                    idx = self.background_lines.index(line)
                    annot_info = largevalue_rows[idx]
                    if cont:
                        update_annot(line, event.xdata, event.ydata, annot_info, worst_muscle[idx])
                        line.set_color(select_color)  # Highlight color
                        found = True
                        break
                if not found:
                    for line in self.background_lines:
                        line.set_color(shadow_color)  # Reset to original color
                    self.annot.set_visible(False)
                    self.annot2.set_visible(False)
                self.cv_canvas1.draw_idle()
            else:
                # When the cursor is outside the plot
                for line in self.background_lines:
                    line.set_color(shadow_color)
                self.annot.set_visible(False)
                self.annot2.set_visible(False)
                self.cv_canvas1.draw_idle()

        def on_pick(event):
            """处理选择事件"""
            artist = event.artist
            if artist in self.background_lines:
                index = self.background_lines.index(artist)  # 获取索引 0~4
                data_to_plot = intensity[index, :, :]
                # 清除之前的绘图
                ax2.clear()
                sns.heatmap(data_to_plot, annot=False, cmap=mycmap, norm=norm,
                            xticklabels=band_labels, yticklabels=channel_labels, ax=ax2, cbar=False)

                ax2.tick_params(axis='both', labelsize=8)  # 设置x轴和y轴标签的字体大小为10
                ax2.set_xticklabels(ax2.get_xticklabels(), rotation=0)
                ax2.set_title(f"EMG energy of the {index + 1}th sec", fontproperties=self.myfont)
                ax2.set_xlabel("Frequency Band/Hz")
                ax2.set_ylabel("Channel")
                ax2.figure.canvas.draw()
                print(f"You clicked on line {index}")
                # xdata, ydata = artist.get_data()
                # print(f"Clicked line data: x={xdata}, y={ydata}")

                '''绘制肌肉图片'''
                self.incorrect_muscle.hide_label()
                self.incorrect_muscle.show_background()
                self.incorrect_muscle.reset_picture(worst_muscle[index] + 1)

        ''' 关联槽函数 '''
        self.cv_canvas1.mpl_connect("motion_notify_event", on_hover)  # "motion_notify_event":鼠标在画布上移动时被触发
        self.cv_canvas1.mpl_connect('pick_event', on_pick)

    def normalize(self, matrix):
        min_val = np.min(matrix)
        max_val = np.max(matrix)
        # 防止除以零的情况
        if min_val == max_val:
            return np.zeros_like(matrix)
        # 归一化到 [0, 1]
        normalized = (matrix - min_val) / (max_val - min_val)
        # 线性转换到 [-1, 1]
        normalized = normalized * 2 - 1
        return normalized

    def calculate_energy_both_hands(self, path, band_width=20, sampling_rate=800):
        """ 左右手实验中计算左右导联组各自的能量矩阵 """

        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    matrix.append(row_data)
            return matrix

        emg_data = np.array(read_txt_to_matrix(path))
        n_points, n_channels = emg_data.shape  # 4000，8
        window_size = sampling_rate  # 800
        n_windows = 5  # 一秒一个窗口
        max_freq = 200  # 200
        min_freq = 40
        n_bands = self.ch_num

        # 为每个窗口的每个导联计算各频带能量
        intensities_lt = np.zeros((n_windows, n_channels, n_bands))  # 5*CH*8
        intensities_rt = np.zeros((n_windows, n_channels, n_bands))
        ''' 计算左手 '''
        for i in range(n_windows):
            for ch in self.lt_ch:
                # 获取当前窗口的数据
                data_segment = emg_data[i * window_size:(i + 1) * window_size, ch]
                # 执行FFT
                freq_data = np.fft.rfft(data_segment)
                freqs = np.fft.rfftfreq(window_size, 1 / sampling_rate)
                # 遍历每个频带计算能量
                for band in range(n_bands):
                    low_freq = min_freq + band * band_width
                    high_freq = low_freq + band_width
                    # 确定频带范围内的频率索引
                    freq_indices = np.where((freqs >= low_freq) & (freqs < high_freq))[0]
                    # 计算指定频带的能量
                    band_power = np.sum(np.abs(freq_data[freq_indices]) ** 2)
                    intensities_lt[i, ch, band] = band_power

        ''' 计算右手 '''
        for i in range(n_windows):
            for ch in self.rt_ch:
                # 获取当前窗口的数据
                data_segment = emg_data[i * window_size:(i + 1) * window_size, ch]
                # 执行FFT
                freq_data = np.fft.rfft(data_segment)
                freqs = np.fft.rfftfreq(window_size, 1 / sampling_rate)
                # 遍历每个频带计算能量
                for band in range(n_bands):
                    low_freq = min_freq + band * band_width
                    high_freq = low_freq + band_width
                    # 确定频带范围内的频率索引
                    freq_indices = np.where((freqs >= low_freq) & (freqs < high_freq))[0]
                    # 计算指定频带的能量
                    band_power = np.sum(np.abs(freq_data[freq_indices]) ** 2)
                    intensities_rt[i, ch, band] = band_power

        return intensities_lt, intensities_rt

    # 总得分
    def set_score(self, path, truth):
        # TODO: 加入算法评分
        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    matrix.append(row_data)
            return matrix

        def flatten_matrix(matrix):
            # Using list comprehension to flatten the matrix
            flattened = [item for row in matrix for item in row]
            return flattened

        ans = []

        temp_ans = read_txt_to_matrix(path)
        ans.append(temp_ans)
        data_all = np.array(ans)
        if self.bad_hand == 'left':
            data_all = data_all[:, :, self.lt_ch]
        else:
            data_all = data_all[:, :, self.rt_ch]
        data_all = torch.tensor(np.array(data_all), dtype=torch.float)
        print(data_all.shape)

        CUDA = True if torch.cuda.is_available() else False
        if CUDA:
            model_long = torch.load(get_abs_path('model/cxh_0.9231_trans_20240704130824.syv'),
                                     map_location='cuda:0')
        else:
            model_long = torch.load(get_abs_path('model/cxh_0.9231_trans_20240704130824.syv'),
                                     map_location='cpu')
        ans = torch.FloatTensor(
            [[0.00000, 0.60457, 0.29371, 0.00000],
            [0.60457, 0.00000, 0.72571, 0.25486],
            [0.29371, 0.58171, 0.00000, 0.64343],
            [0.00000, 0.25486, 0.64343, 0.00000]]
        )

        output = model_long(data_all, ans)  # 34*5
        print(f'output.shape = {output.shape}')  # torch.Size([34, 5])
        # clf_loads = lgb.Booster(model_file='model/static_model.txt')
        # probas = clf_loads.predict(flattened_data, num_iteration=clf_loads.best_iteration)
        output = torch.exp(output)
        output = output.cpu().detach().numpy()
        if truth == 'circle':
            self.myscore = output[0][0] * 100
        else:
            self.myscore = output[0][1] * 100

        self.score.parameterUpdate(self.myscore)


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
        window_size = 100  # 滑动窗口大小
        colors = ['lime', 'black', 'blue', 'red', 'magenta', 'cyan', 'brown', 'deepskyblue']

        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    matrix.append(row_data)
            return matrix

        data = np.array(read_txt_to_matrix(path))
        self._std_ax.clear()

        for channel in range(8):
            x = data[:, channel]
            sliding_mean = np.convolve(x, np.ones(window_size) / window_size, mode='valid')
            # 计算与滑动均值一致长度的窗口
            sliding_var = np.convolve((x[window_size - 1:] - sliding_mean) ** 2, np.ones(window_size) / window_size,
                                      mode='valid')
            sliding_std = np.sqrt(sliding_var)
            self._std_ax.plot(sliding_std, label=f'CH{channel + 1}', color=colors[channel])

        self._std_ax.set_title('Sliding Standard Deviation', fontproperties=self.myfont)
        self._std_ax.set_xlabel('Time Step')
        self._std_ax.set_ylabel('Standard Deviation')
        fontP = FontProperties()
        fontP.set_size('small')
        self._std_ax.legend(prop=fontP)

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
            self.curves[item].setData(x, y)  # 更新数据

    def plot_fft(self, path, Fs):
        y = []
        with open(path, 'r') as f:
            for line in f:
                data = line.strip().split()
                data = [float(item) for item in data[:-1]]
                y.append(data)
        yy = np.array(y)

        self.ax2.clear()
        fft_data = []
        for item in range(yy.shape[1]):
            x, result = self.FFT(Fs, yy[:, item])
            # self._dynamic_ax.plot(x, result + 60 * (7 - item))
            fft_data.append(result)

        self.ax2.get_xaxis().set_visible(False)
        self.ax2.get_yaxis().set_visible(False)

        im = self.ax2.imshow(fft_data, cmap='jet', aspect='auto', vmin=-25, vmax=100)
        self.ax2.set_title('spectrogram(FFT)', fontproperties=self.myfont)

        # 添加图例和标题
        if self.first:
            self.dynamic_canvas.figure.colorbar(im, ax=self.ax2)
            self.first = False

    def FFT(self, Fs, data):
        """
        对输入信号进行FFT
        :param Fs:  采样频率
        :param data:待FFT的序列
        :return:
        """
        L = len(data)  # 信号长度
        N = np.power(2, np.ceil(np.log2(L)))  # 下一个最近二次幂，也即N个点的FFT
        result = np.abs(fft(x=data, n=int(N))) / L * 2  # N点FFT
        axisFreq = np.arange(int(N / 2)) * Fs / N  # 频率坐标
        result = result[range(int(N / 2))]  # 因为图形对称，所以取一半
        return axisFreq, result

    # 绘制肌肉相关性图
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
        if self.bad_hand == 'left':
            data_all = data_all[:, :, self.lt_ch]
        else:
            data_all = data_all[:, :, self.rt_ch]
        data_all = data_all.transpose(1, 2)
        print(data_all.shape)
        adj = self.cosine_similarity_adjacency_matrix(data_all)
        print('adj:', adj.shape)

        initial = [[0.00000, 0.60457, 0.29371, 0.00000],
                   [0.60457, 0.00000, 0.72571, 0.25486],
                   [0.29371, 0.58171, 0.00000, 0.64343],
                   [0.00000, 0.25486, 0.64343,0.00000]]

        for i in range(len(initial)):
            for j in range(len(initial[i])):
                initial[i][j] *= 10

        self._adj_ax.clear()

        self._adj_ax.set_aspect('equal')

        self._adj_ax.get_xaxis().set_visible(True)
        self._adj_ax.get_yaxis().set_visible(True)
        tick_labels = [str(i) for i in range(1, 5)]

        if self.first2:
            self.first2 = False
            sns.heatmap(adj.numpy().squeeze(), cmap='RdYlGn', center=0, annot=False, ax=self._adj_ax,
                        cbar_kws={"shrink": 0.8},
                        xticklabels=tick_labels, yticklabels=tick_labels)
        else:
            sns.heatmap(adj.numpy().squeeze(), cmap='RdYlGn', center=0, annot=False, ax=self._adj_ax, cbar=False,
                        xticklabels=tick_labels, yticklabels=tick_labels)
        self._adj_ax.set_title('Muscle Relationship Matrix', fontproperties=self.myfont)

        self._adj_ax.figure.canvas.draw()

    # 计算余弦相似度
    def cosine_similarity_adjacency_matrix(self, batch_data):
        # 计算余弦相似性矩阵
        batch_data_normalized = torch.nn.functional.normalize(batch_data, dim=2)  # 单位化处理
        similarity_matrix = torch.matmul(batch_data_normalized, batch_data_normalized.transpose(2, 1))  # 计算余弦相似度

        # 将对角线上的元素置为0，即每个节点与自己的相似性为0
        diag_idx = torch.arange(batch_data.shape[1], device=batch_data.device).view(1, -1)
        similarity_matrix = similarity_matrix.clone()  # Make a copy to avoid modifying the original data
        similarity_matrix[:, diag_idx, diag_idx] = 0.0

        # 取绝对值
        # similarity_matrix = torch.abs(similarity_matrix)

        # 构建带权重的邻接矩阵
        adjacency_matrix = similarity_matrix

        return adjacency_matrix

    def plot_connectivity(self, path):
        def read_txt_to_matrix(file_path):
            matrix = []
            with open(file_path, 'r') as file:
                for line in file:
                    row_data = line.strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    matrix.append(row_data)
            return matrix

        def cosine_similarity(v1, v2):
            """计算两个向量v1和v2之间的余弦相似度."""
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            if norm_v1 == 0 or norm_v2 == 0:
                similarity = 0  # 或者设为其他适当的默认值
            else:
                similarity = dot_product / (norm_v1 * norm_v2)
            return similarity

        def build_similarity_matrix(data):
            """根据EMG信号数据构建相似度矩阵."""
            n_points, n_channels = data.shape
            similarity_matrix = np.zeros((n_channels, n_channels))

            for i in range(n_channels):
                for j in range(n_channels):
                    if i != j:
                        similarity_matrix[i, j] = cosine_similarity(data[:, i], data[:, j])
                    else:
                        similarity_matrix[i, j] = 0  # 自身与自身的相似度为0

            return similarity_matrix

        emg_data = np.array(read_txt_to_matrix(path))
        if self.bad_hand == 'left':
            emg_data = emg_data[:, self.lt_ch]
        else:
            emg_data = emg_data[:, self.rt_ch]
        adj = build_similarity_matrix(emg_data)
        adj = np.clip(np.exp(adj) - 0.7, None, 1)  # 这里数据放大，要不然看不出效果
        ''' 绘制肌肉信号余弦相似度，主线程完成,con是numpy '''
        # 清除之前的绘图
        self.analys_connect_canvas.figure.clf()  # 清除整个 Figure，包括所有 Axes 和颜色条
        self._connect_ax = self.analys_connect_canvas.figure.add_subplot(111, polar=True)  # 重新添加新的 Polar Axes
        self._connect_ax.set_title('Muscle Connectivity Graph', fontproperties=self.myfont)

        labels = ['1', '2', '3', '4']  # ['Trap', 'Delt Mid', 'Biceps', 'Triceps', 'Flex Carpi', 'Ext Carpi', 'Pecs', 'Lats']
        # 使用 plot_connectivity_circle 进行绘制
        plot_connectivity_circle(
            con=adj,
            node_names=labels,
            n_lines=10,
            # title='Muscle Connectivity Circle',
            ax=self._connect_ax,
            facecolor='#F8F4E1',  # '#FAF9F9',  # 更改背景颜色
            textcolor='black',  # 更改标签颜色
            fontsize_names=10,  # 更改标签字体大小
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

    # 绘制运动轨迹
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

        """ 时间窗口划分+静态模型推理 """

        def read_txt_to_sequences(file_path, chunk_size=250):
            sequences = []
            current_sequence = []

            line_counter = 0

            with open(file_path, 'r') as file:
                all = []
                for line in file:
                    all.append(line)

                while line_counter < len(all):
                    line_counter += 1

                    # Skip the first 800 lines
                    if line_counter <= 400:
                        continue
                    # 读取txt中原始的肌电数据
                    row_data = all[line_counter - 1].strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    current_sequence.append(row_data)

                    # If the current_sequence reaches the chunk_size, add it to sequences and reset
                    if len(current_sequence) == chunk_size:
                        sequences.append(current_sequence)
                        current_sequence = []
                        line_counter -= 200

                    # Stop reading after the last 200 rows
                    if line_counter > 31800:
                        break

            return sequences  # chunk_num,chunk_size,channel--> 如4000*8--> 34*300*8

        CUDA = True if torch.cuda.is_available() else False
        if CUDA:
            model_short = torch.load(get_abs_path('model/cxh_GCN_diy_zlx_short_20240704122956.syv'),
                                     map_location='cuda:0')
        else:
            model_short = torch.load(get_abs_path('model/cxh_GCN_diy_zlx_short_20240704122956.syv'),
                                     map_location='cpu')
        ans = torch.FloatTensor(
            [[0.00000, 0.60914, 0.33943, 0.20000, 0.00000, 0.00000, 0.61829, 0.74400],
             [0.60914, 0.00000, 0.79886, 0.66171, 0.35771, 0.34629, 0.77143, 0.58171],
             [0.33943, 0.58171, 0.00000, 0.81257, 0.58171, 0.60000, 0.00000, 0.00000],
             [0.20000, 0.66171, 0.81257, 0.00000, 0.73943, 0.68229, 0.00000, 0.00000],
             [0.00000, 0.35771, 0.58171, 0.73943, 0.00000, 0.97029, 0.00000, 0.00000],
             [0.00000, 0.34629, 0.60000, 0.68229, 0.97029, 0.00000, 0.00000, 0.00000],
             [0.61829, 0.77143, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486],
             [0.74400, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486, 0.00000]]
        )
        data = read_txt_to_sequences(path, 300)
        if self.bad_hand == 'left':
            data = data[:, :, self.lt_ch]
        else:
            data = data[:, :, self.rt_ch]
        print(f'window-sequence shape = {np.array(data).shape}')  # (34, 300, 4)
        flattened_data = torch.tensor(np.array(data), dtype=torch.float)
        output = model_short(flattened_data, ans)  # 34*5
        print(f'output.shape = {output.shape}')  # torch.Size([34, 5])
        # clf_loads = lgb.Booster(model_file='model/static_model.txt')
        # probas = clf_loads.predict(flattened_data, num_iteration=clf_loads.best_iteration)
        output = output.cpu().detach().numpy()
        # output = (1/-(output.cpu().detach())).numpy()

        x = []
        y = []
        for i in range(output.shape[0]):
            all_p = output[i][0] + output[i][1] + output[i][2] + output[i][3] + output[i][4]
            x_pos = (output[i][3] - output[i][4]) / all_p
            x.append(x_pos)
            y_pos = (output[i][2] - output[i][1]) / all_p
            y.append(y_pos)

        ''' 绘制轨迹图 '''
        self._static_ax.get_xaxis().set_visible(False)
        self._static_ax.get_yaxis().set_visible(False)
        self._static_ax.plot(x, y, marker='o', markersize=5, color=color1)  # 真实轨迹
        self._static_ax.set_title('Your Motion Feature Map vs Normal Individual\'s', fontproperties=self.myfont)

        x = []
        y = []
        # 打开文件并逐行读取数据
        with open(get_abs_path(r'normal_trajectory/avg_x' + str(position) + '.txt'), 'r') as file:
            for line in file:
                x.append(float(line.strip()))
        # 打开文件并逐行读取数据
        with open(get_abs_path(r'normal_trajectory/avg_y' + str(position) + '.txt'), 'r') as file:
            for line in file:
                y.append(float(line.strip()))
        # 将 x 和 y 合并成二维数组
        points = np.column_stack((x, y))

        def sliding_window_linear_trends(points, window_size=5, threshold_multiplier=2.0):
            trends = []
            current_trend = []
            trend_points = []
            i = 0

            def calculate_distance_from_line(point, model):
                """
                This function calculates the perpendicular distance from each point to the given line (model).
                """
                distances = []
                point_x, point_y = point
                # Line equation coefficients
                a = -model.coef_[0]
                b = 1
                c = -model.intercept_
                # Perpendicular distance formula
                distance = abs(a * point_x + b * point_y + c) / (a ** 2 + b ** 2) ** 0.5
                distances.append(distance)

                return np.array(distances)

            # Loop over the points starting from index 0
            while i < len(points) - window_size + 1:
                # Select the window of points
                window = points[i:i + window_size]

                # Fit a linear regression model to the window of points
                model = LinearRegression()
                model.fit(window[:, 0].reshape(-1, 1), window[:, 1])

                for j in window:
                    trend_points.append(j)
                i += 1  # Move the window forward by one
                while i < len(points) - window_size:
                    sample_distances = calculate_distance_from_line(points[i + window_size], model)
                    # print(sample_distances)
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

            # Add the last trend if it has enough points
            if len(trend_points) > 0:
                trends.append(np.array(trend_points))

            return trends

        # Run the sliding window linear trends algorithm
        trend_clusters = sliding_window_linear_trends(points)

        # Plot the results
        colors = ['red', 'green', 'blue', 'purple', 'orange', 'yellow', 'pink', 'cyan', 'magenta', 'grey']

        for i, trend in enumerate(trend_clusters):
            # 连接类内的点
            self._static_ax.plot(trend[:, 0], trend[:, 1], color=colors[i % len(colors)], marker='o', markersize=5,
                                 label=f'Trend {i + 1}')
            # 绘制类别之间的连接线
            if i > 0:
                prev_trend = trend_clusters[i - 1]
                # 连接前一个类别的最后一个点和当前类别的第一个点
                self._static_ax.plot([prev_trend[-1, 0], trend[0, 0]], [prev_trend[-1, 1], trend[0, 1]], color='black',
                                     linestyle='--')

        self._static_ax.figure.canvas.draw()

    # 得分、轨迹颜色
    def get_attention_color(self):
        return {
            'Focused': '#53ba20',  # 100
            'Unfocused': '#f69e35',  # 35
            'Drowsy': '#ba2020',  # 0
        }

    def get_back_color(self):
        return {
            'Focused': '#D5FFC0',  # 100
            'Unfocused': '#FFE3C0',  # 35
            'Drowsy': '#FFC0C0',  # 0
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
        '''发射当前文本变化的信号'''
        print(f'----------update analysis page----------------')
        self.updateAnalysis.emit(self.cb.currentText())
