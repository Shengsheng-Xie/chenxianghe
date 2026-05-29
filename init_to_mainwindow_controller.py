'''控制各个ui界面的生成与切换'''
from data_colect_ui import Ui_Form
from init_ui import Main_Ui_Form
from new_conduct_ui import New_ui
from mainwindow_ui import MainWindow
import new_conduct_ui

class Controller():

    def __init__(self):
        self.ui = None
        self.main_ui = None
        self.new_ui = None

    def show_main_ui(self, new = None):
        if new != None:
            self.main_ui = Main_Ui_Form(new)
        else:
            self.main_ui = Main_Ui_Form()
        if self.ui != None:
            self.ui.tab_widget.page1.close_stimulator_serial.emit()
            self.ui.close()
        if self.new_ui != None:
            self.new_ui.close()
        self.main_ui.switch.connect(self.show_ui)
        self.main_ui.switch2.connect(self.show_new_ui)
        self.main_ui.show()

    def show_ui(self):
        if self.main_ui != None:
            self.ui = MainWindow(self.main_ui.imform_text())
            self.main_ui.close()
        self.ui.top_bar_widget.switch.connect(self.show_main_ui)
        self.ui.tab_widget.page1.switch.connect(self.show_main_ui)
        self.ui.show()

    def show_new_ui(self):
        if self.main_ui != None:
            self.new_ui = New_ui()
            self.main_ui.close()
        self.new_ui.switch.connect(self.show_main_ui)
        self.new_ui.show()

