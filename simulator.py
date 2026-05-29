from time import sleep

import serial
import struct


class StimulatorInterface:
    def __init__(self, port='simulator'):
        """
        初始化StimulatorInterface类，设置串口通信参数。

        :param port: 串口端口名称
        """
        self.ser = serial.Serial(port, 115200, timeout=0.1)
        self.mode = 0x01

    def read_device_data(self):
        """
        从设备读取状态信息并解析。

        :return: 解析后的数据字典
        """
        lines = self.ser.readlines()
        # try:
        #     # 读取所有行数据
        #     lines = self.ser.readlines()
        #
        #     # 解析每一行数据
        #     results = []
        #     for line in lines:
        #         results.append(self.parse_packet(line))
        #
        #     print(results)
        #
        #     return results
        #
        # except Exception as e:
        #     print(f"读取设备状态时发生错误: {e}")
        #     return None

    def parse_packet(self, packet):
        """
        解析数据包内容。

        :param packet: 原始字节数据包
        :return: 解析后的数据字典
        """
        try:
            if packet[:2] != b'Z\xa5':
                raise ValueError("无效的包头")

            data_length = packet[2]
            command = packet[3]
            var_address_H = packet[4]
            var_address_L = packet[5]
            value_H = packet[6]
            value_L = packet[7]
            crc_received = struct.unpack('>H', packet[8:10])[0]
            crc_calculated = self.calculate_crc(packet[:-2])

            # if crc_received != crc_calculated:
            #     raise ValueError("校验错误")

            state = self.parse_state(var_address_H, var_address_L, value_H, value_L)

            # print(
            #     'header:', packet[:2],
            #     'data_length:', data_length,
            #     'command:', command,
            #     'var_address_H:', var_address_H,
            #     'var_address_L:', var_address_L,
            #     'value_H:', value_H,
            #     'value_L:', value_L,
            #     'crc_received:', crc_received,
            #     'crc_calculated:', crc_calculated,
            #     'state:', state
            # )

            return {
                'header': packet[:2],
                'data_length': data_length,
                'command': command,
                'var_address_H': var_address_H,
                'var_address_L': var_address_L,
                'value_H': value_H,
                'value_L': value_L,
                'crc_received': crc_received,
                'crc_calculated': crc_calculated,
                'state': state
            }

        except Exception as e:
            print(f"解析数据包时发生错误: {e}")
            return None

    def parse_state(self, var_address_H, var_address_L, value_H, value_L):
        """
        解析设备状态信息。

        :param var_address_H: 变量地址高字节
        :param var_address_L: 变量地址低字节
        :param value_H: 数值高字节
        :param value_L: 数值低字节
        :return: 解析后的状态信息
        """
        if var_address_H == 0x20 and var_address_L == 0x00:
            modes = {0x01: "放松模式", 0x02: "力量模式", 0x03: "恢复模式", 0x04: "调节模式"}
            return modes.get(value_L, "未知模式")

        elif var_address_H == 0x20 and var_address_L == 0x02:
            return "退出/返回"

        elif var_address_H == 0x20 and 0x08 <= var_address_L <= 0x0C:
            return f"强度调节: 刺激强度 {value_L}"

        elif var_address_H == 0x10 and var_address_L == 0x02:
            return "刺激开关: 开" if value_L == 0x1D else "刺激开关: 关"

        elif var_address_H == 0x20 and var_address_L == 0x40:
            return "蓝牙连接" if value_L == 0x17 else "蓝牙断开"

        elif var_address_H == 0x20 and var_address_L == 0x42:
            battery_levels = {0x19: "1 格", 0x1A: "2 格", 0x1B: "3 格 (满格)"}
            return battery_levels.get(value_L, "低电量")

        elif var_address_H == 0x20 and var_address_L == 0x44:
            battery_levels = {0x00: "1 格", 0x01: "2 格", 0x02: "3 格 (满格)"}
            return battery_levels.get(value_L, "低电量")

        elif var_address_H == 0x20 and var_address_L == 0x3C:
            return f"刺激时间: {value_L} 分钟"

        elif var_address_H == 0x20 and var_address_L == 0x3E:
            return f"刺激时间: {value_L} 秒"

        elif var_address_H == 0x30 and var_address_L == 0x00:
            return f"时间条: {value_H << 8 | value_L}"

        else:
            return "未知状态"

    def calculate_crc(self, data):
        """
        计算CRC-16/MODBUS校验值。

        :param data: 待计算CRC校验的数据
        :return: CRC校验值
        """
        crc_value = 0xFFFF
        for byte in data:
            crc_value ^= byte
            for _ in range(8):
                if crc_value & 0x0001:
                    crc_value = (crc_value >> 1) ^ 0xA001
                else:
                    crc_value >>= 1
        return crc_value

    def send_command(self, command):
        """
        发送命令到设备，附加CRC校验值。

        :param command: 待发送的命令
        """
        crc = self.calculate_crc(command)
        command += struct.pack('<H', crc)  # 将CRC校验值添加到命令末尾
        self.ser.write(command)  # 通过串口发送命令

    def select_mode(self, mode):
        """
        选择刺激模式。

        :param mode: 模式值（0x01: 放松模式, 0x02: 力量模式, 0x03: 恢复模式, 0x04: 调节模式）
        """
        if mode != None:
            self.mode = mode
        # 模式选择指令
        command = [0x5A, 0xA5, 0x08, 0x83, 0x20, 0x00, 0x01, 0x00, self.mode]
        self.send_command(command)

    def adjust_intensity(self, channel, intensity):
        """
        调节指定通道的刺激强度。

        :param channel: 通道号（1-8）
        :param intensity: 刺激强度（0-60）
        """
        if 1 <= channel <= 8:
            # 计算变量地址低字节，根据通道号决定
            address_L = 0x08 + channel-1
            # 强度调节指令
            command = [0x5A, 0xA5, 0x08, 0x83, 0x20, address_L, 0x01, 0x00, intensity]
            self.send_command(command)
        else:
            raise ValueError("Channel must be between 1 and 8")

    def toggle_stimulation(self, state):
        """
        控制刺激的开关。

        :param state: 刺激状态（True: 打开, False: 关闭）
        """
        # 刺激开关指令
        value = 0x1D if state else 0x1C
        command = [0x5A, 0xA5, 0x08, 0x83, 0x10, 0x02, 0x01, 0x00, value]
        self.send_command(command)

    def reset_intensity(self, channel, intensity):
        self.select_mode(self.mode)
        self.read_device_data()
        self.adjust_intensity(channel, intensity)

    def close_serial(self):
        self.ser.close()

# # 示例使用
# stimulator = StimulatorInterface('COM3')  # 初始化刺激接口
# stimulator.select_mode(0x02)  # 选择放松模式
# stimulator.toggle_stimulation(False)

# stimulator.read_device_data()
# for i in range(1,9):
#     stimulator.adjust_intensity(i, 30)  # 调节第1通道的强度到30
#     stimulator.read_device_data()
# stimulator.adjust_intensity(1, 5)
# stimulator.read_device_data()
# stimulator.adjust_intensity(2, 0)
# stimulator.read_device_data()
# stimulator.adjust_intensity(3, 0)
# stimulator.read_device_data()
# stimulator.adjust_intensity(4, 0)
# stimulator.read_device_data()
# stimulator.adjust_intensity(5, 0)
# stimulator.read_device_data()
# stimulator.adjust_intensity(6, 0)
# stimulator.read_device_data()
# stimulator.adjust_intensity(7, 0)
# stimulator.read_device_data()
# stimulator.adjust_intensity(8, 0)
# stimulator.read_device_data()
# stimulator.toggle_stimulation(True)  # 打开刺激
# stimulator.read_device_data()

