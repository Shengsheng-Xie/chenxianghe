from PyQt5.QtGui import QFont


def get_plot_font():
    font = QFont()
    font.setFamily('Baloo 2')
    font.setPixelSize(16)
    font.setWeight(600)
    return font
