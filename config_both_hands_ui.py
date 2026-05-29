import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QRadioButton,
                             QSpinBox, QLabel, QDialog, QDialogButtonBox, QCheckBox, QPushButton,
                             QGridLayout, QMainWindow, QFrame)
import globals
from init_ui import *

from common.utils import get_abs_path

class ConfigDialog(QDialog):
    bothhandconfig_signal = pyqtSignal(str, int, list)

    def __init__(self, parent=None):
        super().__init__(parent)
        # Create main layout
        layout = QVBoxLayout()
        font = QFont()
        font.setPointSize(15)  # 设置字体的点大小

        self.setWindowTitle("Configuration")
        self.setWindowIcon(QIcon(get_abs_path("img/img/logo.png")))
        width1, height1 = globals.scale_size(480, 550)
        self.setMinimumSize(width1, height1)
        self.label_open = TextLabel('Please determine some relevant details:')
        self.label_open.setAlignment(Qt.AlignHCenter)  # 设置文本水平居中对齐
        self.label_open.setFont(font)



        # Frame for radio buttons and spinbox
        top_frame = QFrame()
        top_layout = QVBoxLayout(top_frame)

        # Radio buttons
        self.label_name = TextLabel('Select abnormal hand:')
        self.radio_left = StyledRadioButton('Left',self)
        self.radio_right = StyledRadioButton('Right',self)


        self.radio_left.setChecked(True)  # Default to 'left'
        radio_layout = QHBoxLayout()
        radio_layout.addWidget(self.radio_left)
        radio_layout.addWidget(self.radio_right)

        top_layout.addWidget(self.label_name)
        top_layout.addLayout(radio_layout)

        # SpinBox for even int variable x
        self.spinbox_x = QSpinBox()
        self.spinbox_x.setRange(2, 100)  # Set appropriate range for your use case
        self.spinbox_x.setSingleStep(2)
        self.spinbox_x.setValue(8)
        self.spinbox_x.valueChanged.connect(self.update_checkboxes)
        font.setPointSize(10)  # 设置字体的点大小
        self.spinbox_x.setFont(font)

        width1, height1 = globals.scale_size(200, 40)
        self.spinbox_x.setFixedSize(width1, height1)
        self.spinbox_x.setAlignment(Qt.AlignHCenter)

        self.label_num = TextLabel('Choose the total channel number:')
        self.label_num.setAlignment(Qt.AlignLeft)
        font.setPointSize(15)  # 设置字体的点大小
        self.label_num.setFont(font)

        spinbox_layout=QHBoxLayout()
        spinbox_layout.addStretch(1)
        spinbox_layout.addWidget(self.spinbox_x)
        spinbox_layout.addStretch(1)

        top_layout.addWidget(self.label_num)
        top_layout.addLayout(spinbox_layout)




        # self.select_button = ClickButton("Select Integers")
        # Checkboxes for selecting integers
        self.label_select = TextLabel('Select channels for the LEFT hand:')
        self.label_select.setAlignment(Qt.AlignLeft)
        self.label_select.setFont(font)

        self.checkbox_frame = QFrame()
        self.checkbox_layout = QGridLayout(self.checkbox_frame)

        self.checkboxes = []
        self.update_checkboxes()



        # Confirm button
        confirm_layout = QHBoxLayout()
        self.confirm_button = ClickButton("Confirm")
        width1, height1 = globals.scale_size(150, 40)
        self.confirm_button.setFixedSize(width1, height1)
        self.confirm_button.clicked.connect(self.confirm_selection)

        confirm_layout.addStretch(1)
        confirm_layout.addWidget(self.confirm_button)
        confirm_layout.addStretch(1)


        layout.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label_open)
        layout.addStretch(2)
        layout.addWidget(top_frame)
        layout.addStretch(1)
        layout.addWidget(self.label_select)
        layout.addStretch(1)
        layout.addWidget(self.checkbox_frame)
        layout.addStretch(2)
        layout.addLayout(confirm_layout)

        self.setLayout(layout)

    def confirm_selection(self):
        selected_values = [int(checkbox.text()) for checkbox in self.checkboxes if checkbox.isChecked()]
        x = self.spinbox_x.value()

        if len(selected_values) == x // 2:
            hand = 'left' if self.radio_left.isChecked() else 'right'
            self.bothhandconfig_signal.emit(hand, x, selected_values)
            self.accept()  # Close the dialog

        else:
            QMessageBox.warning(self, "Warning", f"MUST Choose exactly {x//2} channels!")

    def update_checkboxes(self):
        # Clear existing checkboxes
        for checkbox in self.checkboxes:
            self.checkbox_layout.removeWidget(checkbox)
            checkbox.deleteLater()
        self.checkboxes.clear()

        font = QFont()
        font.setPointSize(10)  # 设置字体的点大小

        x = self.spinbox_x.value()
        for i in range(x):
            checkbox = QCheckBox(str(i))
            checkbox.setFont(font)
            row, col = divmod(i, 2)
            self.checkbox_layout.addWidget(checkbox, row, col)
            self.checkboxes.append(checkbox)

        # Select the first half of the checkboxes by default
        for i in range(x // 2):
            self.checkboxes[i].setChecked(True)