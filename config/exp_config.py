import json

from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtWidgets import QFileDialog

from common import json_to_object, DEVICES_CONFIG, get_abs_path


class ExpConfig(QObject):
    channel_changed_signal = pyqtSignal()
    device_changed_signal = pyqtSignal()
    time_window_changed_signal = pyqtSignal()
    channel_scale_changed_signal = pyqtSignal()
    filter_changed_signal = pyqtSignal()
    config_input_changed_signal = pyqtSignal()

    def __init__(self):
        super().__init__()

        self.device = None
        self.sample_rate = 0
        self.trans_rate = 0
        self.channel_num = 0
        self.channel_names = None

        self.time_window = 0
        self.channel_scale = 0
        self.filter = False
        self.fmin = 0
        self.fmax = 0

        self.__init_from_default_file(get_abs_path('config/default_config.json'))

    def __init_from_default_file(self, file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            config_json = json.loads(f.read(), object_hook=json_to_object)

            self.device = config_json.device
            self.sample_rate = DEVICES_CONFIG[self.device][0]
            self.trans_rate = DEVICES_CONFIG[self.device][1]
            self.channel_num = config_json.channel_num
            self.channel_names = config_json.channel_names

            self.time_window = config_json.time_window
            self.channel_scale = config_json.channel_scale
            self.filter = config_json.filter
            self.fmin = config_json.fmin
            self.fmax = config_json.fmax

    def on_export_config_file(self):
        file_path, _ = QFileDialog.getSaveFileName(
            parent=None, caption="Export Config File", filter="Text Files(*.json);;All Files(*)")
        if file_path:
            f = open(file_path, 'w')
            config_json = json.dumps(self, default=lambda obj: obj.__dict__, indent=4)
            f.write(config_json)
            f.close()
            return True
        else:
            return False

    def on_import_config_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            parent=None, caption="Import Config File", filter="Text Files(*.json);;All Files(*)")
        if file_path:
            with open(file_path, 'r') as f:
                config_json = json.loads(f.read(), object_hook=json_to_object)

                self.on_device_changed(config_json.device)
                self.on_channel_changed(config_json.channel_num, config_json.channel_names)

                self.on_time_window_changed(config_json.time_window)
                self.on_channel_scale_changed(config_json.channel_scale)
                self.on_filter_changed(config_json.filter, config_json.fmin, config_json.fmax)
                self.config_input_changed_signal.emit()

    def on_device_changed(self, device):
        if device != self.device:
            self.device = device
            self.sample_rate = DEVICES_CONFIG[self.device][0]
            self.trans_rate = DEVICES_CONFIG[self.device][1]
            self.device_changed_signal.emit()

    def on_channel_changed(self, channel_num, channel_names):
        channel_changed = False
        if channel_num == CONFIG.channel_num:
            for i in range(0, channel_num):
                if channel_names[i] != CONFIG.channel_names[i]:
                    channel_changed = True
        else:
            channel_changed = True
        if channel_changed:
            self.channel_names = channel_names
            self.channel_num = channel_num
            self.channel_changed_signal.emit()

    def on_time_window_changed(self, time_window):
        if time_window != self.time_window:
            self.time_window = time_window
            self.time_window_changed_signal.emit()

    def on_channel_scale_changed(self, channel_scale):
        if channel_scale != self.channel_scale:
            self.channel_scale = channel_scale
            self.channel_scale_changed_signal.emit()

    def on_filter_changed(self, filter_, fmin, fmax):
        if filter_ != self.filter or self.fmin != fmin or self.fmax != fmax:
            self.filter = filter_
            self.fmin = fmin
            self.fmax = fmax
            self.filter_changed_signal.emit()


CONFIG = ExpConfig()
