'''实验选择界面ui'''
import os

from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import *
from PyQt5.Qt import QPixmap, QPoint, Qt, QPainter, QIcon
from PyQt5 import QtCore, QtGui
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtSerialPort import QSerialPortInfo
from PyQt5.QtCore import *
from components import *
import globals
from components.buttons import StyledRadioButton
from config_both_hands_ui import ConfigDialog

from common.utils import get_abs_path

class MyQComboBox(QWidget):
    selection_changed = pyqtSignal(str)

    def __init__(self):
        super(MyQComboBox, self).__init__()
        self.init_UI()

    def init_UI(self):
        layout = QVBoxLayout()
        self.label = TextLabel('Experiment Mode')
        font = QFont()
        font.setPointSize(12)
        self.label.setFont(font)

        self.cb = InputComboBox()
        self.cb.addItem('experience_partial')
        self.cb.addItem('experience_partial_2')
        self.cb.addItem('experience_1')
        self.cb.addItem('experience_2')
        self.cb.addItem('number_experiment')
        self.cb.addItem('experience_4')
        self.cb.addItem('experience_017')
        self.cb.addItem('sequential_experiment')
        self.cb.addItem(globals.MODE_BOTH_HANDS)

        self.cb.setCurrentText('number_experiment')
        self.cb.currentIndexChanged.connect(self.selectionChange)

        layout.addWidget(self.label)
        layout.addWidget(self.cb)

        layout.setAlignment(Qt.AlignVCenter)
        self.setLayout(layout)

    def selectionChange(self, i):
        self.selection_changed.emit(self.cb.currentText())
        self.label.adjustSize()
        print('current index', i, 'selection changed', self.cb.currentText())

class MyQComboBox_model(QWidget):
    def __init__(self):
        super(MyQComboBox_model, self).__init__()
        self.init_UI()

    def init_UI(self):
        layout = QVBoxLayout()
        self.label = TextLabel('Evaluation Model')
        font = QFont()
        font.setPointSize(12)
        self.label.setFont(font)

        self.cb = InputComboBox()
        self.cb.addItem('GCN')
        self.cb.addItem('Transformer')
        self.cb.currentIndexChanged.connect(self.selectionChange)

        layout.addWidget(self.label)
        layout.addWidget(self.cb)

        layout.setAlignment(Qt.AlignVCenter)
        self.setLayout(layout)

    def selectionChange(self, i):
        self.label.adjustSize()
        print('current index', i, 'model name=', self.cb.currentText())

