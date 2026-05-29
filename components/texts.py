from PyQt5.QtWidgets import QLabel


class TextLabel(QLabel):
    def __init__(self, text=None, parent=None):
        super().__init__(text=text, parent=parent)
        self.style_sheet = '''
            QLabel{
                font-family: Baloo 2, ChillDuanSans;
                font-weight: bold;
                font-size: 18px;
                color: #606060;
            }
        '''
        self.__init_ui()

    def __init_ui(self):
        self.setStyleSheet(self.style_sheet)

class ScoreLabel(QLabel):
    def __init__(self, text=None, parent=None):
        super().__init__(text=text, parent=parent)
        self.style_sheet ='''
            QLabel {
                border-radius: 20px;
                background-color: #606060;
                color: white;
                font-family: Baloo 2, ChillDuanSans;
                font-weight: bold;
                font-size: 18px;
            }
        '''
        self.__init_ui()

    def __init_ui(self):
        self.setStyleSheet(self.style_sheet)
    # def setText(self, str):
    #     self.setText(str)


class BandTextLabel(QLabel):
    def __init__(self, text=None, parent=None):
        super().__init__(text=text, parent=parent)
        self.style_sheet = '''
            QLabel{
                font-family: Goldman;
                font-weight: bold;
                font-size: 30px;
                color: #666666;
            }
        '''
        self.__init_ui()

    def __init_ui(self):
        self.setStyleSheet(self.style_sheet)
