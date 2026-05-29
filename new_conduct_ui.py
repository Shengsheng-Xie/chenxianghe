'''新实验 的ui界面和基本交互逻辑'''
import importlib
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import *
from PyQt5.Qt import QPixmap, QPoint, Qt, QPainter, QIcon
from PyQt5 import QtCore, QtGui
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import *
from components import *
from experiment.experience import experience
import os
import glob
import pickle
import globals

class New_ui(QWidget):

    switch = pyqtSignal(str)

    def __init__(self):

        super(New_ui, self).__init__()

        self.setupUi()

    def setupUi(self):
        self.setWindowTitle("newly construct")
        width1, height1 = globals.scale_size(600, 400)
        self.setFixedSize(width1, height1)

        self.pushButton = ClickButton("comfirm")
        self.pushButton.clicked.connect(self.re_init)
        width1, height1 = globals.scale_size(300, 40)
        self.pushButton.setFixedSize(width1, height1)

        self.label_name = TextLabel('Name:')
        self.edit_name = InputLineEdit('Please input the name')
        width1, height1 = globals.scale_size(100, 40)
        self.label_name.setFixedSize(width1, height1)
        width1, height1 = globals.scale_size(400, 40)
        self.edit_name.setFixedSize(width1, height1)
        self.label_name.setBuddy(self.edit_name)

        self.label_time = TextLabel('Time:')
        self.edit_time = InputSpinBox(0,50,1)
        width1, height1 = globals.scale_size(100,40)
        self.label_time.setFixedSize(width1, height1)
        width1, height1 = globals.scale_size(400,40)
        self.edit_time.setFixedSize(width1, height1)
        self.label_time.setBuddy(self.edit_time)

        self.label_num = TextLabel('Number:')
        self.edit_num = InputSpinBox(0,100,5)
        width1, height1 = globals.scale_size(100, 40)
        self.label_num.setFixedSize(width1, height1)
        width1, height1 = globals.scale_size(400, 40)
        self.edit_num.setFixedSize(width1, height1)
        self.label_num.setBuddy(self.edit_num)

        self.choose = ClickButton("choose")
        self.choose.clicked.connect(self.get_path)
        width1, height1 = globals.scale_size(100, 40)
        self.choose.setFixedSize(width1, height1)
        self.edit_dir = InputLineEdit('Please choose directory')
        width1, height1 = globals.scale_size(400, 40)
        self.edit_dir.setFixedSize(width1, height1)

        layout = QVBoxLayout()

        w = QWidget(self)
        layout_name = QHBoxLayout()
        layout_name.addWidget(self.label_name)
        layout_name.addWidget(self.edit_name)
        layout_name.setAlignment(Qt.AlignCenter)
        w.setLayout(layout_name)

        w1 = QWidget(self)
        layout_time = QHBoxLayout()
        layout_time.addWidget(self.label_time)
        layout_time.addWidget(self.edit_time)
        layout_time.setAlignment(Qt.AlignCenter)
        w1.setLayout(layout_time)

        w2 = QWidget(self)
        layout_num = QHBoxLayout()
        layout_num.addWidget(self.label_num)
        layout_num.addWidget(self.edit_num)
        layout_num.setAlignment(Qt.AlignCenter)
        w2.setLayout(layout_num)

        w3 = QWidget(self)
        layout_dir = QHBoxLayout()
        layout_dir.addWidget(self.choose)
        layout_dir.addWidget(self.edit_dir)
        layout_dir.setAlignment(Qt.AlignCenter)
        w3.setLayout(layout_dir)

        w4 = QWidget(self)
        layout_button=QHBoxLayout()
        layout_button.addWidget(self.pushButton)
        layout_button.setAlignment(Qt.AlignCenter)
        w4.setLayout(layout_button)

        layout.addStretch(1)
        layout.addWidget(w)
        layout.addWidget(w1)
        layout.addWidget(w2)
        layout.addWidget(w3)
        layout.addStretch(1)
        layout.addWidget(w4)
        layout.addStretch(1)
        layout.setAlignment(Qt.AlignCenter)
        self.setLayout(layout)

    def re_init(self):
        path = self.edit_dir.text()+'\\0.gif'
        print(path)
        label = []
        i = 0
        for root, dirs, files in os.walk(self.edit_dir.text(), topdown=False):
            for file in files:
                if file.endswith('.gif') or file.endswith('.png') or file.endswith('.jpg'):
                    label.append(os.path.splitext(file)[0])
                    print(file)

            dirs.clear()  # 清空dirs列表，避免进入子目录
        print(label)
        time = self.edit_time.text()
        print(time)
        num = self.edit_num.text()
        finished(path, label, time, num, self.edit_name.text())
        self.switch.emit(self.edit_name.text())


    def get_path(self):
        path = QFileDialog.getExistingDirectory(self, "请选择文件", "/")
        self.edit_dir.setText(path)


def finished(my_path, my_label, my_time, my_num, name):
    # 动态创建类
    class_name = name
    class_base = (experience,)  # 继承自MyClass，如果不需要继承可以省略
    class_attrs = {
        "__init__": lambda self, path=my_path, label=my_label, time=my_time, num = my_num: experience.__init__(self, path, label,
                                                                                                 time, num)  # 动态定义构造函数
    }
    MyDynamicClass = type(class_name, class_base, class_attrs)

    # 保存类到文件
    filename = "{}.pkl".format(name)

    try:
        module_name = "dynamic_class"  # 动态创建类保存的模块名
        with open("{}.py".format(module_name), "w") as file:
            file.write("from experiment.experiment import experiment\n\n")
            file.write("class {}(experiment):\n".format(class_name))
            file.write("    def __init__(self, path=r\"{}\", label={}, time={}, num={}):\n".format(my_path,my_label,my_time,my_num))
            file.write("        super().__init__(path, label, time, num)\n")
        module = importlib.import_module(module_name)
        MyDynamicClass = getattr(module, class_name)

        with open(filename, "wb") as file:
            pickle.dump(MyDynamicClass, file)
    except Exception as e:
        print("Exception:", str(e))
