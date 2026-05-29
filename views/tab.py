'''系统侧栏相关控件'''
import os
from typing import List
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPaintEvent, QPainter
from PyQt5.QtWidgets import QWidget, QStyle, QStyleOption, QTabWidget
from common import TAB_BAR_WIDTH
from components import TabButton
from views.tabs import ConfigTab, TrainTab, VisTab, UserTab
from views.tabs.loading import LoadingWindow
from analys_ui import Analys
from analysis_both_hands import Analysis_both_hands
from data_colect_ui import Ui_Form
from LeftvsRight_ui import LeftvsRight_Form
import globals
from threading import Thread
from components.camera import CameraWidget

from common.utils import get_abs_path

''' class TabBar 用于创建一个标签栏界面 '''
class TabBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.tab_num = 0
        self.tab_bar_width = TAB_BAR_WIDTH
        self.tab_btn: List[TabButton] = []
        self.__init_ui()

    def __init_ui(self):
        # 使子类的央样式生效 https://stackoverflow.com/questions/7276330/qt-stylesheet-for-custom-widget
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName('tab_bar')
        self.setStyleSheet('''
            #tab_bar{
                background-color:#e1e1e1;
            }
        ''')
        self.setFixedWidth(self.tab_bar_width)

    def add_tab_btn(self, icon, icon_slt, index):
        ''' 公有方法——添加按钮 '''
        btn = TabButton(icon, icon_slt, index, parent=self) # 创建了一个TabButton对象
        btn.move(0, self.tab_bar_width * self.tab_num)
        self.tab_num = self.tab_num + 1
        self.tab_btn.append(btn)                            # 将按钮添加到标签栏中

''' class TabView 管理各个tab的ui效果 '''
class TabView(QTabWidget):

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.__init_ui()

    def __init_ui(self):
        self.setObjectName('tab_widget')
        self.setStyleSheet('''
            QTabBar:tab{
                width: 0;
                height: 0;
            }
            #tab_widget{
                background-color: #ffffff;
            }
        ''')

    # 使子类的样式生效 https://stackoverflow.com/questions/67503789/pyqt5-stylesheet-and-inheritance-from-qwidget
    # 但是不能靠 self.setAttribute(Qt.WA_StyledBackground, True)，还是需要重写paintEvent
    def paintEvent(self, a0: QPaintEvent) -> None:
        opt = QStyleOption()
        opt.initFrom(self)
        painter = QPainter(self)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_Widget, opt, painter, self)


