import csv, math, time, os, pickle
from threading import Thread

import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.font_manager import FontProperties
import numpy as np
import torch
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *

import globals
import cv2, psutil, pyqtgraph as pg, pyttsx3
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from mne_connectivity.viz import plot_connectivity_circle
from PyQt5.Qt import Qt

from common.utils import get_abs_path
from components import *
from components.clock import clock
from components.GIFbox import ImageBox
from components.muscle_direct_img import direct_img
from device import jidian_device
from experiment.experience1.experience1 import experience_1
from experiment.experience2.experience2 import experience_2
from experiment.experience3.experience3 import experience_3
from experiment.experience4.experience4 import experience_4
from experiment.experience_017.experience017 import experience_017
from experiment.experience_partial.experience_partial import experience_partial
from experiment.experience_partial_2.experience_partial_2 import experience_partial_2
from experiment.sequential_experiment.sequential_experiment import sequential_ex
from simulator import StimulatorInterface
from pytorch_modeldefine import GraphNeuralNetwork_short   # 用于轨迹计算


# =========================================================
# Matplotlib 中文字体支持
# =========================================================
matplotlib.rcParams['axes.unicode_minus'] = False  # 解决负号显示为方块的问题

def get_chinese_font():
    """
    自动查找系统中的中文字体，返回 FontProperties 对象。
    如果系统没有这些字体，则返回 None。
    """
    candidate_fonts = [
        "Microsoft YaHei",    # Windows 常见
        "SimHei",             # Windows 常见
        "Noto Sans CJK SC",   # Linux 常见
        "WenQuanYi Micro Hei", # Linux 常见
        "PingFang SC",        # macOS 常见
        "Heiti SC",          # macOS 常见
        "Arial Unicode MS"
    ]

    available_fonts = {f.name for f in font_manager.fontManager.ttflist}
    for font_name in candidate_fonts:
        if font_name in available_fonts:
            return FontProperties(family=font_name)

    return None

CN_FONT = get_chinese_font()

