import sys
from PyQt5.QtCore import *
import PyQt5.QtCore as QtCore
from PyQt5.QtGui import *
from PyQt5.QtWidgets import QApplication, QWidget, QGraphicsDropShadowEffect
from PyQt5 import *


class RoundProgress(QWidget):

    def __init__(self,size):
        super(RoundProgress, self).__init__()
        self.present = 0
        self.setFixedSize(size,size)
        self.set_shadow(QColor('#848482'),15)

    def parameterUpdate(self, p):
        self.present = int(p)
        self.update()

    def paintEvent(self, event):
        # 获取控件的宽度和高度
        width = self.width()
        height = self.height()

        # 计算圆的大小和位置
        ellipse_size = int(min(width, height) * 0.8)  # 取宽和高的较小值的90%作为外圆的直径
        inner_ellipse_size = int(ellipse_size * 0.95)  # 内圆直径稍小
        thickness = int((ellipse_size-inner_ellipse_size)/2)  # 圆环的厚度

        # 计算绘制位置的坐标，使其居中
        x = int((width - ellipse_size) / 2)
        y = int((height - ellipse_size) / 2)

        center = int(self.width() / 2)
        rotateAngle = int(360 * self.present / 100)
        # 绘制准备工作，启用反锯齿
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing)

        painter.setPen(QtCore.Qt.NoPen)

        out_color = self.get_attention_color()
        inside_color = self.get_attention_color_inside()

        if self.present >= 80:
            state = 'Focused'
        elif self.present >= 50:
            state = 'Unfocused'
        else:
            state = 'Drowsy'

        color1 = QColor(out_color[state])
        color2 = QColor(inside_color[state])

        painter.setBrush(QBrush(color1))
        painter.drawEllipse(x, y, ellipse_size, ellipse_size)  # 画外圆

        painter.setBrush(QBrush(color2))
        painter.drawEllipse(x + thickness, y + thickness, inner_ellipse_size, inner_ellipse_size)  # 画内圆

        gradient = QConicalGradient(50, 50, 91)
        gradient.setColorAt(0, color1)
        gradient.setColorAt(1, color1)
        self.pen = QPen()
        self.pen.setBrush(gradient)  # 设置画刷渐变效果
        self.pen.setWidth(32)
        self.pen.setCapStyle(QtCore.Qt.RoundCap)
        painter.setPen(self.pen)
        painter.drawArc(x,y,ellipse_size, ellipse_size, (90 - 0) * 16, -rotateAngle * 16)  # 画圆环

        font = QFont()
        font.setFamily("微软雅黑")
        font.setPointSize(40)
        painter.setFont(font)
        painter.setPen(color1)
        painter.drawText(QRectF(x, y, ellipse_size, ellipse_size), QtCore.Qt.AlignCenter, "%d" % self.present)  # 显示score


    def enterEvent(self, event: QMouseEvent):
        self.set_shadow(QColor('#848482'),60)

    def leaveEvent(self, event: QMouseEvent):
        self.set_shadow(QColor('#848482'),15)

    def set_shadow(self,color2,radiu):
        # 创建QGraphicsDropShadowEffect对象
        shadow = QGraphicsDropShadowEffect()
        # 设置阴影颜色为红色
        shadow.setColor(color2)
        # 设置阴影的偏移量
        shadow.setOffset(0, 0)  # (x, y)
        # 设置阴影的模糊半径
        shadow.setBlurRadius(radiu)
        # 将阴影应用于按钮
        self.setGraphicsEffect(shadow)


    def get_attention_color(self):
        return {
            'Focused': '#53ba20',  # 100
            'Unfocused': '#f69e35',  # 35
            'Drowsy': '#ba2020',  # 0
        }

    def get_attention_color_inside(self):
        return {
            'Focused': '#caf2b6',
            'Unfocused': '#f2d7b6',
            'Drowsy': '#f2b6b6',
        }