class Main_Ui_Form(QWidget):

    switch = pyqtSignal()
    switch2 = pyqtSignal()

    def __init__(self, new_name=None):
        super(Main_Ui_Form, self).__init__()
        self.new = new_name
        self.is_both=False  # 是否为双手实验
        self.hand='left'
        self.channelnum=8
        self.left_channels=[0,1,2,3]
        self.setupUi()

    def setupUi(self):
        self.setWindowTitle("EMG 肌电采集")
        self.setWindowIcon(QIcon(get_abs_path("img/img/logo.png")))
        width1, height1 = globals.scale_size(600, 700)
        self.setFixedSize(width1, height1)
        self.label_open = TextLabel('Welcome to our EMG System : )')
        self.label_open.setAlignment(Qt.AlignHCenter)
        font = QFont()
        font.setPointSize(15)
        self.label_open.setFont(font)

        self.pushButton = ClickButton("begin")
        font = QFont()
        font.setPointSize(10)
        self.pushButton.setFont(font)
        self.pushButton.clicked.connect(self.start_collect)
        width1, height1 = globals.scale_size(150, 40)
        self.pushButton.setFixedSize(width1, height1)

        self.pushButton2 = ClickButton("newly construct")
        font = QFont()
        font.setPointSize(10)
        self.pushButton2.setFont(font)
        self.pushButton2.clicked.connect(self.new_con)
        self.pushButton2.setFixedSize(width1, height1)

        self.combobox = MyQComboBox()
        self.combobox.selection_changed.connect(self.handle_combobox_selection)

        if self.new is not None:
            self.combobox.cb.addItem(self.new)

        self.label_name = TextLabel('Name:')
        self.edit_name = InputLineEdit('Please input the name')
        # self.edit_name = InputLineEdit('b8_')
        self.label_name.setBuddy(self.edit_name)

        self.combobox2 = MyQComboBox_model()

        self.label_rb = TextLabel('Data Acquisition Mode')
        self.rb1 = StyledRadioButton('Signal Simulation', self)
        self.rb2 = StyledRadioButton('Real-time Reception', self)
        font = QFont()
        font.setPointSize(12)
        self.label_rb.setFont(font)
        self.rb1.setChecked(True)

        wrb = QWidget(self)
        layout_rb = QVBoxLayout()
        layout_rb.setAlignment(Qt.AlignHCenter)
        layout_rb.addWidget(self.label_rb, alignment=Qt.AlignHCenter)

        wrb_check = QWidget(self)
        layout_rb_check = QHBoxLayout()
        layout_rb_check.addWidget(self.rb1)
        layout_rb_check.addSpacing(100)
        layout_rb_check.addWidget(self.rb2)
        wrb_check.setLayout(layout_rb_check)

        layout_rb.addWidget(wrb_check)
        wrb.setLayout(layout_rb)

        self.label_stimulate = TextLabel('Electrical Stimulation Selection')
        self.rb_stimulate = StyledRadioButton('Electrical Stimulation', self)
        font = QFont()
        font.setPointSize(12)
        self.label_stimulate.setFont(font)
        self.rb_stimulate.setChecked(False)

        wst = QWidget(self)
        layout_st = QVBoxLayout()
        layout_st.setAlignment(Qt.AlignHCenter)
        layout_st.addWidget(self.label_stimulate)
        layout_st.addSpacing(10)
        layout_st.addWidget(self.rb_stimulate, alignment=Qt.AlignHCenter)
        wst.setLayout(layout_st)

        layout = QVBoxLayout()

        w = QWidget(self)
        width1, height1 = globals.scale_size(500, 100)
        w.setFixedSize(width1, height1)

        layout_name = QHBoxLayout()
        layout_name.addWidget(self.label_name)
        layout_name.addWidget(self.edit_name)
        layout_name.setAlignment(Qt.AlignLeft)

        w.setLayout(layout_name)
        layout.addStretch(1)
        layout.addWidget(self.label_open)
        layout.addStretch(1)
        layout.addWidget(w)
        layout.addWidget(self.combobox)
        layout.addStretch(1)
        layout.addWidget(self.combobox2)

        # layout.addWidget(self.label_rb)
        # layout.addStretch(1)
        # layout.addWidget(self.label_stimulate)

        layout.addWidget(wrb)
        layout.addWidget(wst)

        # layout.addWidget(wrb)

        layout.addStretch(2)

        self.button_layout = QHBoxLayout()
        self.button_layout.addWidget(self.pushButton)
        self.button_layout.addWidget(self.pushButton2)

        self.new_button = None  # Placeholder for the new button

        w2 = QWidget(self)
        w2.setLayout(self.button_layout)
        layout.addWidget(w2)

        layout.addStretch(2)
        layout.setAlignment(Qt.AlignCenter)
        self.setLayout(layout)

    def start_collect(self):
        '''检查电刺激设备是否连接'''
        if self.rb_stimulate.isChecked():
            available_ports = QSerialPortInfo.availablePorts()
            com3_flag = False
            for port in available_ports:
                if port.portName() == 'COM6':
                    com3_flag = True
                    if port.description() != 'USB-SERIAL CH340':
                        QMessageBox.critical(self, "Error", "Error device connected to COM3!", QMessageBox.Ok)
                        return
                    else:
                        break
            if com3_flag == False:
                QMessageBox.critical(self, "Error", "No device connected to COM3!", QMessageBox.Ok)
                return

        if self.combobox.cb.currentText() == "number_experiment":
            folder_path = get_abs_path(f'data/{self.edit_name.text()}/experience_3')
        else:
            folder_path = get_abs_path(f'data/{self.edit_name.text()}/{self.combobox.cb.currentText()}')
        print(folder_path)
        if self.rb1.isChecked():
            if os.path.exists(folder_path) and os.path.isdir(folder_path):
                self.switch.emit()
            else:
                QMessageBox.critical(self, "Error", "离线数据不存在，请重新输入实验信息！", QMessageBox.Ok)
        else:
            self.switch.emit()

    def new_con(self):
        self.switch2.emit()

    def imform_text(self):
        information = []

        information.append(self.combobox.cb.currentText())
        information.append(self.edit_name.text())
        information.append(self.rb1.isChecked())
        information.append(self.rb_stimulate.isChecked())
        if self.is_both:
            information.append(self.hand)
            information.append(self.channelnum)
            information.append(self.left_channels)

        print(information)
        return information

    def handle_combobox_selection(self, text):
        if text == globals.MODE_BOTH_HANDS:
            self.is_both=True
            if not self.new_button:
                self.new_button = ClickButton("Configure")
                self.new_button.clicked.connect(self.show_config_dialog)
                font = QFont()
                font.setPointSize(10)
                self.new_button.setFont(font)
                self.button_layout.insertWidget(0, self.new_button)
        else:
            self.is_both = False
            if self.new_button:
                self.new_button.setParent(None)
                self.new_button = None

    def show_config_dialog(self):
        self.dialog = ConfigDialog(self)
        self.dialog.bothhandconfig_signal.connect(self.updateinfo)
        self.dialog.exec_()

    def updateinfo(self,hand, x, selected_values):
        self.hand=hand
        self.channelnum=x
        self.left_channels=selected_values