# =========================================================
# 美化版：间隔设置弹窗
# =========================================================
class ModernIntervalDialog(QDialog):
    """美化版：设置每轮间隔秒数"""
    def __init__(self, default_value=3, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置间隔")
        self.setModal(True)
        self.setFixedSize(460, 250)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)

        card = QFrame()
        card.setObjectName("intervalCard")
        card.setStyleSheet("""
            QFrame#intervalCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff,
                    stop:1 #f8fbff
                );
                border-radius: 18px;
                border: 1px solid rgba(0,0,0,0.08);
            }
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setXOffset(0)
        shadow.setYOffset(6)
        shadow.setColor(QColor(0, 0, 0, 55))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel("设置每轮测试间隔")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("""
            QLabel {
                font-size: 18pt;
                font-weight: 700;
                color: #203040;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(title)

        desc = QLabel("测试结束后将自动等待指定秒数，再开始下一轮。")
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("""
            QLabel {
                font-size: 10.5pt;
                color: #6b7280;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(desc)

        value_row = QHBoxLayout()
        value_row.setSpacing(10)

        self.spin = QSpinBox()
        self.spin.setRange(1, 30)
        self.spin.setValue(default_value)
        self.spin.setSuffix(" 秒")
        self.spin.setFixedHeight(36)
        self.spin.setStyleSheet("""
            QSpinBox {
                border: 1px solid #d0d7de;
                border-radius: 8px;
                padding: 4px 10px;
                background: white;
                font-size: 11pt;
            }
        """)

        self.preview = QLabel(f"{default_value} 秒")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedHeight(36)
        self.preview.setStyleSheet("""
            QLabel {
                color: #2563eb;
                background: #eff6ff;
                border: 1px solid #bfdbfe;
                border-radius: 8px;
                font-size: 11pt;
                font-weight: 600;
            }
        """)

        value_row.addWidget(self.spin, 2)
        value_row.addWidget(self.preview, 1)
        layout.addLayout(value_row)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(1, 30)
        self.slider.setValue(default_value)
        self.slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 8px;
                background: #dbeafe;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                width: 20px;
                margin: -6px 0;
                border-radius: 10px;
                background: #3b82f6;
            }
            QSlider::handle:horizontal:hover {
                background: #2563eb;
            }
        """)
        layout.addWidget(self.slider)

        hint = QLabel("建议间隔：2~5 秒。若设备响应较慢，可适当调大。")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("""
            QLabel {
                color: #94a3b8;
                font-size: 9.5pt;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(hint)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setFixedSize(90, 34)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                border: 1px solid #cbd5e1;
                background: white;
                color: #334155;
                border-radius: 8px;
                font-weight: 600;
            }
            QPushButton:hover { background: #f8fafc; }
        """)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_ok = QPushButton("开始测试")
        self.btn_ok.setFixedSize(110, 34)
        self.btn_ok.setStyleSheet("""
            QPushButton {
                border: none;
                background: #2563eb;
                color: white;
                border-radius: 8px;
                font-weight: 700;
            }
            QPushButton:hover { background: #1d4ed8; }
            QPushButton:pressed { background: #1e40af; }
        """)
        self.btn_ok.clicked.connect(self.accept)

        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_ok)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        outer.addWidget(card)

        self.spin.valueChanged.connect(self._sync_from_spin)
        self.slider.valueChanged.connect(self._sync_from_slider)

    def _sync_from_spin(self, v):
        self.slider.blockSignals(True)
        self.slider.setValue(v)
        self.slider.blockSignals(False)
        self.preview.setText(f"{v} 秒")

    def _sync_from_slider(self, v):
        self.spin.blockSignals(True)
        self.spin.setValue(v)
        self.spin.blockSignals(False)
        self.preview.setText(f"{v} 秒")

    def value(self):
        return self.spin.value()


# =========================================================
# 美化版：整轮顺序测试结果窗口
# =========================================================
class RoundTestWindow(QDialog):
    """整轮顺序测试结果窗口"""
    def __init__(self, display_labels, parent=None):
        super().__init__(parent)
        self.display_labels = [str(x) for x in display_labels]
        self.scores = [None] * len(self.display_labels)
        self.last_highlight_row = -1

        self.setWindowTitle("整轮顺序测试结果")
        self.resize(1180, 720)

        main = QVBoxLayout(self)
        main.setContentsMargins(14, 14, 14, 14)
        main.setSpacing(12)

        # 顶部标题
        title = QLabel("整轮顺序测试")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("""
            QLabel {
                font-size: 19pt;
                font-weight: 800;
                color: #17324d;
                background: transparent;
                border: none;
            }
        """)
        main.addWidget(title)

        subtitle = QLabel("系统将按当前范式的 label 顺序自动执行，并统计每轮分数变化。")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("""
            QLabel {
                font-size: 10.5pt;
                color: #64748b;
                background: transparent;
                border: none;
            }
        """)
        main.addWidget(subtitle)

        # 统计卡片区
        card_row = QHBoxLayout()
        card_row.setSpacing(10)

        self.card_done = self._make_card("已完成", "0/0", "#2563eb")
        self.card_avg = self._make_card("平均分", "--", "#0f766e")
        self.card_best = self._make_card("最高分", "--", "#7c3aed")
        self.card_latest = self._make_card("最近一轮", "--", "#ea580c")

        card_row.addWidget(self.card_done, 1)
        card_row.addWidget(self.card_avg, 1)
        card_row.addWidget(self.card_best, 1)
        card_row.addWidget(self.card_latest, 1)
        main.addLayout(card_row)

        # 进度条
        progress_box = QFrame()
        progress_box.setObjectName("progressBox")
        progress_box.setStyleSheet("""
            QFrame#progressBox {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
        """)
        progress_layout = QVBoxLayout(progress_box)
        progress_layout.setContentsMargins(14, 10, 14, 10)
        progress_layout.setSpacing(6)

        self.status_label = QLabel("状态：等待开始")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #334155;
                font-size: 10.5pt;
                font-weight: 600;
                background: transparent;
                border: none;
            }
        """)
        progress_layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, len(self.display_labels))
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%v / %m")
        self.progress_bar.setFixedHeight(18)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #dbe4ee;
                border-radius: 9px;
                background: #f8fafc;
                text-align: center;
                font-size: 9pt;
                color: #1f2937;
            }
            QProgressBar::chunk {
                border-radius: 9px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #60a5fa,
                    stop:1 #2563eb
                );
            }
        """)
        progress_layout.addWidget(self.progress_bar)
        main.addWidget(progress_box)

        # 中间内容区
        content = QHBoxLayout()
        content.setSpacing(12)

        # 左侧表格
        left_panel = QFrame()
        left_panel.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(12, 12, 12, 12)

        table_title = QLabel("测试明细")
        table_title.setStyleSheet("""
            QLabel {
                font-size: 11.5pt;
                font-weight: 700;
                color: #17324d;
                background: transparent;
                border: none;
            }
        """)
        left_layout.addWidget(table_title)

        self.table = QTableWidget(len(self.display_labels), 4)
        self.table.setHorizontalHeaderLabels(["序号", "目标", "分数", "状态"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStyleSheet("""
            QHeaderView::section {
                background: #eff6ff;
                color: #1e3a8a;
                padding: 8px;
                border: none;
                border-bottom: 1px solid #dbeafe;
                font-weight: 700;
            }
        """)
        self.table.setStyleSheet("""
            QTableWidget {
                gridline-color: #e5e7eb;
                border: none;
                background: white;
                alternate-background-color: #f8fbff;
                font-size: 10pt;
            }
            QTableWidget::item {
                padding: 6px;
            }
        """)

        for i, lab in enumerate(self.display_labels):
            for col, txt in enumerate([str(i + 1), str(lab), "--", "未开始"]):
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(i, col, item)

        left_layout.addWidget(self.table, 1)
        content.addWidget(left_panel, 3)

        # 右侧图表
        right_panel = QFrame()
        right_panel.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
        """)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(12, 12, 12, 12)

        chart_title = QLabel("分数变化趋势")
        chart_title.setStyleSheet("""
            QLabel {
                font-size: 11.5pt;
                font-weight: 700;
                color: #17324d;
                background: transparent;
                border: none;
            }
        """)
        right_layout.addWidget(chart_title)

        self.figure = Figure(figsize=(6, 4.5), dpi=100)
        self.figure.patch.set_facecolor("white")
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        right_layout.addWidget(self.canvas, 1)
        content.addWidget(right_panel, 4)

        main.addLayout(content, 1)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_close = QPushButton("关闭")
        self.btn_close.setFixedSize(110, 36)
        self.btn_close.setStyleSheet("""
            QPushButton {
                background: #2563eb;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: 700;
            }
            QPushButton:hover { background: #1d4ed8; }
        """)
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_close)
        main.addLayout(btn_row)

        self._refresh_plot()

    def _make_card(self, title, value, color):
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
        """)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(18)
        shadow.setXOffset(0)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 20))
        frame.setGraphicsEffect(shadow)

        lay = QVBoxLayout(frame)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(4)

        lab_title = QLabel(title)
        lab_title.setAlignment(Qt.AlignCenter)
        lab_title.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 10pt;
                font-weight: 600;
                background: transparent;
                border: none;
            }
        """)

        lab_value = QLabel(value)
        lab_value.setAlignment(Qt.AlignCenter)
        lab_value.setStyleSheet(f"""
            QLabel {{
                color: {color};
                font-size: 18pt;
                font-weight: 800;
                background: transparent;
                border: none;
            }}
        """)

        lay.addWidget(lab_title)
        lay.addWidget(lab_value)
        frame._value_label = lab_value
        return frame

    def set_status(self, text):
        self.status_label.setText(f"状态：{text}")

    def update_trial(self, idx, score):
        score = float(score)
        self.scores[idx] = score

        # 表格更新
        self.table.item(idx, 2).setText(f"{score:.2f}")
        self.table.item(idx, 3).setText("完成")
        self._set_row_style(idx, finished=True)

        # 进度更新
        done = sum(1 for s in self.scores if s is not None)
        total = len(self.scores)
        self.progress_bar.setValue(done)

        valid_scores = [s for s in self.scores if s is not None]
        avg = float(np.mean(valid_scores)) if valid_scores else 0.0
        best = float(np.max(valid_scores)) if valid_scores else 0.0
        latest = float(valid_scores[-1]) if valid_scores else 0.0

        self.card_done._value_label.setText(f"{done}/{total}")
        self.card_avg._value_label.setText(f"{avg:.2f}")
        self.card_best._value_label.setText(f"{best:.2f}")
        self.card_latest._value_label.setText(f"{latest:.2f}")

        self.set_status(f"第 {idx + 1} 轮完成")
        self._refresh_plot()

    def highlight_current(self, idx):
        # 清掉上一轮高亮
        if self.last_highlight_row >= 0 and self.last_highlight_row < len(self.display_labels):
            if self.scores[self.last_highlight_row] is None:
                self._set_row_style(self.last_highlight_row, finished=False, current=False)

        self.last_highlight_row = idx
        self._set_row_style(idx, current=True)

    def finalize(self):
        valid_scores = [s for s in self.scores if s is not None]
        total = len(self.scores)
        done = len(valid_scores)
        avg = float(np.mean(valid_scores)) if valid_scores else 0.0
        best = float(np.max(valid_scores)) if valid_scores else 0.0
        latest = float(valid_scores[-1]) if valid_scores else 0.0

        self.card_done._value_label.setText(f"{done}/{total}")
        self.card_avg._value_label.setText(f"{avg:.2f}")
        self.card_best._value_label.setText(f"{best:.2f}")
        self.card_latest._value_label.setText(f"{latest:.2f}")

        self.progress_bar.setValue(done)
        self.set_status("测试完成")
        self._refresh_plot(final=True)

    def _set_row_style(self, idx, finished=False, current=False):
        if idx < 0 or idx >= len(self.display_labels):
            return

        if current:
            bg = QColor("#eff6ff")
            fg = QColor("#1d4ed8")
        elif finished:
            bg = QColor("#f0fdf4")
            fg = QColor("#166534")
        else:
            bg = QColor("#ffffff")
            fg = QColor("#334155")

        for col in range(self.table.columnCount()):
            item = self.table.item(idx, col)
            if item is None:
                continue
            item.setBackground(QBrush(bg))
            item.setForeground(QBrush(fg))
            font = item.font()
            font.setBold(finished or current)
            item.setFont(font)

    def _refresh_plot(self, final=False):
        self.ax.clear()
        self.ax.set_facecolor("white")
        self.figure.patch.set_facecolor("white")

        self.ax.spines["top"].set_visible(False)
        self.ax.spines["right"].set_visible(False)
        self.ax.spines["left"].set_color("#cbd5e1")
        self.ax.spines["bottom"].set_color("#cbd5e1")
        self.ax.grid(True, linestyle="--", alpha=0.22, color="#94a3b8")

        # 中文字体参数
        font_kw = {}
        legend_kw = {}
        if CN_FONT is not None:
            font_kw = {"fontproperties": CN_FONT}
            legend_kw = {"prop": CN_FONT}

        # 坐标轴标题
        self.ax.set_xlabel("测试轮次", fontsize=10, color="#475569", **font_kw)
        self.ax.set_ylabel("分数", fontsize=10, color="#475569", **font_kw)
        self.ax.tick_params(colors="#475569")

        valid_x, valid_y = [], []
        for i, s in enumerate(self.scores):
            if s is not None:
                valid_x.append(i + 1)
                valid_y.append(float(s))

        if valid_x:
            x = np.array(valid_x, dtype=float)
            y = np.array(valid_y, dtype=float)

            # 主曲线
            self.ax.plot(
                x, y,
                color="#2563eb",
                linewidth=2.8,
                marker="o",
                markersize=6,
                markerfacecolor="white",
                markeredgecolor="#2563eb",
                markeredgewidth=1.8,
                label="分数"
            )

            # 平滑曲线（如果点数足够）
            if len(x) >= 4:
                try:
                    from scipy.interpolate import make_interp_spline
                    xs = np.linspace(x.min(), x.max(), 200)
                    spline = make_interp_spline(x, y, k=min(3, len(x) - 1))
                    ys = spline(xs)
                    self.ax.plot(xs, ys, color="#60a5fa", linewidth=2.0, alpha=0.9, label="趋势线")
                    self.ax.fill_between(xs, ys, ys.min() - 5, color="#93c5fd", alpha=0.15)
                except Exception:
                    pass

            # 均值线
            avg = float(np.mean(y))
            self.ax.axhline(
                avg,
                color="#f59e0b",
                linestyle="--",
                linewidth=1.6,
                alpha=0.95,
                label=f"平均分 {avg:.2f}"
            )

            # 数值标注
            for xx, yy in zip(x, y):
                self.ax.annotate(
                    f"{yy:.1f}",
                    (xx, yy),
                    textcoords="offset points",
                    xytext=(0, 8),
                    ha="center",
                    fontsize=8.5,
                    color="#334155"
                )

            ymin = float(np.min(y))
            ymax = float(np.max(y))
            margin = max(5, (ymax - ymin) * 0.18)
            self.ax.set_ylim(max(0, ymin - margin), ymax + margin)
            self.ax.set_xlim(0.7, len(self.display_labels) + 0.3)

        title_text = "分数变化趋势" if final else "分数变化趋势"
        self.ax.set_title(title_text, fontsize=12, fontweight="bold", color="#17324d", **font_kw)

        self.ax.legend(frameon=False, loc="best", fontsize=9, **legend_kw)
        self.canvas.draw_idle()



# =========================================================
# 顺序测试控制器
# =========================================================
class RoundTestController(QObject):
    def __init__(self, ui_form, interval_sec=3, round_order=None, parent=None):
        super().__init__(parent)
        self.ui = ui_form
        self.interval_sec = interval_sec

        # 默认按当前范式全部 label 顺序执行
        if round_order is None:
            self.round_order = list(range(len(self.ui.experience.label)))
        else:
            self.round_order = list(round_order)

        self.display_labels = [str(self.ui.experience.label[i]) for i in self.round_order]
        self.current_idx = 0
        self.running = False

        self.dialog = RoundTestWindow(self.display_labels, parent=self.ui)

    def start(self):
        if self.running:
            return

        if len(self.round_order) <= 1:
            QMessageBox.warning(self.ui, "提示", "当前序列数量太少，无法进行整轮顺序测试。")
            return

        self.running = True
        self.current_idx = 0

        self.ui.sequence_mode = True
        self.ui.sequence_controller = self
        self.ui.sequence_scores = []

        self.ui.set_left_buttons_enabled(False)

        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
        self.dialog.set_status("准备开始")
        self.dialog.highlight_current(0)

        self._start_current_trial()

    def _start_current_trial(self):
        if not self.running:
            return

        if self.current_idx >= len(self.round_order):
            self.finish()
            return

        trial_pos = self.round_order[self.current_idx]
        label_text = self.display_labels[self.current_idx]

        self.dialog.set_status(f"正在开始第 {self.current_idx + 1} 轮：{label_text}")
        self.dialog.highlight_current(self.current_idx)

        # 关键：按当前范式的 label 顺序准备试次
        self.ui.prepare_trial_for_index(trial_pos)
        self.ui.start_collect_init()

    def on_trial_finished(self, score):
        if not self.running:
            return

        idx = self.current_idx
        self.ui.sequence_scores.append(float(score))
        self.dialog.update_trial(idx, score)

        self.current_idx += 1

        if self.current_idx < len(self.round_order):
            self.dialog.set_status(
                f"第 {idx + 1} 轮结束，{self.interval_sec} 秒后自动进入下一轮"
            )
            QTimer.singleShot(int(self.interval_sec * 1000), self._start_current_trial)
        else:
            QTimer.singleShot(500, self.finish)

    def finish(self):
        if not self.running:
            return

        self.running = False
        self.ui.sequence_mode = False
        self.ui.sequence_controller = None
        self.ui.set_left_buttons_enabled(True)

        self.dialog.finalize()
        self.dialog.set_status("测试完成")
        self.dialog.raise_()
        self.dialog.activateWindow()

    def cancel(self):
        self.running = False
        self.ui.sequence_mode = False
        self.ui.sequence_controller = None
        self.ui.set_left_buttons_enabled(True)


# =========================================================
# 主界面
# =========================================================
class Ui_Form(QWidget):
    switch = pyqtSignal()
    direct = pyqtSignal()
    collect = pyqtSignal()
    trajsignal = pyqtSignal(np.ndarray, np.ndarray)
    connectsignal = pyqtSignal(np.ndarray)
    close_stimulator_serial = pyqtSignal()

    def __init__(self, imform, camera, parent=None):
        super(Ui_Form, self).__init__(parent=parent)
        self.imformation = imform
        self.paradigm_id = imform[0]
        if self.paradigm_id == "number_experiment":
            self.paradigm_id = "experience_3"

        experience_map = {
            "experience_1": experience_1, "experience_2": experience_2,
            "experience_3": experience_3, "experience_4": experience_4,
            "experience_017": experience_017, "experience_partial": experience_partial,
            "experience_partial_2": experience_partial_2,
            "sequential_experiment": sequential_ex,
        }
        if self.paradigm_id in experience_map:
            self.experience = experience_map[self.paradigm_id]()
        else:
            with open(self.paradigm_id + ".pkl", "rb") as file:
                loaded_class = pickle.load(file)
            self.experience = loaded_class()

        self.clock = clock(self.experience.re_time())
        self.clock.trigger.connect(self.end_of_action)

        self.path, self.name = os.path.split(get_abs_path(self.experience.re_path()))
        self.position = -1
        self.out_path = get_abs_path(rf'data/{self.imformation[1]}/{self.paradigm_id}')

        self.simu_flag = imform[2]
        self.simu_file_pre = self.out_path
        self.test_num = self.experience.num
        self.comp_num = self.test_num
        self.data = None

        self.mydevice = jidian_device('127.0.0.1', 2100, 2101, self.experience.re_time(), self.out_path)
        self.mydevice.simu_file_pre = self.simu_file_pre
        self.mydevice.simu_flag = self.simu_flag
        self.mydevice.begin_recieve_trigger.connect(self.play_time_and_img)
        self.direct.connect(self.estimate)
        self.collect.connect(self.start_colect)

        self.stim_flag = imform[3]
        if self.stim_flag:
            self.stimulator = StimulatorInterface('COM6')
            self.intensity = [0] * 8
        self.mydevice.over.connect(self.close_stimulator)
        if self.stim_flag:
            self.close_stimulator_serial.connect(self.stimulator.close_serial)

        if self.is_process_running("yw-wirlesssdk.exe"):
            self.mydevice.ready_socket()

        self.traj_fst = True
        self.pre_row = 0
        self.trajx, self.trajy = [], []
        self.out_info = []
        self.end_flag = False
        self.last_row = 0
        self.camera = camera

        self.saved_out_info = None
        self.saved_trajx = None
        self.saved_trajy = None

        # 顺序测试状态
        self.sequence_mode = False
        self.sequence_controller = None
        self.sequence_scores = []
        self.sequence_labels = []

        self.image = None
        self.img_dia = None
        self.stacked_widget = None
        self.cam_page = None
        self.analysis_page = None
        self.move_canvas = None
        self.connect_canvas = None
        self.graphWidget = None
        self.curves = []
        self.direct_img = None
        self._move_ax = None
        self.connect_ax = None
        self.video_label = None
        self.video_label_analysis = None
        self.btn_view_results = None
        self.btn_back_to_camera = None

        self.pushButton = None
        self.pushButton_2 = None
        self.pushButton_3 = None
        self.btn_round_test = None

        self.setupUi()

    # ---------- 界面搭建 ----------
    def setupUi(self):
        self.setWindowTitle("肌电实验系统")
        font = QFont("Segoe UI", 10)
        QApplication.setFont(font)

        self.image = ImageBox(get_abs_path(self.experience.re_path()))
        self.img_dia = ImageBox(get_abs_path(self.experience.re_path()))
        self.image.setMinimumSize(300, 300)
        self.img_dia.setMinimumSize(300, 300)
        self.image.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image.setScaledContents(True)
        self.image.setAlignment(Qt.AlignCenter)

        operate_layout = QVBoxLayout()
        operate_layout.setContentsMargins(0, 0, 0, 0)
        operate_layout.setSpacing(0)
        layout2 = QVBoxLayout()
        layout2.setContentsMargins(0, 0, 0, 0)
        layout2.setSpacing(0)
        layout2.addWidget(self.image, 1, Qt.AlignHCenter)
        w = QWidget()
        w.setLayout(layout2)
        operate_layout.addWidget(w, 1)

        btn_font = QFont("Segoe UI", 9, QFont.Bold)

        # 中文按钮标题
        self.pushButton = ClickButton('开始仿真' if self.simu_flag else '开始采集')
        self.pushButton.setFont(btn_font)
        self.pushButton.setFixedSize(globals.scale_size(280, 38)[0], globals.scale_size(280, 38)[1])
        self.pushButton.clicked.connect(self.start_collect_init)

        self.pushButton_2 = ClickButton("开始实验")
        self.pushButton_2.setFont(btn_font)
        self.pushButton_2.setFixedSize(globals.scale_size(280, 38)[0], globals.scale_size(280, 38)[1])
        self.pushButton_2.clicked.connect(self.next_terminate_collect)

        self.pushButton_3 = ClickButton("轨迹投影")
        self.pushButton_3.setFont(btn_font)
        self.pushButton_3.setFixedSize(globals.scale_size(280, 38)[0], globals.scale_size(280, 38)[1])
        self.pushButton_3.clicked.connect(self.open_dialog)

        self.btn_view_results = ClickButton("查看结果")
        self.btn_view_results.setFont(btn_font)
        self.btn_view_results.setFixedSize(globals.scale_size(280, 38)[0], globals.scale_size(280, 38)[1])
        self.btn_view_results.clicked.connect(self.manual_switch_to_analysis)
        self.btn_view_results.setEnabled(False)

        # 新增按钮：整轮顺序测试
        self.btn_round_test = ClickButton("整轮顺序测试")
        self.btn_round_test.setFont(btn_font)
        self.btn_round_test.setFixedSize(globals.scale_size(280, 38)[0], globals.scale_size(280, 38)[1])
        self.btn_round_test.clicked.connect(self.start_full_round_test)

        layout_clock = QVBoxLayout()
        layout_clock.setAlignment(Qt.AlignHCenter)
        layout_clock.setSpacing(8)
        layout_clock.setContentsMargins(10, 10, 10, 10)

        def add_centered_widget(layout, widget):
            hbox = QHBoxLayout()
            hbox.addStretch(1)
            hbox.addWidget(widget)
            hbox.addStretch(1)
            hbox.setContentsMargins(0, 0, 0, 0)
            layout.addLayout(hbox)

        add_centered_widget(layout_clock, self.pushButton_2)
        add_centered_widget(layout_clock, self.pushButton_3)
        add_centered_widget(layout_clock, self.btn_round_test)
        add_centered_widget(layout_clock, self.clock)
        add_centered_widget(layout_clock, self.pushButton)
        add_centered_widget(layout_clock, self.btn_view_results)

        w_clock = QWidget()
        w_clock.setLayout(layout_clock)
        w_clock.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        operate_layout.addWidget(w_clock)

        operate_widget = QWidget()
        operate_widget.setLayout(operate_layout)
        operate_widget.setObjectName('config_widget')
        operate_widget.setStyleSheet('''
            #config_widget {
                background-color: #f0f2f5;
                border-right: 1px solid #d0d0d0;
                border-radius: 0px;
            }
            QPushButton {
                background-color: #ffffff;
                border: 1px solid #c0c0c0;
                border-radius: 6px;
                padding: 6px;
                color: #333333;
            }
            QPushButton:hover {
                background-color: #e6e6e6;
                border-color: #a0a0a0;
            }
            QPushButton:pressed {
                background-color: #d0d0d0;
            }
        ''')

        self.stacked_widget = QStackedWidget()

        # 第1页：摄像头
        self.cam_page = QWidget()
        cam_layout = QVBoxLayout(self.cam_page)
        cv_label = TextLabel('实时轨迹')
        cv_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        cv_label.setAlignment(Qt.AlignHCenter)
        cv_label.setMaximumHeight(30)
        self.video_label = QLabel()
        self.video_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.video_label.setScaledContents(False)
        self.video_label.setAlignment(Qt.AlignCenter)
        self.inti_camera_canvas()
        cam_layout.addWidget(cv_label)
        cam_layout.addWidget(self.video_label, 1)
        cam_layout.setContentsMargins(10, 10, 10, 10)
        self.stacked_widget.addWidget(self.cam_page)

        # 第2页：分析图表
        self.analysis_page = QWidget()
        analysis_main_layout = QVBoxLayout(self.analysis_page)
        analysis_main_layout.setContentsMargins(10, 10, 10, 10)

        top_layout = QHBoxLayout()
        title_label = QLabel("分析结果")
        title_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        top_layout.addWidget(title_label, 0, Qt.AlignLeft)

        self.btn_back_to_camera = ClickButton("← 返回摄像头")
        self.btn_back_to_camera.setFont(QFont("Segoe UI", 9))
        self.btn_back_to_camera.clicked.connect(self.switch_to_camera)
        top_layout.addStretch()
        top_layout.addWidget(self.btn_back_to_camera)
        analysis_main_layout.addLayout(top_layout)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(15)

        # ---------- 左侧图表区域 ----------
        left_charts = QVBoxLayout()
        left_charts.setSpacing(10)

        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        move_container = QWidget()
        move_container_layout = QVBoxLayout(move_container)
        move_container_layout.setContentsMargins(0, 0, 0, 0)
        move_container_layout.setSpacing(6)
        move_container_layout.setAlignment(Qt.AlignHCenter)
        move_title = QLabel("动作特征图")
        move_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
        move_title.setStyleSheet("color: #2c3e50;")
        move_title.setFixedHeight(20)
        move_title.setAlignment(Qt.AlignCenter)
        move_container_layout.addWidget(move_title)
        self.move_canvas = FigureCanvas(Figure(figsize=(3, 3)))
        self.move_canvas.setMinimumSize(150, 150)
        self.move_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.init_traj_canvas()
        move_container_layout.addWidget(self.move_canvas, 1)

        conn_container = QWidget()
        conn_container_layout = QVBoxLayout(conn_container)
        conn_container_layout.setContentsMargins(0, 0, 0, 0)
        conn_container_layout.setSpacing(6)
        conn_container_layout.setAlignment(Qt.AlignHCenter)
        conn_title = QLabel("肌肉连接圆图")
        conn_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
        conn_title.setStyleSheet("color: #2c3e50;")
        conn_title.setFixedHeight(20)
        conn_title.setAlignment(Qt.AlignCenter)
        conn_container_layout.addWidget(conn_title)
        self.connect_canvas = FigureCanvas(Figure(figsize=(5, 5)))
        self.connect_canvas.setMinimumSize(150, 150)
        self.connect_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.init_connect_canvas()
        conn_container_layout.addWidget(self.connect_canvas, 1)

        charts_row.addWidget(move_container, 1)
        charts_row.addWidget(conn_container, 1)
        left_charts.addLayout(charts_row, 1)

        emg_group = QGroupBox("肌电信号")
        emg_layout = QVBoxLayout(emg_group)
        emg_layout.setContentsMargins(8, 8, 8, 8)
        self.graphWidget = pg.PlotWidget()
        self.graphWidget.setMinimumSize(200, 180)
        self.graphWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.init_wave_canvas()
        emg_layout.addWidget(self.graphWidget, 1)
        left_charts.addWidget(emg_group, 2)

        content_layout.addLayout(left_charts, 3)

        # ---------- 右侧区域 ----------
        right_charts = QVBoxLayout()
        right_charts.setSpacing(6)

        cam_group = QGroupBox("实时轨迹（最后一帧）")
        cam_analysis_layout = QVBoxLayout(cam_group)
        cam_analysis_layout.setContentsMargins(8, 8, 8, 8)
        self.video_label_analysis = QLabel()
        self.video_label_analysis.setMinimumSize(200, 150)
        self.video_label_analysis.setScaledContents(False)
        self.video_label_analysis.setAlignment(Qt.AlignCenter)
        self.video_label_analysis.setStyleSheet("border: 1px solid #cccccc;")
        cam_analysis_layout.addWidget(self.video_label_analysis, 1)
        right_charts.addWidget(cam_group, 2)

        strength_group = QGroupBox("肌肉发力")
        strength_layout = QVBoxLayout(strength_group)
        strength_layout.setContentsMargins(4, 4, 4, 4)
        strength_layout.setSpacing(0)

        self.direct_img = direct_img(1)
        self.direct_img.setBackground()
        self.direct_img.show_background()
        self.direct_img.hide_label()
        self.direct_img.setMinimumSize(200, 200)
        self.direct_img.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.direct_img.setContentsMargins(0, 0, 0, 0)
        self.direct_img.setStyleSheet("background-color: white;")

        strength_layout.addWidget(self.direct_img, 1)
        right_charts.addWidget(strength_group, 2)

        content_layout.addLayout(right_charts, 2)
        analysis_main_layout.addLayout(content_layout)

        groupbox_style = """
        QGroupBox {
            border: 1px solid #cccccc;
            border-radius: 6px;
            margin-top: 1ex;
            font-weight: 600;
            font-size: 9.5pt;
            background-color: #ffffff;
            padding-top: 4px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 6px;
            color: #2c3e50;
        }
        """
        for gb in self.analysis_page.findChildren(QGroupBox):
            gb.setStyleSheet(groupbox_style)

        self.stacked_widget.addWidget(self.analysis_page)
        self.stacked_widget.setCurrentIndex(0)

        all_layout = QHBoxLayout(self)
        all_layout.addWidget(operate_widget)
        all_layout.addWidget(self.stacked_widget, 1)

        self.dialog = QDialog()
        layout_dia = QVBoxLayout(self.dialog)
        layout_dia.addWidget(self.img_dia)
        self.dialog.setLayout(layout_dia)
        self.dialog.finished.connect(self.close_dialog)

    def set_left_buttons_enabled(self, enabled: bool):
        if self.pushButton:
            self.pushButton.setEnabled(enabled)
        if self.pushButton_2:
            self.pushButton_2.setEnabled(enabled)
        if self.pushButton_3:
            self.pushButton_3.setEnabled(enabled)
        if self.btn_view_results:
            self.btn_view_results.setEnabled(enabled)
        if self.btn_round_test:
            self.btn_round_test.setEnabled(enabled)

    def prepare_trial_for_index(self, idx):
        """
        顺序测试准备指定索引的 trial。
        适用于当前范式的所有 label 顺序。
        """
        self.position = idx
        self.comp_num = 1

        try:
            if self.position < len(self.experience.label):
                current_label = self.experience.label[self.position]

                self.camera.set_traj(current_label)
                self.read_normal()

                true_path = f'{self.path}\\{self.experience.re_label(self.position)}.gif'
                if os.path.exists(true_path):
                    self.image.changeGIF(true_path)
                    self.img_dia.changeGIF(true_path)

                self.mydevice.change_label(self.experience.re_label(self.position))
        except Exception as e:
            print("prepare_trial_for_index error:", e)

    def init_wave_canvas(self):
        self.mydevice.datasignal.connect(self.draw_wave)
        self.graphWidget.setBackground('w')
        channel_colors = [
            '#3A7CA5', '#E08E45', '#6A994E', '#B6505C',
            '#8E6C8A', '#C17C4A', '#7A9EB1', '#9A8C7A'
        ]
        self.curves = []
        for i in range(8):
            pen = pg.mkPen(color=channel_colors[i], width=1)
            curve = self.graphWidget.plot(pen=pen)
            curve.setDownsampling(auto=True, method='peak')
            curve.setAlpha(1.0, False)
            self.curves.append(curve)
        y_ticks = [500, 1500, 2500, 3500, 4500, 5500, 6500, 7500]
        y_tick_labels = ['emg8', 'emg7', 'emg6', 'emg5', 'emg4', 'emg3', 'emg2', 'emg1']
        left_axis = self.graphWidget.getAxis('left')
        left_axis.setTicks([list(zip(y_ticks, y_tick_labels))])
        left_axis.setPen(pg.mkPen(color='#555555', width=1))
        left_font = QFont("Segoe UI", 8, QFont.Bold)
        left_axis.setStyle(tickFont=left_font, tickTextOffset=4)
        self.graphWidget.setYRange(0, 8000, padding=0)
        self.graphWidget.setXRange(0, 4000, padding=0)
        bottom_axis = self.graphWidget.getAxis('bottom')
        bottom_axis.setPen(pg.mkPen(color='#555555', width=1))
        bottom_axis.setStyle(tickFont=QFont("Segoe UI", 8))
        self.graphWidget.showAxis('right', True)
        right_axis = self.graphWidget.getAxis('right')
        right_axis.setTicks([])
        right_axis.setPen(pg.mkPen(color='#555555', width=1))
        self.graphWidget.showAxis('top', True)
        top_axis = self.graphWidget.getAxis('top')
        top_axis.setTicks([])
        top_axis.setPen(pg.mkPen(color='#555555', width=1))
        self.graphWidget.showGrid(x=True, y=True, alpha=0.15)

    def init_traj_canvas(self):
        self.trajsignal.connect(self.draw_trajectory)
        self._move_ax = self.move_canvas.figure.add_subplot(111)
        self._move_ax.set_facecolor('white')
        self.move_canvas.figure.patch.set_facecolor('white')
        self._move_ax.grid(True, color='#cccccc', linestyle='-', linewidth=0.5)
        self._move_ax.set_xlim(-3, 3)
        self._move_ax.set_ylim(-3, 3)
        self._move_ax.set_aspect('equal')
        self.move_canvas.draw()

    def init_connect_canvas(self):
        self.connectsignal.connect(self.draw_connectivity)
        self.connect_canvas.figure.clf()
        self.connect_canvas.figure.patch.set_facecolor('white')
        self.connect_ax = self.connect_canvas.figure.add_subplot(111, polar=True)
        self.connect_ax.set_facecolor('#F8F4E1')
        self.connect_canvas.figure.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.98)
        self.connect_canvas.draw()

    def inti_camera_canvas(self):
        self.camera.change_pixmap.connect(self.update_image)
        self.camera.draw_flag = False

    def update_image(self, img):
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = imgRGB.shape
        bytes_per_line = ch * w
        qt_img = QImage(imgRGB.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img)
        self._update_label_pixmap(self.video_label, pixmap)
        self._update_label_pixmap(self.video_label_analysis, pixmap)

    def _update_label_pixmap(self, label, pixmap):
        if label is None:
            return
        if label is self.video_label_analysis:
            label_size = label.size()
            if not label_size.isEmpty():
                scaled_pixmap = pixmap.scaled(
                    label_size, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                label.setPixmap(scaled_pixmap)
            else:
                label.setPixmap(pixmap)
            return
        label_size = label.size()
        if not label_size.isEmpty():
            margin = 10
            target_width = label_size.width() - margin
            target_height = label_size.height() - margin
            scaled_pixmap = pixmap.scaledToWidth(target_width, Qt.SmoothTransformation)
            if scaled_pixmap.height() > target_height:
                scaled_pixmap = pixmap.scaledToHeight(target_height, Qt.SmoothTransformation)
            label.setPixmap(scaled_pixmap)
        else:
            label.setPixmap(pixmap)

    def switch_to_camera(self):
        self.stacked_widget.setCurrentIndex(0)

    def manual_switch_to_analysis(self):
        self.switch_to_analysis()

    def switch_to_analysis(self):
        if self.video_label and self.video_label_analysis and self.video_label.pixmap():
            pixmap = self.video_label.pixmap()
            self._update_label_pixmap(self.video_label_analysis, pixmap)
        self.stacked_widget.setCurrentIndex(1)
        self.move_canvas.draw_idle()
        self.connect_canvas.draw_idle()

    def draw_wave(self, out_info):
        out_info = np.array(out_info)
        if out_info.size == 0:
            return
        x = range(out_info.shape[0])
        for i in range(out_info.shape[1]):
            y = out_info[:, i] + 500 + (7 - i) * 1000
            self.curves[i].setData(x, y)
        self.direct.emit()
        if out_info.shape[0] - self.last_row > 500:
            thread_conn = Thread(target=self.calculate_connectivity,
                                 args=(out_info[self.last_row:],))
            thread_conn.start()
            self.last_row = out_info.shape[0]
        if out_info.shape[0] - self.pre_row >= 300:
            thread_traj = Thread(target=self.calculate_trajectory,
                                 args=(out_info[self.pre_row:self.pre_row+300],))
            thread_traj.start()
            self.pre_row += 300

    def calculate_connectivity(self, data):
        def cosine_similarity(v1, v2):
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            if norm_v1 == 0 or norm_v2 == 0:
                return 0.0
            return dot_product / (norm_v1 * norm_v2)

        def build_similarity_matrix(d):
            n = d.shape[1]
            mat = np.zeros((n, n))
            for i in range(n):
                for j in range(n):
                    if i != j:
                        mat[i, j] = cosine_similarity(d[:, i], d[:, j])
            return mat

        adj = build_similarity_matrix(data)
        adj_abs = np.abs(adj)
        adj_norm = np.clip(adj_abs, 0, 1)
        self.connectsignal.emit(adj_norm)

    def draw_connectivity(self, con):
        self.connect_canvas.figure.clf()
        self.connect_ax = self.connect_canvas.figure.add_subplot(111, polar=True)
        self.connect_ax.set_facecolor('#F8F4E1')
        plot_connectivity_circle(
            con=con,
            node_names=[str(i+1) for i in range(8)],
            n_lines=10,
            ax=self.connect_ax,
            facecolor='#F8F4E1',
            textcolor='black',
            fontsize_names=10,
            fontsize_title=10,
            show=False,
            vmin=0,
            vmax=1,
            colormap='Blues',
            node_edgecolor='#1D3734',
            linewidth=2,
        )
        self.connect_canvas.figure.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.98)
        self.connect_canvas.draw()

    def calculate_trajectory(self, data):
        CUDA = torch.cuda.is_available()
        model_path = get_abs_path('model/cxh_GCN_diy_zlx_short_20240703230901.syv')
        if CUDA:
            model_short = torch.load(model_path, map_location='cuda:0')
        else:
            model_short = torch.load(model_path, map_location='cpu')
        ans = torch.FloatTensor([
            [0.00000, 0.60914, 0.33943, 0.20000, 0.00000, 0.00000, 0.61829, 0.74400],
            [0.60914, 0.00000, 0.79886, 0.66171, 0.35771, 0.34629, 0.77143, 0.58171],
            [0.33943, 0.58171, 0.00000, 0.81257, 0.58171, 0.60000, 0.00000, 0.00000],
            [0.20000, 0.66171, 0.81257, 0.00000, 0.73943, 0.68229, 0.00000, 0.00000],
            [0.00000, 0.35771, 0.58171, 0.73943, 0.00000, 0.97029, 0.00000, 0.00000],
            [0.00000, 0.34629, 0.60000, 0.68229, 0.97029, 0.00000, 0.00000, 0.00000],
            [0.61829, 0.77143, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486],
            [0.74400, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486, 0.00000]
        ])
        data = data.reshape(1, 300, 8)
        flattened_data = torch.tensor(data, dtype=torch.float)
        output = model_short(flattened_data, ans)
        output = torch.flatten(output).cpu().detach().numpy()
        all_p = output[0] + output[1] + output[2] + output[3] + output[4]
        x_pos = (output[3] - output[4]) / all_p
        y_pos = (output[2] - output[1]) / all_p
        self.trajx.append(x_pos)
        self.trajy.append(y_pos)
        self.trajsignal.emit(np.array(self.trajx), np.array(self.trajy))

    def draw_trajectory(self, trajx, trajy):
        scale = 2.5
        for line in self._move_ax.lines:
            line.remove()
        x_scaled = np.array(trajx) * scale
        y_scaled = np.array(trajy) * scale
        self._move_ax.plot(x_scaled, y_scaled, marker='o', markersize=4, color='#3A7CA5')
        if len(x_scaled) > 0:
            x_min, x_max = x_scaled.min(), x_scaled.max()
            y_min, y_max = y_scaled.min(), y_scaled.max()
            margin = 0.8
            self._move_ax.set_xlim(x_min - margin, x_max + margin)
            self._move_ax.set_ylim(y_min - margin, y_max + margin)
        else:
            self._move_ax.set_xlim(-3, 3)
            self._move_ax.set_ylim(-3, 3)
        self._move_ax.figure.canvas.draw()

    def estimate(self):
        direct_info, end = self.mydevice.support_direct()
        if len(direct_info) == 0 or self.data is None:
            return
        estimate_result = []
        for i in range(8):
            normal = np.mean(np.abs(self.data[i][end-100:].astype(float)))
            if normal != 0:
                estimate_result.append(
                    (normal - np.mean(np.abs(direct_info[i].astype(float)))) / normal
                )
            else:
                estimate_result.append(0)
        idx = np.argmax(estimate_result)
        self.direct_img.reset_picture(idx)

    def show_score_dialog(self, score):
        dialog = QDialog(self)
        dialog.setWindowTitle("相似度得分")
        dialog.setFixedSize(520, 410)
        dialog.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        dialog.setAttribute(Qt.WA_TranslucentBackground)

        outer_layout = QVBoxLayout(dialog)
        outer_layout.setContentsMargins(16, 16, 16, 16)
        outer_layout.setSpacing(0)

        card = QFrame()
        card.setObjectName("scoreCard")
        card.setStyleSheet("""
            QFrame#scoreCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff,
                    stop:1 #f7fbff
                );
                border-radius: 18px;
                border: 1px solid rgba(0, 0, 0, 0.08);
            }
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(28)
        shadow.setXOffset(0)
        shadow.setYOffset(6)
        shadow.setColor(QColor(0, 0, 0, 55))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(26, 22, 26, 22)
        card_layout.setSpacing(12)

        icon_label = QLabel("🏆")
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("""
            QLabel {
                font-size: 38px;
                background: transparent;
                border: none;
            }
        """)
        card_layout.addWidget(icon_label)

        title_label = QLabel("轨迹相似度得分")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                color: #203040;
                font-size: 18pt;
                font-weight: 700;
                background: transparent;
                border: none;
            }
        """)
        card_layout.addWidget(title_label)

        tip_label = QLabel("本次动作与标准轨迹的匹配程度如下")
        tip_label.setAlignment(Qt.AlignCenter)
        tip_label.setStyleSheet("""
            QLabel {
                color: #6b7280;
                font-size: 10.5pt;
                background: transparent;
                border: none;
            }
        """)
        card_layout.addWidget(tip_label)

        score_frame = QFrame()
        score_frame.setObjectName("scoreFrame")
        score_frame.setMinimumHeight(130)
        score_frame.setStyleSheet("""
            QFrame#scoreFrame {
                background: #fff7e8;
                border-radius: 16px;
                border: 1px solid #f2d6a3;
            }
        """)

        score_frame_layout = QVBoxLayout(score_frame)
        score_frame_layout.setContentsMargins(0, 0, 0, 0)
        score_frame_layout.setSpacing(0)

        score_center_widget = QWidget()
        score_center_layout = QVBoxLayout(score_center_widget)
        score_center_layout.setContentsMargins(0, 0, 0, 0)
        score_center_layout.setSpacing(0)
        score_center_layout.addStretch(1)

        score_label = QLabel(str(int(score)))
        score_label.setAlignment(Qt.AlignCenter)
        score_label.setFixedHeight(92)
        score_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        score_label.setStyleSheet("""
            QLabel {
                color: #e67e22;
                font-size: 50pt;
                font-weight: 800;
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }
        """)

        score_center_layout.addWidget(score_label, 0, Qt.AlignCenter)
        score_center_layout.addStretch(1)
        score_frame_layout.addWidget(score_center_widget)

        card_layout.addWidget(score_frame)
        card_layout.addSpacing(24)

        btn_ok = QPushButton("确 定")
        btn_ok.setFixedSize(120, 36)
        btn_ok.setCursor(Qt.PointingHandCursor)
        btn_ok.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 9px;
                font-size: 12pt;
                font-weight: bold;
                padding: 4px 12px;
            }
            QPushButton:hover {
                background-color: #2f8ad2;
            }
            QPushButton:pressed {
                background-color: #2274b5;
            }
        """)
        btn_ok.clicked.connect(dialog.accept)

        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.addStretch(1)
        btn_layout.addWidget(btn_ok)
        btn_layout.addStretch(1)

        card_layout.addLayout(btn_layout)

        outer_layout.addWidget(card)
        dialog.exec_()

    def end_of_action(self):
        self.camera.draw_flag = False
        self.end_flag = True

        xtraj, ytraj, timeseq = self.camera.get_trajectory()
        base = f'{self.out_path}/trajectory' if self.test_num == 1 else f'{self.out_path}/{self.comp_num}/trajectory'
        filename = f'{base}/{self.experience.label[self.position]}_traj.csv'
        self.save_trajectory(xtraj, ytraj, timeseq, filename)

        stdx, stdy, _ = self.load_trajectory(self.experience.label[self.position], self.comp_num, is_std=True)
        P = np.vstack((xtraj, ytraj))
        Q = np.vstack((stdx, stdy))
        ans = self.frechet_dist_corrected(P, Q)

        self.camera.shade_dist(ans)
        self.saved_out_info = np.array(self.mydevice.out_info) if self.mydevice.out_info else None
        self.saved_trajx = list(xtraj)
        self.saved_trajy = list(ytraj)

        # ===== 顺序测试模式：不弹单轮窗口，直接写入结果窗口 =====
        if self.sequence_mode and self.sequence_controller is not None:
            self.sequence_controller.on_trial_finished(ans)
            return

        # ===== 普通单次测试 =====
        self.show_score_dialog(ans)

        if self.btn_view_results:
            self.btn_view_results.setEnabled(True)

    def save_trajectory(self, x, y, tim, filename):
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["x", "y", "time"])
            for xi, yi, ti in zip(x, y, tim):
                writer.writerow([xi, yi, ti])

    def load_trajectory(self, truth, comp=0, is_std=False):
        if is_std:
            filename = get_abs_path(f'std_data/std_trajectory/{truth}_traj.csv')
        else:
            base = f'{self.out_path}/{comp}/trajectory' if comp else f'{self.out_path}/trajectory'
            filename = get_abs_path(f'{base}/{truth}_traj.csv')
        x, y, t = [], [], []
        try:
            with open(filename, 'r') as f:
                reader = csv.reader(f)
                next(reader)
                for row in reader:
                    x.append(int(row[0]))
                    y.append(int(row[1]))
                    t.append(int(row[2]))
        except FileNotFoundError:
            print(f"File not found: {filename}")
        if not is_std:
            y = [-v + 100 for v in y]
        return x, y, t

    def close_dialog(self):
        self.image.show()

    def open_dialog(self):
        self.image.hide()
        self.dialog.show()

    def start_collect_init(self):
        if not self.simu_flag and not self.is_process_running("yw-wirlesssdk.exe"):
            QMessageBox.critical(self, "错误", "请先打开设备配置，确保肌电设备完成连接！")
            return
        self.image.rewind()
        self.img_dia.rewind()
        self.clean_all()
        Thread(target=self.say_start).start()
        self.mydevice.num = self.mydevice.n_pre * self.mydevice.Fs
        self.mydevice.out_info = []
        self.mydevice.out_info_d = []
        self.mydevice.end = 0
        self.mydevice.end_l = 0
        self.mydevice.direct_num = 500
        self.mydevice.flag = True
        self.mydevice.begin_recieve = False
        self.mydevice.down_f = 500

    def start_colect(self):
        self.end_flag = False
        if not self.simu_flag:
            if self.test_num != 1:
                Thread(target=self.mydevice.build_socket, args=(self.comp_num,)).start()
            else:
                Thread(target=self.mydevice.build_socket).start()
        else:
            self.play_time_and_img()
            if self.test_num != 1:
                self.mydevice.simu_collect_data(self.comp_num)
            else:
                self.mydevice.simu_collect_data()
            Thread(target=self.mydevice.collect_data_simu).start()
        self.camera.draw_flag = True
        self.camera.startTime = time.time()

    def say_start(self):
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)
        engine.setProperty('volume', 1)
        engine.setProperty('voice', engine.getProperty('voices')[0].id)
        engine.say('开始')
        engine.runAndWait()
        engine.stop()
        if self.stim_flag:
            self.stimulator.select_mode(0x01)
            self.stimulator.read_device_data()
            self.stimulator.toggle_stimulation(True)
            self.stimulator.read_device_data()
        self.collect.emit()

    def is_process_running(self, process_name):
        for proc in psutil.process_iter():
            try:
                if proc.name() == process_name:
                    return True
            except Exception:
                pass
        return False

    def play_time_and_img(self):
        self.clock.work()
        self.image.play()
        self.img_dia.play()

    def clean_all(self):
        self.pre_row = 0
        self.last_row = 0
        self.out_info = []
        self.trajx, self.trajy = [], []
        self.end_flag = True
        self.camera.clean_canvas()
        self.saved_out_info = None
        self.saved_trajx = None
        self.saved_trajy = None
        if self.btn_view_results:
            self.btn_view_results.setEnabled(False)
        init_adj = np.zeros((8, 8))
        self.connectsignal.emit(init_adj)
        self.trajsignal.emit(np.array([]), np.array([]))
        for curve in self.curves:
            curve.setData([], [])

    def next_terminate_collect(self):
        self.switch_to_camera()
        self.clean_all()
        if self.position == -1:
            self.pushButton_2.setText("下一范式")
            self.camera.set_traj(self.experience.label[0])
            self.read_normal()
        if self.pushButton_2.text() == "finished":
            self.switch.emit()
        else:
            if self.comp_num >= self.test_num:
                self.position += 1
                if self.position < len(self.experience.label):
                    self.camera.set_traj(self.experience.label[self.position])
                    self.read_normal()
                    true_path = f'{self.path}\\{self.experience.re_label(self.position)}.gif'
                    if os.path.exists(true_path):
                        self.image.changeGIF(true_path)
                        self.img_dia.changeGIF(true_path)
                    self.mydevice.change_label(self.experience.re_label(self.position))
                    self.comp_num = 1
                    if self.test_num != 1:
                        self.pushButton_2.setText(f'下一范式 {self.comp_num}')
                else:
                    self.pushButton_2.setText("finished")
            else:
                self.comp_num += 1
                if self.test_num != 1:
                    self.pushButton_2.setText(f'下一范式 {self.comp_num}')
                self.image.play()
                self.img_dia.play()

    def close_stimulator(self):
        if self.stim_flag:
            self.stimulator.select_mode(0x01)
            self.stimulator.read_device_data()
            for i in range(1, 9):
                self.stimulator.adjust_intensity(i, self.intensity[i-1])
            self.stimulator.toggle_stimulation(False)
            self.stimulator.read_device_data()

    def frechet_dist_corrected(self, P, Q, max_dist=100.0):
        def euclidean(p1, q1):
            return np.sqrt(np.sum((p1 - q1) ** 2))

        len_p, len_q = P.shape[1], Q.shape[1]
        if len_p == 0 or len_q == 0:
            return 0.0

        ca = np.full((len_p, len_q), -1.0)

        def dp(i, j):
            if ca[i, j] > -1:
                return ca[i, j]
            if i == 0 and j == 0:
                ca[i, j] = euclidean(P[:, 0], Q[:, 0])
            elif i > 0 and j == 0:
                ca[i, j] = max(dp(i - 1, 0), euclidean(P[:, i], Q[:, 0]))
            elif i == 0 and j > 0:
                ca[i, j] = max(dp(0, j - 1), euclidean(P[:, 0], Q[:, j]))
            else:
                ca[i, j] = max(
                    min(dp(i - 1, j), dp(i - 1, j - 1), dp(i, j - 1)),
                    euclidean(P[:, i], Q[:, j])
                )
            return ca[i, j]

        dist = dp(len_p - 1, len_q - 1)
        score = 100.0 * (1.0 - dist / max_dist)
        return float(np.clip(score, 0.0, 100.0))


    def read_normal(self):
        """
        尽量通用地读取标准数据：
        - 优先当前范式路径
        - 再尝试 experience_3 路径
        - 再尝试当前范式 label / re_label
        """
        def read_txt_to_sequences(file_path):
            seq = []
            with open(file_path, 'r') as f:
                lines = f.readlines()
                for i, line in enumerate(lines):
                    if i > 31800:
                        break
                    vals = [float(x) for x in line.strip().split()[:-1]]
                    seq.append(vals)
            return seq

        pos = 0 if self.position == -1 else self.position
        label = self.experience.label[pos]
        relabel = self.experience.re_label(pos)

        candidates = [
            get_abs_path(f'data/xmc_1/{self.paradigm_id}/{label}.txt'),
            get_abs_path(f'data/xmc_1/{self.paradigm_id}/{relabel}.txt'),
            get_abs_path(f'data/xmc_1/experience_3/{label}.txt'),
            get_abs_path(f'data/xmc_1/experience_3/{relabel}.txt'),
        ]

        file_path = None
        for p in candidates:
            if os.path.exists(p):
                file_path = p
                break

        if file_path is None:
            print(f"标准数据文件未找到：{label}")
            return

        raw = read_txt_to_sequences(file_path)
        if len(raw) == 0:
            print(f"标准数据为空：{file_path}")
            return

        self.data = np.abs(np.array(raw))

        try:
            from scipy.interpolate import make_interp_spline
            if self.data.ndim != 2 or self.data.shape[0] < 4:
                # 数据太短时，直接使用原始数据
                self.data = self.data.T if self.data.shape[0] < self.data.shape[1] else self.data
                return

            x = np.linspace(0, self.experience.re_time(), self.data.shape[0])
            data_smooth = []
            for i in range(self.data.shape[1]):
                spl = make_interp_spline(x, self.data[:, i])
                data_smooth.append(spl(x))
            self.data = np.array(data_smooth)
        except Exception as e:
            print("read_normal smooth error:", e)
            self.data = self.data.T if self.data.shape[0] < self.data.shape[1] else self.data

    def folder_to_main(self):
        return self.out_path

    def path_to_main(self):
        return os.path.join(self.out_path, f'{self.experience.label[self.position]}.txt')

    def Fs_to_main(self):
        return self.experience.re_time() * 800

    def truth_to_main(self):
        lbl = self.experience.label[self.position]
        return lbl if lbl.startswith('f') else lbl

    # =========================================================
    # 新增：整轮顺序测试入口
    # =========================================================
    def start_full_round_test(self):
        """
        整轮顺序测试：
        - 不再限制某个固定 sequence
        - 自动使用当前范式的 self.experience.label 顺序
        - 间隔秒数可由美化弹窗设置
        """
        if not hasattr(self.experience, "label") or len(self.experience.label) == 0:
            QMessageBox.warning(self, "提示", "当前范式没有可用的测试序列。")
            return

        if not self.simu_flag and not self.is_process_running("yw-wirlesssdk.exe"):
            QMessageBox.critical(self, "错误", "请先打开设备配置，确保肌电设备完成连接！")
            return

        dlg = ModernIntervalDialog(default_value=3, parent=self)
        if dlg.exec_() != QDialog.Accepted:
            return

        interval_sec = dlg.value()

        # 自动按当前范式全部 label 顺序执行
        self.sequence_controller = RoundTestController(
            self,
            interval_sec=interval_sec,
            round_order=list(range(len(self.experience.label))),
            parent=self
        )
        self.sequence_controller.start()


    """ 一些迭代掉的函数，可能还有用， what if """
    ''' read_normal(self): 读取正常人数据，用于绘制实时标准 '''

    # 读取正常人数据，用于绘制轨迹

    ''' def move_normal_read(self): '''
    # def move_normal_read(self):
    #     def read_txt_to_sequences(file_path, chunk_size=300):
    #         sequences = []
    #         current_sequence = []
    #
    #         line_counter = 0
    #
    #         with open(file_path, 'r') as file:
    #             all = []
    #             for line in file:
    #                 all.append(line)
    #
    #             while line_counter < len(all):
    #                 line_counter += 1
    #
    #                 row_data = all[line_counter - 1].strip().split()
    #                 row_data = [float(item) for item in row_data[:-1]]
    #                 current_sequence.append(row_data)
    #
    #                 # If the current_sequence reaches the chunk_size, add it to sequences and reset
    #                 if len(current_sequence) == chunk_size:
    #                     sequences.append(current_sequence)
    #                     current_sequence = []
    #                     line_counter -= 200
    #
    #                 # Stop reading after the last 200 rows
    #                 if line_counter > 31800:
    #                     break
    #
    #         return sequences
    #
    #     print('move-normal')
    #     # self.model_short = torch.load('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv',map_location='cuda:0')
    #     self.model_short = torch.load('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv',
    #                                   map_location='cpu')
    #     print('move-normal')
    #
    #     self.ans = torch.FloatTensor(
    #         [[0.00000, 0.60914, 0.33943, 0.20000, 0.00000, 0.00000, 0.61829, 0.74400],
    #          [0.60914, 0.00000, 0.79886, 0.66171, 0.35771, 0.34629, 0.77143, 0.58171],
    #          [0.33943, 0.58171, 0.00000, 0.81257, 0.58171, 0.60000, 0.00000, 0.00000],
    #          [0.20000, 0.66171, 0.81257, 0.00000, 0.73943, 0.68229, 0.00000, 0.00000],
    #          [0.00000, 0.35771, 0.58171, 0.73943, 0.00000, 0.97029, 0.00000, 0.00000],
    #          [0.00000, 0.34629, 0.60000, 0.68229, 0.97029, 0.00000, 0.00000, 0.00000],
    #          [0.61829, 0.77143, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486],
    #          [0.74400, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486, 0.00000]]
    #     )
    #     print(r'data/xmc_1/experience_3/' + self.experience.label[self.position] + '.txt')
    #     self.move_data = read_txt_to_sequences(r'data/xmc_1/experience_3/' + self.experience.label[self.position] + '.txt', 300)
    #     print(np.array(self.move_data).shape)
    #     # self.move_flattened_data = torch.tensor(np.array(data), dtype=torch.float)

    #传给tab其他页

    ''' 绘制静态模型轨迹的线程函数 '''
    # def plot_move(self):
    #     print('--Updating plot_move--')
    #     while True:
    #         if(self.end_flag): # 如果一个动作结束了，就break
    #             break
    #
    #         # print(f'YES GOT OUT_INFO.SHAPE={np.array(self.out_info).shape}')
    #         out_info=np.array(self.out_info)
    #
    #         chunk_size=300    # 窗口值
    #         bias=100          # 每次滑动值
    #         # 清除上一次的线条
    #         for line in self._move_ax.lines:
    #             line.remove()
    #
    #         # 缓存一个chunk_size的数据
    #         if(out_info.shape[0]-self.pre_row>=chunk_size):
    #             data=out_info[self.pre_row:self.pre_row+300][:]
    #             self.pre_row+=bias
    #             print(f'YES GOT OUT_INFO.SHAPE={np.array(self.out_info).shape}')
    #         else:
    #             continue
    #
    #         # 计算该窗口数据的坐标，加入轨迹数组中
    #         CUDA = True if torch.cuda.is_available() else False
    #         if CUDA:
    #             model_short = torch.load('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv',
    #                                      map_location='cuda:0')
    #         else:
    #             model_short = torch.load('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv',
    #                                      map_location='cpu')
    #         ans = torch.FloatTensor(
    #             [[0.00000, 0.60914, 0.33943, 0.20000, 0.00000, 0.00000, 0.61829, 0.74400],
    #              [0.60914, 0.00000, 0.79886, 0.66171, 0.35771, 0.34629, 0.77143, 0.58171],
    #              [0.33943, 0.58171, 0.00000, 0.81257, 0.58171, 0.60000, 0.00000, 0.00000],
    #              [0.20000, 0.66171, 0.81257, 0.00000, 0.73943, 0.68229, 0.00000, 0.00000],
    #              [0.00000, 0.35771, 0.58171, 0.73943, 0.00000, 0.97029, 0.00000, 0.00000],
    #              [0.00000, 0.34629, 0.60000, 0.68229, 0.97029, 0.00000, 0.00000, 0.00000],
    #              [0.61829, 0.77143, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486],
    #              [0.74400, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486, 0.00000]]
    #         )
    #         data = data.reshape(1, 300, 8)
    #         flattened_data = torch.tensor(np.array(data), dtype=torch.float)    # data:1*300*8
    #         output = model_short(flattened_data, ans)  # 1*5
    #         output=torch.flatten(output)
    #         # print(f'output.shape = {output.shape}')  # torch.Size([1, 5])
    #         output = output.cpu().detach().numpy()
    #         all_p = output[0] + output[1] + output[2] + output[3] + output[4]
    #         x_pos = (output[3] - output[4]) / all_p
    #         y_pos = (output[2] - output[1]) / all_p
    #         self.trajx.append(x_pos)
    #         self.trajy.append(y_pos)
    #
    #         # 画出轨迹
    #         self._move_ax.plot(self.trajx, self.trajy, marker='o', markersize=5, color='green')  # 最好的轨迹
    #         self._move_ax.figure.canvas.draw()
    #
    #     # if self.simu_flag==True:    # simu模式读取轨迹数据
    #     #     if self.traj_fst==True:
    #     #         with open('normal_trajectory/avg_x'+self.experience.label[self.position]+'.txt', 'r') as file:
    #     #             for line in file:
    #     #                 self.trajx.append(float(line.strip()))
    #     #         # 打开文件并逐行读取数据
    #     #         with open('normal_trajectory/avg_y'+self.experience.label[self.position]+'.txt', 'r') as file:
    #     #             for line in file:
    #     #                 self.trajy.append(float(line.strip()))
    #     #
    #     #     self.traj_fst=False
    #     #     dotnum=int(self.mydevice.pos_l/3999*len(self.trajx))
    #     #
    #     #     # print(f'----dotnum={dotnum}')
    #     #     self._move_ax.plot(self.trajx[:dotnum], self.trajy[:dotnum], marker='o', markersize=5, color='green')  # 最好的轨迹
    #     #     self._move_ax.figure.canvas.draw()


    #实时显示发力变化

    ''' _update_canvas(self): '''
    # def _update_canvas(self):
    #     self.n = 0
    #     self.x = []
    #     self.mydevice.pos = 0
    #     self.mydevice.end_l = 0
    #     self.mydevice.pos_l = 0
    #     self.mydevice.out_info = []
    #     self.mydevice.simu_fst=True    # @@ 在simu模式下需要设置为T表示开始模拟
    #     self.traj_fst=True # @@ 在simu模式下需要设置为T表示实时轨迹开始读取
    #     print('--Updating canvas--')
    #     while True:
    #         out_info,flag = self.mydevice.support_data()
    #         out_info=np.array(out_info)
    #         if out_info.shape[0]>0 :
    #             self.out_info=out_info # 保证在这句话不会使得self.out_info清0
    #
    #         if flag == False:
    #             break
    #
    #         self._dynamic_ax.clear()
    #
    #         t = 1/(self.mydevice.Fs*100)
    #
    #         if isinstance(out_info, np.ndarray) and out_info.ndim == 1:
    #             # out_info 是一个一维数组
    #             self.n += 1
    #             self.x.append(self.n * t)  # x加入一个值
    #         else:
    #             # out_info 不是一个一维数组
    #             for line in out_info[self.mydevice.pos_l:]:
    #                 self.n += 1
    #                 self.x.append(self.n * t)  # x加入一个值
    #
    #         if self.n>=4000: self.n=3999    # 保留最后一秒的波形图
    #
    #         xx = np.array(self.x)
    #
    #         if isinstance(out_info, np.ndarray) and out_info.ndim == 1:
    #             # out_info 是一个一维数组
    #             for item in out_info:
    #                 self._dynamic_ax.plot(xx, item)
    #             print("out_info 是一个一维数组")
    #         else:
    #             # out_info 不是一个一维数组
    #             for item in range(out_info.shape[1]):
    #                 self._dynamic_ax.plot(xx, out_info[:,item]+500+(7-item)*1000, linewidth=0.5)
    #                 self._dynamic_ax.fill_between(xx, self.data[item][:out_info.shape[0]]+500+(7-item)*1000, y2=500+(7-item)*1000, interpolate=True, alpha=0.5)
    #
    #         self._dynamic_ax.set_ylim(0, 8000)
    #         y_ticks = [500, 1500, 2500, 3500, 4500, 5500, 6500, 7500]
    #         y_tick_labels = ['emg8', 'emg7', 'emg6', 'emg5', 'emg4', 'emg3', 'emg2', 'emg1']
    #         self._dynamic_ax.set_yticks(y_ticks)
    #         self._dynamic_ax.set_yticklabels(y_tick_labels)
    #         self._dynamic_ax.set_xlim(int(self.n//(self.mydevice.Fs*100)), int(self.n//(self.mydevice.Fs*100))+1)
    #
    #         self._dynamic_ax.figure.canvas.draw()
    #         self.direct.emit()  # 更新evaluate

    """ calculate_connectivity(self): """
    # def calculate_connectivity(self):
    #     print('--Calculating connectivity--')
    #     row_cnt=0
    #     chunk_size=500
    #     while True:
    #         # if (row_cnt>=4000):  # 如果一个动作结束了，就break
    #         #     break
    #         if(self.end_flag):
    #             break
    #
    #         out_info = np.array(self.out_info)
    #
    #         # 缓存一个chunk_size的数据
    #         if (out_info.shape[0] - row_cnt >= chunk_size):
    #             row_cnt += chunk_size
    #             data = out_info[:row_cnt][:]
    #         else:
    #             continue
    #
    #         def cosine_similarity(v1, v2):
    #             """计算两个向量v1和v2之间的余弦相似度."""
    #             dot_product = np.dot(v1, v2)
    #             norm_v1 = np.linalg.norm(v1)
    #             norm_v2 = np.linalg.norm(v2)
    #             similarity = dot_product / (norm_v1 * norm_v2)
    #             return similarity
    #         def build_similarity_matrix(data):
    #             """根据EMG信号数据构建相似度矩阵."""
    #             n_points, n_channels = data.shape
    #             similarity_matrix = np.zeros((n_channels, n_channels))
    #
    #             for i in range(n_channels):
    #                 for j in range(n_channels):
    #                     if i != j:
    #                         similarity_matrix[i, j] = cosine_similarity(data[:, i], data[:, j])
    #                     else:
    #                         similarity_matrix[i, j] = 0  # 自身与自身的相似度为0
    #
    #             return similarity_matrix
    #
    #         adj=build_similarity_matrix(data)
    #         adj = np.clip(adj*10, None, 1)  # 这里数据放大，要不然看不出效果
    #         self.connectsignal.emit(adj)  # 计算完成，绘制

    """ def calculate_move(self): """
    # def calculate_move(self):
    #     print('--Calculating static trajectory--')
    #     self.pre_row = 0  # 上一次读取到的行
    #     while True:
    #         if (self.end_flag):  # 如果一个动作结束了，就break
    #             break
    #
    #         out_info = np.array(self.out_info)
    #
    #         chunk_size = 300  # 窗口值
    #         bias = 200  # 每次滑动值
    #
    #         # 缓存一个chunk_size的数据
    #         if (out_info.shape[0] - self.pre_row >= chunk_size):
    #             data = out_info[self.pre_row:self.pre_row + 300][:]
    #             self.pre_row += bias
    #             print(f'YES GOT OUT_INFO.SHAPE={np.array(self.out_info).shape}')
    #         else:
    #             continue
    #
    #         # 计算该窗口数据的坐标，加入轨迹数组中
    #         CUDA = True if torch.cuda.is_available() else False
    #         if CUDA:
    #             model_short = torch.load('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv',
    #                                      map_location='cuda:0')
    #         else:
    #             model_short = torch.load('model/val09-sub_xmc_0.9421_GCN_diy_zlx_short_20231027055531.syv',
    #                                      map_location='cpu')
    #         ans = torch.FloatTensor(
    #             [[0.00000, 0.60914, 0.33943, 0.20000, 0.00000, 0.00000, 0.61829, 0.74400],
    #              [0.60914, 0.00000, 0.79886, 0.66171, 0.35771, 0.34629, 0.77143, 0.58171],
    #              [0.33943, 0.58171, 0.00000, 0.81257, 0.58171, 0.60000, 0.00000, 0.00000],
    #              [0.20000, 0.66171, 0.81257, 0.00000, 0.73943, 0.68229, 0.00000, 0.00000],
    #              [0.00000, 0.35771, 0.58171, 0.73943, 0.00000, 0.97029, 0.00000, 0.00000],
    #              [0.00000, 0.34629, 0.60000, 0.68229, 0.97029, 0.00000, 0.00000, 0.00000],
    #              [0.61829, 0.77143, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486],
    #              [0.74400, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.49486, 0.00000]]
    #         )
    #         data = data.reshape(1, 300, 8)
    #         flattened_data = torch.tensor(np.array(data), dtype=torch.float)  # data:1*300*8
    #         output = model_short(flattened_data, ans)  # 1*5
    #         output = torch.flatten(output)
    #         print(f'output.shape = {output.shape}')  # torch.Size([1, 5])
    #         output = output.cpu().detach().numpy()
    #         all_p = output[0] + output[1] + output[2] + output[3] + output[4]
    #         x_pos = (output[3] - output[4]) / all_p
    #         y_pos = (output[2] - output[1]) / all_p
    #         self.trajx.append(x_pos)
    #         self.trajy.append(y_pos)
    #         self.trajsignal.emit()  # 计算完成，绘制


    """ others """
    # def FFT(self, Fs, data):
    #     """
    #     对输入信号进行FFT
    #     :param Fs:  采样频率
    #     :param data:待FFT的序列
    #     :return:
    #     """
    #     L = len(data)  # 信号长度
    #     N = np.power(2, np.ceil(np.log2(L)))  # 下一个最近二次幂，也即N个点的FFT
    #     # print(N)
    #     result = np.abs(fft(x=data, n=int(N))) / L * 2  # N点FFT
    #     axisFreq = np.arange(int(N / 2)) * Fs / N  # 频率坐标
    #     result = result[range(int(N / 2))]  # 因为图形对称，所以取一半
    #     return result
    # def sum_power(self, data, N):
    #     # print(data)
    #     condition = np.logical_and(data > 5, data < 120)
    #     arr_con = data[condition]
    #     # print(arr_con)
    #     dx = 1 / N
    #     result = np.sum(dx * arr_con)
    #     return result
