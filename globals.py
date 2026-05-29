# globals.py
scale_factor = None # 全局缩放因子
MODE_BOTH_HANDS="both_hands"# 双手对照实验的模式名称

def initialize_scale_factor():
    from PyQt5.QtWidgets import QApplication
    # 获取屏幕分辨率和DPI
    screen = QApplication.primaryScreen()
    if screen is None:
        raise RuntimeError("Failed to get primary screen. Ensure QApplication is initialized correctly.")
    screen_size = screen.size()
    dpi = screen.logicalDotsPerInch()
    # 基准屏幕大小和DPI（可以根据开发环境的屏幕设置）
    base_width, base_height = 1536, 960
    base_dpi = 96
    print(f'screen={screen},screen_size={screen_size},dpi={dpi}')
    # 计算缩放因子
    width_ratio = screen_size.width() / base_width
    height_ratio = screen_size.height() / base_height
    dpi_ratio = dpi / base_dpi

    global scale_factor
    scale_factor = min(width_ratio, height_ratio, dpi_ratio)
    print(f'scale_factor={scale_factor}')

def scale_size(width, height):
    global scale_factor
    return int(width * scale_factor), int(height * scale_factor)