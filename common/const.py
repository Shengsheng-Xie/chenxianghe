from .utils import get_electrode_pos

ELECTRODE_POS = get_electrode_pos()

ELECTRODE_NAMES = [
    'FPz', 'FP1', 'FP2', 'AF7', 'AF3', 'AFz', 'AF4', 'AF8',
    'F7', 'F5', 'F3', 'F1', 'Fz', 'F2', 'F4', 'F6', 'F8',
    'FT7', 'FC5', 'FC3', 'FC1', 'FCz', 'FC2', 'FC4', 'FC6', 'FT8',
    'T7', 'C5', 'C3', 'C1', 'Cz', 'C2', 'C4', 'C6', 'T8',
    'TP7', 'CP5', 'CP3', 'CP1', 'CPz', 'CP2', 'CP4', 'CP6', 'CP8',
    'P7', 'P5', 'P3', 'P1', 'Pz', 'P2', 'P4', 'P6', 'P8',
    'PO7', 'PO3', 'POz', 'PO4', 'PO8', 'O1', 'O2', 'Oz'
]

DEVICES = ["g.tec", "Brain Product", "Simulator"]

DEVICES_CONFIG = {
    "Simulator": (250, 10)
}

TAB_BUTTON_SIZE = TAB_BAR_WIDTH = 60
ELECTRODE_BUTTON_SIZE = 48

TOP_BAR_HEIGHT = 65

CHANNEL_CURVE_COLORS = ['#454d67', '#f9ad00', '#4ee07c', '#2cc6c8', '#a780f3',
                        '#e9cc40', '#a1a1a1', '#5cb1ee', '#f8c094', '#a8f0be',
                        '#cab3f8', '#81ddde', '#9acff5']

MAX_TIME_WINDOW = 10
MIN_TIME_WINDOW = 2

MAX_CHANNEL_SCALE = 1000
MIN_CHANNEL_SCALE = 20

MAX_FILTER = 100.0
MIN_FILTER = 0.1
