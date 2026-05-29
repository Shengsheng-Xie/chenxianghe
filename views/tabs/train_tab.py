from PyQt5.QtWidgets import *

from components import *


class TrainTab(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.layout = QHBoxLayout()
        self.input_layout = QGridLayout()
        self.config_layout = QVBoxLayout()

        self.config_widget = QWidget()
        self.task_combobox = InputComboBox(items=['TaskA', 'TaskB'])
        self.trial_input = InputSpinBox(min_value=6, max_value=20, step_value=2)
        self.section_input = InputSpinBox(min_value=2, max_value=20, step_value=2)
        self.model_combobox = InputComboBox(items=['ModelA', 'ModelB'])
        self.epoch_input = InputSpinBox(min_value=50, max_value=1000, step_value=50)
        self.train_button = ClickButton(text='Train', role='OK')

        self.__init_ui()

    def __init_ui(self):
        self.input_layout = QGridLayout()
        # self.input_layout.addWidget(TextLabel(text='Task Selection'), 0, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='实验任务选择'), 0, 0, 1, 4)
        self.input_layout.addWidget(self.task_combobox, 1, 0, 1, 4)
        # self.input_layout.addWidget(TextLabel(text='Trials'), 2, 0, 1, 1)
        self.input_layout.addWidget(TextLabel(text='Trial次数'), 2, 0, 1, 1)
        self.input_layout.addWidget(self.trial_input, 2, 1, 1, 3)
        self.input_layout.addWidget(TextLabel(text='Session次数'), 3, 0, 1, 1)
        self.input_layout.addWidget(self.section_input, 3, 1, 1, 3)
        # self.input_layout.addWidget(TextLabel(text='Model Selection'), 4, 0, 1, 4)
        self.input_layout.addWidget(TextLabel(text='模型选择'), 4, 0, 1, 4)
        self.input_layout.addWidget(self.model_combobox, 5, 0, 1, 4)
        # self.input_layout.addWidget(TextLabel(text='Epochs'), 6, 0, 1, 1)
        self.input_layout.addWidget(TextLabel(text='训练轮数'), 6, 0, 1, 1)
        self.input_layout.addWidget(self.epoch_input, 6, 1, 1, 3)

        self.input_layout.setHorizontalSpacing(10)
        self.input_layout.setVerticalSpacing(15)

        self.config_layout.addLayout(self.input_layout)
        self.config_layout.addStretch(1)
        self.config_layout.addWidget(self.train_button)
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
        self.layout.addWidget(QWidget())
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.setLayout(self.layout)
