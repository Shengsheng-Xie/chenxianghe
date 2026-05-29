# 用户界面的tab
import pickle

from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import *

from common import get_abs_path
from components import *

from PyQt5.Qt import Qt

from experiment.experience1.experience1 import experience_1
from experiment.experience2.experience2 import experience_2
from experiment.experience3.experience3 import experience_3
from experiment.experience4.experience4 import experience_4
from experiment.experience_017.experience017 import experience_017
from experiment.experience_partial.experience_partial import experience_partial
from experiment.experience_partial_2.experience_partial_2 import experience_partial_2
from experiment.sequential_experiment.sequential_experiment import sequential_ex
from config_both_hands_ui import ConfigDialog
import globals
from experiment.both_hands.both_hands import both_hands


class UserTab(QWidget):

    def __init__(self, inform, parent=None):
        super().__init__(parent=parent)
        self.tab_layout = QVBoxLayout()
        self.tab_layout.setAlignment(Qt.AlignLeft)
        self.inform = inform

        self.user_info_layout = QVBoxLayout()
        self.user_basic_info_layout = QHBoxLayout()
        self.user_basic_text_info_layout = QGridLayout()

        self.user_info_widget = QWidget(parent=self)

        self.user_avatar_widget = QWidget(parent=self)

        self.experience = None
        self.get_experience()



        self.__init_ui()


    def __init_ui(self):

        # right: user information
        self.user_avatar_widget.setStyleSheet(f'''
            QWidget{{
              image: url({get_abs_path('img/img/default.svg')});
            }}
        ''')
        self.user_avatar_widget.setFixedSize(200, 240)
        self.user_basic_info_layout.addWidget(self.user_avatar_widget)
        self.user_basic_info_layout.setContentsMargins(0, 0, 0, 0)

        self.user_basic_text_info_layout.setColumnStretch(0, 1)
        self.user_basic_text_info_layout.setColumnStretch(2, 2)

        user_name = 'Name: '+self.inform[1]
        experience_name = 'Experience: '+self.inform[0]
        # user_name, user_gender, user_age, user_exp_times, user_exp_time, user_remark = self.__get_user_detail()


        self.user_name_label = TextLabel(user_name)
        self.user_basic_text_info_layout.addWidget(self.user_name_label, 0, 0)

        self.experience_name_label = TextLabel(experience_name)
        self.user_basic_text_info_layout.addWidget(self.experience_name_label, 1, 0)

        self.ex_time = TextLabel('Paradigm time: '+str(self.experience.time))
        self.user_basic_text_info_layout.addWidget(self.ex_time, 2, 0)

        self.ex_num = TextLabel('paradigm num: '+str(self.experience.num))
        self.user_basic_text_info_layout.addWidget(self.ex_num, 3,0)


        self.user_basic_info_layout.addLayout(self.user_basic_text_info_layout)
        self.user_info_layout.addLayout(self.user_basic_info_layout)

        self.user_info_layout.addStretch(1)
        self.user_info_layout.setSpacing(10)
        self.user_info_layout.setContentsMargins(20, 15, 20, 15)
        self.user_info_widget.setLayout(self.user_info_layout)

        # tab layout
        self.tab_layout.addWidget(self.user_info_widget)
        self.tab_layout.setContentsMargins(0, 0, 0, 0)
        self.tab_layout.setSpacing(0)


        self.setLayout(self.tab_layout)


    def get_experience(self):
        if self.inform[0] == "experience_1":
            self.experience = experience_1()
        elif self.inform[0] == "experience_2":
            self.experience = experience_2()
        elif self.inform[0] == "number_experiment":
            self.experience = experience_3()
        elif self.inform[0] == "experience_4":
            self.experience = experience_4()
        elif self.inform[0] == "experience_017":
            self.experience = experience_017()
        elif self.inform[0] == "experience_partial":
            self.experience = experience_partial()
        elif self.inform[0] == "experience_partial_2":
            self.experience = experience_partial_2()
        elif self.inform[0] == "sequential_experiment":
            self.experience = sequential_ex()
        elif self.inform[0]==globals.MODE_BOTH_HANDS:
            self.experience=both_hands()
        else:
            with open(self.inform[0] + ".pkl", "rb") as file:
                loaded_class = pickle.load(file)
            self.experience = loaded_class()

    # def init_for_both_hands(self):
    #     font = QFont()
    #     font.setPointSize(10)# 设置字体的点大小
    #     widget=QWidget()
    #     layout=QVBoxLayout()
    #
    #     self.config_button = ClickButton("configure")
    #     self.config_button.clicked.connect(self.show_config_dialog)
    #     self.config_button.setFont(font)
    #
    #     layout.addWidget(self.config_button)
    #
    #     layout.setAlignment(Qt.AlignLeft)
    #     layout.setContentsMargins(20,20,20,20)
    #     widget.setLayout(layout)
    #
    #     return widget
    #
    # def show_config_dialog(self):
    #     dialog = ConfigDialog(self)
    #     dialog.exec_()
