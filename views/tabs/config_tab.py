from typing import List

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import *

from common import DEVICES, ELECTRODE_NAMES, get_abs_path
from components import *
from config import CONFIG


class ConfigTab(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.layout = QHBoxLayout()
        self.config_layout = QVBoxLayout()
        self.input_layout = QGridLayout()

        self.config_widget = QWidget(parent=self)
        self.electrode_widget = QWidget(parent=self)

        self.device_combobox = InputComboBox(items=DEVICES)
        self.sample_rate_input = InputSpinBox(200, 1000, 100, False)
        self.trans_rate_input = InputSpinBox(1, 50, 1, False)
        self.electrode_buttons: List[ElectrodeButton] = []

        # self.ok_config_button = ClickButton(text='Save', role='OK')
        self.ok_config_button = ClickButton(text='保存配置', role='OK')
        self.__init_ui()
        self.__set_config()

    def __init_ui(self):
        self.input_layout = QGridLayout()
        # self.input_layout.addWidget(TextLabel(text='Device Product'), 0, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='设备产品'), 0, 0, 1, 4)
        self.input_layout.addWidget(self.device_combobox, 1, 0, 1, 4)
        # self.input_layout.addWidget(TextLabel(text='Sampling Rate(Hz)'), 2, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='采样率(Hz)'), 2, 0, 1, 4)
        self.input_layout.addWidget(self.sample_rate_input, 3, 0, 1, 4)
        # self.input_layout.addWidget(TextLabel(text='Transmission Rate(Hz)'), 4, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='设备传输率(Hz)'), 4, 0, 1, 4)
        self.input_layout.addWidget(self.trans_rate_input, 5, 0, 1, 4)
        self.input_layout.setHorizontalSpacing(10)
        self.input_layout.setVerticalSpacing(15)

        self.config_layout.addLayout(self.input_layout)
        self.config_layout.addStretch(1)
        self.config_layout.addWidget(self.ok_config_button)
        self.config_layout.setSpacing(15)
        self.config_layout.setContentsMargins(30, 30, 30, 30)

        self.config_widget = QWidget(parent=self)
        self.config_widget.setFixedWidth(300)
        self.config_widget.setLayout(self.config_layout)
        self.config_widget.setObjectName('config_widget')
        self.config_widget.setStyleSheet('''
            #config_widget{
                border-right: 2 solid #eeeeee;
            }
        ''')

        self.layout.addWidget(self.config_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.electrode_widget.setObjectName('electrode_widget')
        self.electrode_widget.setStyleSheet(f'''
            #electrode_widget{{
                image: url({get_abs_path('static/img/10-20.svg')});
            }}
        ''')
        self.electrode_widget.setFixedSize(800, 640)
        for electrode in ELECTRODE_NAMES:
            self.electrode_buttons.append(ElectrodeButton(text=electrode, parent=self.electrode_widget))
        self.layout.addWidget(self.electrode_widget, alignment=Qt.AlignCenter)

        self.ok_config_button.clicked.connect(self.__on_save_config)
        CONFIG.config_input_changed_signal.connect(self.__set_config)

        self.setLayout(self.layout)

    def __on_save_config(self):
        CONFIG.on_device_changed(self.device_combobox.currentText())
        channel_num, channel_names = self.__get_channel_config()
        CONFIG.on_channel_changed(channel_num, channel_names)

    def __get_channel_config(self):
        channel_num = 0
        channel_names: List[str] = []
        for ele_btn in self.electrode_buttons:
            if ele_btn.selected:
                channel_num = channel_num + 1
                channel_names.append(ele_btn.electrode)
        print(channel_num, channel_names)
        return channel_num, channel_names

    def __set_config(self):
        for ele_btn in self.electrode_buttons:
            if ele_btn.electrode in CONFIG.channel_names:
                ele_btn.select()
            else:
                ele_btn.unselect()
        self.device_combobox.set_current_item(CONFIG.device)
        self.sample_rate_input.setValue(CONFIG.sample_rate)
        self.trans_rate_input.setValue(CONFIG.trans_rate)