''' class Tab 整个边栏 '''
class Tab:

    def __init__(self, information,parent=None):
        super().__init__()
        self.tab_bar = TabBar(parent=parent)
        self.tab_view = TabView(parent=parent)

        self.user_tab = UserTab(information,parent=parent)

        self.load_tab = LoadingWindow()
        '''初始化摄像头控件'''
        self.camera = CameraWidget()
        '''初始化各界面'''
        self.tab_num = 0
        self.current_tab_index = 0

        if information[0]!=globals.MODE_BOTH_HANDS:
            self.page1 = Ui_Form(information,self.camera,parent)
            self.page2 = Analys(parent)
            self.bothhands_flag=False
        elif information[0]==globals.MODE_BOTH_HANDS:
            self.page1 = LeftvsRight_Form(information, self.camera, parent)
            self.page2 = Analysis_both_hands(information, parent)
            self.bothhands_flag=True
            self.badhand=information[3]


        self.page2.updateAnalysis.connect(self.update_analysis)
        ''' 启动摄像头线程 '''
        self.camera_thread = Thread(target=self.camera.start)
        self.camera_thread.start()  # 主线程->摄像头子进程

        self.__init_ui()

    def __init_ui(self):
        self.__add_tab(self.user_tab, 'user', 'user.png', 'user-w.png') # 0
        self.__add_tab(self.page1, 'single_hand', 'config.png', 'config-w.png')  # 1
        # self.__add_tab(self.train_tab, 'train', 'train.png', 'train-w.png')
        self.__add_tab(self.page2, 'report', 'vis.png', 'vis-w.png')   # 2
        self.tab_view.addTab(self.load_tab, 'loading')  # 3
        self.USER=0
        self.SINGLE_HAND=1
        self.REPORT=2
        self.LOADING=3  # loading 页面idx


        self.tab_view.setCurrentIndex(self.current_tab_index)
        self.tab_bar.tab_btn[self.current_tab_index].select()

    def __add_tab(self, tab, tab_name, tab_icon, tab_icon_slt):
        # add tab for QTabWidget
        self.tab_view.addTab(tab, tab_name)
        tab_index = self.tab_num
        # add tab button
        self.tab_bar.add_tab_btn(tab_icon, tab_icon_slt, index=tab_index)
        self.tab_bar.tab_btn[tab_index].selected_signal.connect(self.__on_switch_tab)
        self.tab_num = self.tab_num + 1

    def __on_switch_tab(self, index):
        if index == self.current_tab_index:
            return
        # self.tab_view.setCurrentIndex(index)
        self.tab_bar.tab_btn[self.current_tab_index].unselect()
        self.tab_bar.tab_btn[index].select()
        self.current_tab_index = index

        if self.bothhands_flag==False:
            self.camera.clean_canvas()
            self.camera.setmode('right')
        else:
            self.camera.clean_canvas()
            self.camera.setmode('both')

        self.tab_view.setCurrentIndex(index)

        if(index==self.REPORT):
            ''' 进入分析界面就创建分析的进程并显示等待画面 '''
            self.tab_view.setCurrentIndex(self.LOADING)                             # loading
            t = self.page1.truth_to_main()
            self.page2.add_items_from_directory(self.page1.folder_to_main(), t)     # 主线程更新下拉框
            p = Thread(target=self.process,args=(t,))
            p.start()                                                               # 执行analize

    def update_analysis(self,truth):
        ''' 信号updateAnalysis--> 槽update_analysis'''
        self.tab_view.setCurrentIndex(self.LOADING)     # loading
        self.page2.add_items_from_directory(self.page1.folder_to_main(), truth)  # 主线程更新下拉框
        p = Thread(target=self.process, args=(truth,))
        p.start()                                       # 执行analize

    def process(self,truth):
        truth = str(truth)                                              # 统一转为字符串
        path = get_abs_path(f'{self.page1.folder_to_main()}/{truth}.txt')  # 当前要处理的文件，注意不用file_to_main,而用folder+标签的方式
        sample_label = truth
        if truth.startswith('f'):
            truth = truth[1]
        truth = int(truth)

        if os.path.exists(path):
            print(f'@@ os.path.exists({path}) is ture')
            if self.bothhands_flag==False:  # 单手实验
                xtraj, ytraj, timeseq = self.page1.load_trajectory(sample_label, is_std=False) # 读取cv轨迹
                self.page2.plot_fft(path, self.page1.Fs_to_main())      # 计算和绘制频谱图
                self.page2.plot_wave(path)                              # 绘制波形图
                self.page2.set_score(path, truth)                       # 计算分数
                self.page2.plot_move(path, truth)                       # 计算并绘制计算的轨迹
                self.page2.plot_adj(path)                               # 计算并绘制 cos(x)矩阵
                self.page2.plot_connectivity(path)                      # 计算并绘制相关性矩阵
                self.page2.plot_cv(path,truth,xtraj,ytraj,timeseq)      # 分析并绘制实时轨迹
                self.page2.plot_window_std(path)                        # 计算并绘制滑动窗口标准差
            else:                           # 双手实验
                x1, y1, time1,x2,y2,time2 = self.page1.load_trajectory(truth,is_std=False)  # 读取cv轨迹
                self.page2.plot_fft(path, self.page1.Fs_to_main())  # 计算和绘制频谱图
                self.page2.plot_wave(path)  # 绘制波形图
                self.page2.set_score(path, truth)  # 计算分数
                self.page2.plot_adj(path)  # 计算并绘制 cos(x)矩阵
                self.page2.plot_connectivity(path)  # 计算并绘制相关性矩阵
                self.page2.plot_cv_both_hands(path,self.badhand,x1,y1,time1,x2,y2,time2)
                self.page2.plot_window_std(path)  # 计算并绘制滑动窗口标准差

        self.tab_view.setCurrentIndex(self.REPORT)    # analize完成 回到分析界面
