'''无效代码？？？'''

from PyQt5.QtWidgets import QWidget, QHBoxLayout, QGridLayout, QVBoxLayout
from common import MAX_TIME_WINDOW, MIN_TIME_WINDOW, MAX_CHANNEL_SCALE, MIN_CHANNEL_SCALE, MAX_FILTER, MIN_FILTER
from components import *
from config import CONFIG
from devices import SimulateDevice
from plotter.plotter_raw_data import EEGPlotWidget


class WaveTab(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.layout = QHBoxLayout()
        self.input_layout = QGridLayout()
        self.config_layout = QVBoxLayout()

        self.config_widget = QWidget(parent=self)
        self.eeg_plot_widget = EEGPlotWidget(channel_num=CONFIG.channel_num, channel_names=CONFIG.channel_names,
                                             sample_rate=CONFIG.sample_rate, refresh_rate=CONFIG.trans_rate,
                                             time_window=CONFIG.time_window, channel_scale=CONFIG.channel_scale)

        self.window_input = InputSpinBox(min_value=MIN_TIME_WINDOW, max_value=MAX_TIME_WINDOW)
        self.scale_input = InputSpinBox(min_value=MIN_CHANNEL_SCALE, max_value=MAX_CHANNEL_SCALE, step_value=50)
        # self.filter_check_box = InputCheckBox(text='Set Bandpass Filter')
        self.filter_check_box = InputCheckBox(text='设置带通滤波')
        self.fmax_input = InputDoubleSpinBox(min_value=MIN_FILTER, max_value=MAX_FILTER)
        self.fmin_input = InputDoubleSpinBox(min_value=MIN_FILTER, max_value=MAX_FILTER)
        # self.apply_button = ClickButton(text='Apply', role='OK')
        self.apply_button = ClickButton(text='应用', role='OK')
        # self.plot_control_button = CheckableButton(check_text='Stop', uncheck_text='Start')
        self.plot_control_button = CheckableButton(check_text='关闭设备', uncheck_text='开启设备')

        self.device = SimulateDevice(sample_rate=CONFIG.sample_rate, trans_rate=CONFIG.trans_rate,
                                     channel_num=CONFIG.channel_num, filter=CONFIG.filter,
                                     fmin=CONFIG.fmin, fmax=CONFIG.fmax)
        self.__init_ui()
        self.__set_config()

    def __init_ui(self):
        self.input_layout = QGridLayout()
        # self.input_layout.addWidget(TextLabel(text='Window Size(s)'), 0, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='时间窗口大小(s)'), 0, 0, 1, 4)
        self.input_layout.addWidget(self.window_input, 1, 0, 1, 4)

        # self.input_layout.addWidget(TextLabel(text='Channel Scale(uV)'), 2, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='通道阈值(uV)'), 2, 0, 1, 4)
        self.input_layout.addWidget(self.scale_input, 3, 0, 1, 4)

        self.input_layout.addWidget(self.filter_check_box, 4, 0, 1, 4)

        # self.input_layout.addWidget(TextLabel(text='fMin(Hz)'), 5, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='高通滤波(Hz)'), 5, 0, 1, 4)
        self.input_layout.addWidget(self.fmin_input, 6, 0, 1, 4)
        # self.input_layout.addWidget(TextLabel(text='fMax(Hz)'), 7, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='低通滤波(Hz)'), 7, 0, 1, 4)
        self.input_layout.addWidget(self.fmax_input, 8, 0, 1, 4)

        self.input_layout.setHorizontalSpacing(10)
        self.input_layout.setVerticalSpacing(15)

        self.config_layout.addLayout(self.input_layout)
        self.config_layout.addStretch(1)
        self.config_layout.addWidget(self.apply_button)
        self.config_layout.addWidget(self.plot_control_button)
        self.config_layout.setContentsMargins(30, 30, 30, 30)
        self.config_layout.setSpacing(15)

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
        self.layout.setSpacing(0)
        self.layout.addWidget(self.eeg_plot_widget)

        self.filter_check_box.stateChanged.connect(self.fmax_input.on_enable_changed)
        self.filter_check_box.stateChanged.connect(self.fmin_input.on_enable_changed)
        self.apply_button.clicked.connect(self.__on_apply_config)
        self.plot_control_button.clicked.connect(self.__on_control_plot)
        self.device.plot_data_signal.connect(self.eeg_plot_widget.plotItem.plot_data)
        CONFIG.channel_changed_signal.connect(self.eeg_plot_widget.plotItem.on_channel_changed)
        CONFIG.channel_changed_signal.connect(self.device.on_channel_changed)
        CONFIG.time_window_changed_signal.connect(self.eeg_plot_widget.plotItem.on_time_window_changed)
        CONFIG.channel_scale_changed_signal.connect(self.eeg_plot_widget.plotItem.on_channel_scale_changed)
        CONFIG.filter_changed_signal.connect(self.device.on_filter_changed)
        CONFIG.config_input_changed_signal.connect(self.__set_config)

        self.setLayout(self.layout)
        self.device.start()

    def __set_config(self):
        self.window_input.setValue(CONFIG.time_window)
        self.scale_input.setValue(CONFIG.channel_scale)
        self.filter_check_box.setChecked(CONFIG.filter)
        self.fmin_input.set_enable(CONFIG.filter)
        self.fmax_input.set_enable(CONFIG.filter)
        self.fmin_input.setValue(CONFIG.fmin)
        self.fmax_input.setValue(CONFIG.fmax)

    def __on_apply_config(self):
        CONFIG.on_time_window_changed(self.window_input.value())
        CONFIG.on_channel_scale_changed(self.scale_input.value())
        CONFIG.on_filter_changed(self.filter_check_box.isChecked(),
                                 self.fmin_input.value(), self.fmax_input.value())

    def __on_control_plot(self, start):
        self.device.switch()

