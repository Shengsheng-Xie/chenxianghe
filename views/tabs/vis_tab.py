from PyQt5.QtWidgets import QWidget, QVBoxLayout

from components import TextLabel


class VisTab(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.tab_layout = QVBoxLayout()
        self.__init_ui()

    def __init_ui(self):
        self.tab_layout.addWidget(TextLabel('可视化页面，分类结果可视化等等'))
        self.tab_layout.addStretch(5)
        self.setLayout(self.tab_layout)
