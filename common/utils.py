import os
import sys
from collections import namedtuple

from scipy import signal


def band_pass_filter(data, axis, f, fmin, fmax):
    b, a = signal.butter(2, [fmin * 2 / f, fmax * 2 / f], 'bandpass')
    filter_data = signal.filtfilt(b, a, data, axis=axis)
    return filter_data


def json_to_object(json_dict):
    return namedtuple('X', json_dict.keys())(*json_dict.values())


def get_electrode_pos():
    def trans_top_right(center_pos, pos):
        return 2 * center_pos[0] - pos[0], pos[1]

    def trans_bottom_right(center_pos, pos):
        return 2 * center_pos[0] - pos[0], 2 * center_pos[1] - pos[1]

    def trans_bottom_left(center_pos, pos):
        return pos[0], 2 * center_pos[1] - pos[1]

    electrode_pos = {
        'FPz': (375, 45),
        'AFz': (375, 115),
        'Fz': (375, 175),
        'FCz': (375, 235),
        'FC1': (315, 232),
        'FC3': (258, 228),
        'FC5': (200, 223),
        'FT7': (140, 213),
        'Cz': (375, 295),  # 对称中心
        'C1': (310, 295),
        'C3': (250, 295),
        'C5': (185, 295),
        'T7': (125, 295),
        'F1': (322, 170),
        'F3': (272, 165),
        'F5': (224, 155),
        'F7': (175, 145),
        'FP1': (300, 60),
        'AF3': (290, 115),
        'AF7': (230, 95)
    }
    pair_top_right = {
        'C2': 'C1', 'C4': 'C3', 'C6': 'C5', 'T8': 'T7',
        'FC2': 'FC1', 'FC4': 'FC3', 'FC6': 'FC5', 'FT8': 'FT7',
        'F2': 'F1', 'F4': 'F3', 'F6': 'F5', 'F8': 'F7',
        'AF4': 'AF3', 'AF8': 'AF7',
        'FP2': 'FP1',
    }
    for e in pair_top_right:
        electrode_pos[e] = trans_top_right(electrode_pos['Cz'], electrode_pos[pair_top_right[e]])
    pair_bottom_right = {
        'CP2': 'FC1', 'CP4': 'FC3', 'CP6': 'FC5', 'CP8': 'FT7',
        'P2': 'F1', 'P4': 'F3', 'P6': 'F5', 'P8': 'F7',
        'PO4': 'AF3', 'PO8': 'AF7',
        'O2': 'FP1'
    }
    for e in pair_bottom_right:
        electrode_pos[e] = trans_bottom_right(electrode_pos['Cz'], electrode_pos[pair_bottom_right[e]])
    pair_bottom_left = {
        'CPz': 'FCz', 'Pz': 'Fz', 'POz': 'AFz', 'Oz': 'FPz',
        'CP1': 'FC1', 'CP3': 'FC3', 'CP5': 'FC5', 'TP7': 'FT7',
        'P1': 'F1', 'P3': 'F3', 'P5': 'F5', 'P7': 'F7',
        'PO3': 'AF3', 'PO7': 'AF7',
        'O1': 'FP1'
    }
    for e in pair_bottom_left:
        electrode_pos[e] = trans_bottom_left(electrode_pos['Cz'], electrode_pos[pair_bottom_left[e]])
    return electrode_pos


def get_abs_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.abspath(os.path.join(base_path, relative_path)).replace("\\", "/")
