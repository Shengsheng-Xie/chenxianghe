'''信号采集界面的ui交互'''
import math

import numpy as np
from threading import Thread

import matplotlib as plt
import torch
from PyQt5.QtGui import *
import csv
from components import camera
import globals
plt.use('agg')
import pyqtgraph as pg
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from scipy.fftpack import fft
from PyQt5.QtWidgets import *
from PyQt5.Qt import Qt
from PyQt5.QtCore import *
from device import jidian_device
from components.clock import clock
from components.GIFbox import ImageBox
from components.muscle_direct_img import direct_img
import os

from experiment.both_hands.both_hands import both_hands

import pickle

import pyttsx3
import time
from components import *

import psutil #提示弹窗
from PyQt5.QtWidgets import QMessageBox
import cv2
from mne_connectivity.viz import plot_connectivity_circle

from common.utils import get_abs_path


class LeftvsRight_Form(QWidget):
    switch = pyqtSignal()
    direct = pyqtSignal()
    collect = pyqtSignal()
    trajsignal = pyqtSignal(np.ndarray,np.ndarray) # 绘制轨迹的信号
    connectsignal=pyqtSignal(np.ndarray)    # 连接矩阵的信号
    close_stimulator_serial = pyqtSignal()


    def __init__(self, imform, camera,parent = None):

        super(LeftvsRight_Form, self).__init__(parent=parent)

        self.information = imform  # 主界面传的信息
        self.camera=camera
        #确定实验范式类
        self.experience=both_hands()

        #时钟
        self.clock = clock(self.experience.re_time())
        self.clock.trigger.connect(self.end_of_action)

        self.path, self.name = os.path.split(get_abs_path(self.experience.re_path()))  # 展示图片路径
        self.position = -1  # 图片次序
        # #采集数据输出
        self.out_path = get_abs_path(rf'data/{self.information[1]}/{self.information[0]}')

        #仿真模式的设备接口
        self.simu_flag=imform[2]
        self.simu_file_pre=self.out_path # r'data/xmc_1/experience_3' # @@ 模拟文件所在路径

        # 定义device实例对象
        self.mydevice = jidian_device('127.0.0.1', 2100, 2101, self.experience.re_time(), self.out_path)
        self.mydevice.simu_file_pre=self.simu_file_pre
        self.mydevice.simu_flag= self.simu_flag

        self.test_num = self.experience.num  # 每个范式次数
        self.comp_num = 1  # 与test_num比较
        self.data = None


        self.mydevice.begin_recieve_trigger.connect(self.play_time_and_img)
        self.direct.connect(self.estimate)
        self.collect.connect(self.start_colect)

        """ 判断是否已经打开设备连接.exe """
        if self.is_process_running("yw-wirlesssdk.exe"):
            self.mydevice.ready_socket()

        # move_plot中的数据成员
        self.traj_fst = True    # 标志是否读取轨迹文件
        self.pre_row=0  # 上一次读取到的行
        self.trajx=[]   # 轨迹坐标
        self.trajy=[]
        self.out_info=[] # 读取到的数据
        self.end_flag=False # 动作结束的标志

        # connectivity
        self.last_row = 0  # 上一次读取到的行

        ''' 导联设置 '''
        self.bad_hand=self.information[4]
        self.ch_num = self.information[5]  # 总导联数
        self.lt_ch = self.information[6]  # 左手导联默认值
        self.rt_ch = [i for i in range(self.ch_num) if i not in self.information[6]]  # 右手导联默认值

        self.setupUi()



    def setupUi(self):

        self.setWindowTitle("jidian")

        font = QFont()
        # 设置字体的点大小
        font.setPointSize(10)

        #范式演示
        self.image = ImageBox(get_abs_path(self.experience.re_path()))    # 固定的pics
        self.img_dia = ImageBox(get_abs_path(self.experience.re_path()))  # 投影pics

        operate_layout = QVBoxLayout()

        layout2 = QVBoxLayout()
        layout2.addWidget(self.image)
        layout2.setAlignment(Qt.AlignVCenter)
        w = QWidget(self)
        w.setLayout(layout2)
        operate_layout.addWidget(w)

        str_collect_name='begin collecting'
        if self.simu_flag==True: str_collect_name='begin simulation'
        self.pushButton = ClickButton(str_collect_name)
        self.pushButton.setFont(font)
        self.pushButton.clicked.connect(self.start_collect_init)
        width1, height1 = globals.scale_size(300, 40)
        self.pushButton.setFixedSize(width1, height1)

        self.pushButton_2 = ClickButton("begin experiment")
        self.pushButton_2.setFont(font)
        self.pushButton_2.clicked.connect(self.next_terminate_collect)
        self.pushButton_2.setFixedSize(width1, height1)

        self.pushButton_3 = ClickButton("projection")
        font_2 = QFont()
        font_2.setPointSize(5)
        self.pushButton_3.setFont(font_2)
        self.pushButton_3.clicked.connect(self.open_dialog)
        self.pushButton_3.setFixedSize(width1, height1)

        layout_clock = QVBoxLayout()
        layout_clock.addWidget(self.pushButton_2)
        layout_clock.addWidget(self.pushButton_3)
        layout_clock.addWidget(self.clock)
        layout_clock.addWidget(self.pushButton)
        layout_clock.setAlignment(Qt.AlignHCenter)
        w_clock = QWidget(self)
        w_clock.setLayout(layout_clock)
        operate_layout.addWidget(w_clock)

        operate_layout.setSpacing(0)
        operate_layout.setContentsMargins(0,0,0,0)
        operate_layout.setAlignment(Qt.AlignVCenter)

        operate_widget = QWidget(self)
        operate_widget.setLayout(operate_layout)

        operate_widget.setObjectName('config_widget')

        operate_widget.setStyleSheet('''
            #config_widget {
                border-right: 2px solid #eeeeee;
                background-color: #C2DAFF;
                border-radius: 10px;
            }
        ''')

        all_layout = QHBoxLayout(self)
        width1, height1 = globals.scale_size(325, 750)
        operate_widget.setMinimumSize(width1, height1)
        all_layout.addWidget(operate_widget)

        """ 第二大列 """
        emg_layout = QVBoxLayout(self)

        # 摄像头控件  self.camera
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignHCenter)
        self.inti_camera_canvas()
        # 波形图
        self.graphWidget = pg.PlotWidget()
        self.init_wave_canvas() # 初始化graphWidget
        # 图片控件
        pic_widget = QWidget()
        self.direct_img = direct_img(1)
        self.direct_img.setBackground()
        hbox=QHBoxLayout()
        hbox.addWidget(self.direct_img)
        hbox.addWidget(self.graphWidget)
        hbox.addSpacing(5)
        hbox.setAlignment(Qt.AlignHCenter)
        pic_widget.setLayout(hbox)

        # 一些label
        cv_label = TextLabel('Real Trajectory')
        cv_label.setFont(font)
        cv_label.setAlignment(Qt.AlignHCenter)  # 设置文本水平居中对齐
        img_label = TextLabel('Muscle Strength')
        img_label.setFont(font)
        img_label.setAlignment(Qt.AlignHCenter)  # 设置文本水平居中对齐


        emg_layout.addWidget(cv_label)
        emg_layout.addWidget(self.video_label)
        # width1, height1 = globals.scale_size(int(1280*0.65), int(720*0.65))
        width1, height1 = globals.scale_size(int(1280 * 0.8), int(720 * 0.8))
        self.video_label.setMinimumSize(width1, height1)

        emg_layout.addWidget(pic_widget)
        emg_layout.setSpacing(5)
        emg_layout.setAlignment(Qt.AlignHCenter)

        emg_widget=QWidget()
        emg_widget.setLayout(emg_layout)


        all_layout.addWidget(emg_widget)
        all_layout.setSpacing(10)
        all_layout.setContentsMargins(10, 10, 10, 10)

        self.setLayout(all_layout)

        self.mydevice.change_label(self.experience.re_label(self.position))

        self.dialog = QDialog()
        layout_dia = QVBoxLayout(self.dialog)
        layout_dia.addWidget(self.img_dia)
        self.dialog.setLayout(layout_dia)
        self.dialog.finished.connect(self.close_dialog)

    def init_checklabel(self,checkbox,label):
        row1_layout=QHBoxLayout(self)
        row1=QWidget()
        row1_layout.addStretch(1)
        row1_layout.addWidget(checkbox)
        row1_layout.addWidget(label)
        row1_layout.addStretch(1)
        row1_layout.setSpacing(5)
        row1.setLayout(row1_layout)
        return row1

    def init_wave_canvas(self):
        self.mydevice.datasignal.connect(self.draw_wave)
        """ 设置动态波形图 """
        self.graphWidget.setBackground('w')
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

    def init_traj_canvas(self):
        self.trajsignal.connect(self.draw_trajectory)
        self.x_move = []  # 建立空的x轴数组和y轴数组
        self.y_move = []
        self._move_ax = self.move_canvas.figure.subplots()
        self._move_ax.figure.subplots_adjust(left=0.1, right=0.95, top=0.98, bottom=0.1)  # 占满空间
        # 设置横轴和纵轴的标签不显示
        self._move_ax.xaxis.set_visible(False)
        self._move_ax.yaxis.set_visible(False)

    def init_connect_canvas(self):
        self.connectsignal.connect(self.draw_connectivity)
        self.connect_ax = self.connect_canvas.figure.add_subplot(111, polar=True)  # 使用极坐标
        self.connect_ax.figure.subplots_adjust(left=0.1, right=0.95, top=0.98, bottom=0.1)  # 占满空间
        init_adj = [[0 for _ in range(8)] for _ in range(8)]
        self.connectsignal.emit(np.array(init_adj))  # 初始化图像

    def inti_camera_canvas(self):
        self.camera.change_pixmap.connect(self.update_image)
        self.camera.draw_flag = False  # 一开始先不画

    def update_image(self, img):
        ''' 接收子进程的图像，并返回给主进程，更新摄像头显示 '''
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        qt_img = QImage(imgRGB.data, imgRGB.shape[1], imgRGB.shape[0], imgRGB.strides[0], QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img)
        self.video_label.setPixmap(pixmap)

    def end_of_action(self):
        ''' 每个范式结束时调用的回调函数 '''
        self.camera.draw_flag=False
        # 保存轨迹到文件
        xtraj_lt,ytraj_lt,timeseq_lt,xtraj_rt,ytraj_rt,timeseq_rt=self.camera.get_trajectory()
        self.save_trajectory(xtraj_lt,ytraj_lt,timeseq_lt,xtraj_rt,ytraj_rt,timeseq_rt,filename=f'{self.out_path}/trajectory/both_{self.experience.label[self.position]}_traj.csv')
        # 比较左右手轨迹
        P = np.vstack((xtraj_lt, ytraj_lt))
        Q = np.vstack((xtraj_rt, ytraj_rt))
        ans=self.frechet_dist_corrected(P, Q)
        self.camera.shade_dist(ans)
        print(f'GOT frechet_dist_corrected(P, Q)={ans}')



    def save_trajectory(self, x_lt, y_lt,time_lt, x_rt, y_rt,time_rt,filename):
        ''' 存储cv轨迹 '''
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["x_lt", "y_lt","time_lt","x_rt","y_rt","time_rt"])
            for x_val, y_val,t_val,x_val2, y_val2,t_val2 in zip(x_lt, y_lt,time_lt, x_rt, y_rt,time_rt):
                writer.writerow([x_val, y_val,t_val,x_val2, y_val2,t_val2])

    def load_trajectory(self,truth,is_std=False):
        ''' 读取cv轨迹——分析界面用到 '''
        if is_std == False:  # 读刚刚存的,用于分析
            filename = f'{self.out_path}/trajectory/both_{truth}_traj.csv'
        else:
            filename = get_abs_path(f'std_data/std_trajectory/both_{truth}_traj.csv')

        x1, y1 ,time1= [], [],[]
        x2, y2, time2 = [], [], []
        try:
            with open(filename, mode='r') as file:
                reader = csv.reader(file)
                next(reader)  # Skip the header
                for row in reader:
                    x1.append(int(row[0]))
                    y1.append(int(row[1]))
                    time1.append(int(row[2]))
                    x2.append(int(row[3]))
                    y2.append(int(row[4]))
                    time2.append(int(row[5]))
        except FileNotFoundError:
            print(f"Error (load_trajectory): The file '{filename}' does not exist.So return x=[] and y=[]")

        if is_std == False:# 用于可视化，需要反转y
            y1 = [-it + 100 for it in y1]
            y2 = [-it + 100 for it in y2]

        return x1, y1,time1,x2, y2,time2


    #关闭打开独立窗口
    def close_dialog(self):
        self.image.show()
    def open_dialog(self):
        self.image.hide()
        self.dialog.show()


    #开始采集的初始化
    def start_collect_init(self):
        if self.simu_flag==False:   # 非simu才需要判断~
            """ 判断是否已经打开设备连接.exe """
            if not self.is_process_running("yw-wirlesssdk.exe"):
                QMessageBox.critical(self, "Error", "请先打开右上角的设备配置，确保肌电设备完成连接！", QMessageBox.Ok)
                return  # 如果进程未运行，则弹出提示框并返回，不执行后续操作

        self.image.rewind()
        self.img_dia.rewind()
        self.clean_all()  # 清空刚刚的可视化

        thread_say = Thread(target=self.say_start)
        thread_say.start()

        self.mydevice.num = self.mydevice.n_pre * self.mydevice.Fs
        self.mydevice.out_info = []
        self.mydevice.out_info_d = []
        self.mydevice.end = 0
        self.mydevice.end_l = 0
        self.mydevice.direct_num = 500
        self.mydevice.flag = True
        self.mydevice.begin_recieve = False
        self.mydevice.down_f = 500
        self.mydevice.num = self.mydevice.n_pre * self.mydevice.Fs

        # self.direct_img1.reset_color()
        # self.direct_img2.reset_color()



    #开始采集
    def start_colect(self):
        self.end_flag = False  # 标志一个动作即将开始

        if self.simu_flag==False:
            # 实时数据采集线程
            thread_device = Thread(target=self.mydevice.build_socket)
            thread_device.start()

        else:
            # simu模式
            self.play_time_and_img()  # 倒计时和声音
            self.mydevice.data_load()  # 载入simu数据，给模型分析
            # 模拟数据采集线程
            thread_collect=Thread(target=self.mydevice.collect_data_simu)
            thread_collect.start()

        # 摄像头模块记录轨迹
        self.camera.draw_flag = True
        self.camera.startTime=time.time()




    #开始采集的语音
    def say_start(self):
        engine = pyttsx3.init()  # 初始化语音引擎
        engine.setProperty('rate', 150)  # 设置语速
        engine.setProperty('volume', 1)  # 设置音量
        voices = engine.getProperty('voices')
        engine.setProperty('voice', voices[0].id)  # 设置第一个语音合成器
        engine.say("下面的实验范式是{}".format(self.experience.label[self.position]))
        engine.say('开始')
        engine.runAndWait()
        engine.stop()

        # 设置错误肌肉图片可见
        self.direct_img.show_background()
        self.direct_img.hide_label()

        self.collect.emit() # 语音播报结束-->start_colect

    # func：判断进程是否在执行，以检测设备连接.exe是否开启
    def is_process_running(self, process_name):
        # 采用遍历进程列表的方式。
        for proc in psutil.process_iter():
            if proc.name() == process_name:
                return True
        return False
    #开始采集的范式播放和计时
    def play_time_and_img(self):
        print('play_time_and_img is on the run')
        self.clock.work()
        self.image.play()
        self.img_dia.play()

    def clean_all(self):
        """ 每个范式结束后进入下一个范式前一定要调用该函数reset """
        self.pre_row = 0  # 静态model的轨迹 设置当前接收到数据为0行
        self.last_row = 0  # connectivity
        self.out_info = []
        self.trajx = []
        self.trajy = []
        self.end_flag = True  # 标志一个动作结束
        self.camera.clean_canvas()  # 清空摄像头画布
        init_adj = [[0 for _ in range(8)] for _ in range(8)]
        self.connectsignal.emit(np.array(init_adj))  # 清空connectivity画布
        self.trajsignal.emit(np.array(self.trajx), np.array(self.trajy))  # 清空轨迹画布
        for item in range(8):   # 清空波形图
            self.curves[item].setData([],[])


    #下一个范式
    def next_terminate_collect(self):
        self.clean_all()        # 清空刚刚的可视化

        if self.position == -1:
            self.pushButton_2.setText("next paradigm")

        if self.pushButton_2.text() == "finished":
            self.switch.emit()
        else:
            if self.comp_num >= self.test_num:
                self.position += 1

                if self.position < len(self.experience.label):
                    self.camera.set_traj(self.experience.label[self.position])  # 传给camera当前的范式id

                    self.true_path = self.path + '\\' + self.experience.re_label(self.position)+'.gif'
                    print(self.true_path)
                    if os.path.exists(self.true_path):
                        self.image.changeGIF(self.true_path)
                        self.img_dia.changeGIF(self.true_path)

                        print('draw')
                        print(self.experience.re_label(self.position))
                        self.mydevice.change_label(self.experience.re_label(self.position))
                        self.comp_num = 1
                else:
                    print("finished")
                    self.pushButton_2.setText("finished")

            else:
                self.comp_num += 1
                self.image.play()
                self.img_dia.play()

    def draw_wave(self,out_info):
        ''' 主线程实时更新波形图 '''
        out_info = np.array(out_info)
        print(f'accept datasignal={out_info.shape}')

        x = range(out_info.shape[0])
        for item in range(out_info.shape[1]):
            y = out_info[:, item] + 500 + (7 - item) * 1000
            self.curves[item].setData(x, y)  # 更新数据

        self.direct.emit()


    def calculate_connectivity(self,data):
        print('--Calculating connectivity2--')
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
        def build_similarity_matrix(data):  # 输入 T*C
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

        adj=build_similarity_matrix(data)
        adj = np.clip(np.exp(adj)-0.7, None, 1)  # 这里数据放大，要不然看不出效果
        print(adj.shape)
        self.connectsignal.emit(adj)  # 计算完成，绘制
    def draw_connectivity(self,con):
        ''' 绘制肌肉信号余弦相似度，主线程完成,con是numpy '''
        # 清除之前的绘图
        self.connect_canvas.figure.clf()  # 清除整个 Figure，包括所有 Axes 和颜色条
        self.connect_ax = self.connect_canvas.figure.add_subplot(111, polar=True)  # 重新添加新的 Polar Axes

        labels =  ['1', '2', '3', '4', '5', '6', '7', '8']#['Trap', 'Delt Mid', 'Biceps', 'Triceps', 'Flex Carpi', 'Ext Carpi', 'Pecs', 'Lats']
        nums=10
        # 使用 plot_connectivity_circle 进行绘制
        plot_connectivity_circle(
            con=con,
            node_names=labels,
            n_lines=nums,
            # title='Muscle Connectivity Circle',
            ax=self.connect_ax,
            facecolor='#F8F4E1',  # 更改背景颜色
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
        self.connect_canvas.draw()

    def calculate_trajectory(self,data):
        print('--Calculating static trajectory--')
        # 计算该窗口数据的坐标，加入轨迹数组中
        CUDA = True if torch.cuda.is_available() else False
        if CUDA:
            model_short = torch.load(get_abs_path('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv'),
                                     map_location='cuda:0')
        else:
            model_short = torch.load(get_abs_path('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv'),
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
        data = data.reshape(1, 300, 8)
        flattened_data = torch.tensor(np.array(data), dtype=torch.float)  # data:1*300*8
        output = model_short(flattened_data, ans)  # 1*5
        output = torch.flatten(output)
        print(f'output.shape = {output.shape}')  # torch.Size([1, 5])
        output = output.cpu().detach().numpy()
        all_p = output[0] + output[1] + output[2] + output[3] + output[4]
        x_pos = (output[3] - output[4]) / all_p
        y_pos = (output[2] - output[1]) / all_p
        self.trajx.append(x_pos)
        self.trajy.append(y_pos)
        self.trajsignal.emit(np.array(self.trajx),np.array(self.trajy))  # 计算完成，绘制
    def draw_trajectory(self,trajx,trajy):
        # 画出静态轨迹的槽函数
        for line in self._move_ax.lines:
            line.remove()
        self._move_ax.plot(trajx, trajy, marker='o', markersize=5, color='green')
        self._move_ax.figure.canvas.draw()


    def estimate(self):
        direct_info,end = self.mydevice.support_direct()
        if len(direct_info) > 0:
            self.estimate_result = []
            for i,j in zip(self.lt_ch,self.rt_ch):
                normal = np.mean(np.abs(direct_info[j].astype(float)))
                if normal != 0:
                    self.estimate_result.append((normal-np.mean(np.abs(direct_info[i].astype(float))))/normal)
                else:
                    self.estimate_result.append(0)

            id = np.argmax(np.array(self.estimate_result))

            self.direct_img.reset_picture(id)

    def frechet_dist_corrected(self,P, Q):
        """
        利用-frechet距离（动态规划法）-计算两个轨迹形状的相似度
        The input arrays P and Q should be of shape (2, n) and (2, m), where:
        - First and second rows contain the x and y coordinates respectively

        Parameters:
        - P: numpy array of shape (2, n)
        - Q: numpy array of shape (2, m)

        Returns:
        - float: the computed Frechet distance
        """
        # Function to calculate Euclidean distance between points in the trajectory
        def euclidean(p1, q1):
            return np.sqrt(np.sum((p1 - q1) ** 2))

        len_p = P.shape[1]
        len_q = Q.shape[1]
        if len_p==0 or len_q==0:    # 无轨迹则超大差距
            return 100

        # Create a matrix for dynamic programming
        ca = np.full((len_p, len_q), -1.0)

        # Recursive function to fill the matrix
        def dp(i, j):
            if ca[i, j] > -1:
                return ca[i, j]
            elif i == 0 and j == 0:
                ca[i, j] = euclidean(P[:, 0], Q[:, 0])
            elif i > 0 and j == 0:
                ca[i, j] = max(dp(i - 1, 0), euclidean(P[:, i], Q[:, 0]))
            elif i == 0 and j > 0:
                ca[i, j] = max(dp(0, j - 1), euclidean(P[:, 0], Q[:, j]))
            elif i > 0 and j > 0:
                ca[i, j] = max(min(dp(i - 1, j), dp(i - 1, j - 1), dp(i, j - 1)), euclidean(P[:, i], Q[:, j]))
            else:
                ca[i, j] = float('inf')

            return ca[i, j]

        # Compute the Frechet distance
        return dp(len_p - 1, len_q - 1)

    def read_normal(self):
        def read_txt_to_sequences(file_path):
            current_sequence = []

            line_counter = 0

            with open(file_path, 'r') as file:
                all = []
                for line in file:
                    all.append(line)

                while line_counter < len(all):
                    line_counter += 1

                    row_data = all[line_counter - 1].strip().split()
                    row_data = [float(item) for item in row_data[:-1]]
                    current_sequence.append(row_data)

                    if line_counter > 31800:
                        break

            return current_sequence

        self.data = np.abs(np.array(read_txt_to_sequences(get_abs_path(r'data/xmc_1/experience_3/' + self.experience.label[self.position] + '.txt'))))
        print('have read normal\'s data')

        from scipy.interpolate import make_interp_spline
        x = np.linspace(0, self.experience.re_time(), self.mydevice.Fs * 100 * self.experience.re_time())
        # print(x.shape)
        data = []
        for i in range(self.data.shape[1]):
            spl = make_interp_spline(x, self.data[:,i])
            y_smooth = spl(x)
            data.append(y_smooth)  # 获取平滑后的y轴数据

        self.data = np.array(data)

    def folder_to_main(self):
        return self.out_path
    def path_to_main(self):
        return os.path.join(self.out_path,r'{}{}'.format(self.experience.label[self.position], '.txt'))
    def Fs_to_main(self):
        return self.experience.re_time()*800
    def truth_to_main(self):
        return self.experience.label[self.position]
