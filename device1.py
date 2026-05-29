import socket
import numpy as np
import os
import threading
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
import time

MAX_BYTES = 65535

class jidian_device(QObject):
    trigger = pyqtSignal()
    begin_recieve_trigger = pyqtSignal()
    datasignal = pyqtSignal(np.ndarray)
    over = pyqtSignal()
    global n_pre


    def __init__(self, ip: str, port_server: int, port_client: int, num: int, out_path: str):
        super(jidian_device,self).__init__()

        self.port_server = port_server    #监听端口
        self.port_client = port_client  #服务器端口
        self.ip = ip    #监听ip
        self.socket = None
        self.flag = False   #接收状态
        self.text = []    #接收到的初始数据
        self.n_pre = num
        self.pos = 0    #标志读取text位置
        self.end = 0
        self.pos_d = 0  # 标志读取text位置
        self.end_d = 0
        self.pos_l = 0  #标志读取划分后列表位置
        self.end_l = 0
        self.out_info = []
        self.out_info_d = []
        self.down_f = 500
        self.lock = threading.Lock()    #对num访问
        self.Fs = 8
        self.direct_num = 500
        self.num = self.n_pre*self.Fs
        self.begin_recieve = False #开始收到了数据
        if os.path.exists(out_path) == False:
            os.makedirs(out_path)
        self.out_path_pre = out_path
        # @@ 与仿真相关的数据成员
        self.simu_flag = True
        self.simu_file = ''
        self.simu_file_pre=''
        # self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # print('socket')
        # # 连接到服务器
        # self.socket.connect((self.ip, self.port_server))
        # print('socket')
        # # 发送 'S' 表示开始连接
        # start = 'S'.encode("ascii")
        # self.socket.sendall(start)
        # print('start')
        # 接收服务器的响应
        # data = self.socket.recv(MAX_BYTES)  # 假设响应不会超过 1024 字节
        # text = data.decode('ascii')
        # print(text)

        # 关闭 socket
        # self.socket.close()


    #连接设备处于等待状态
    def ready_socket(self):
        # 初始udp发'S'连接
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind((self.ip, self.port_server))
        start = 'S'
        start = start.encode("ascii")
        address = (self.ip, self.port_client)
        self.socket.sendto(start, address)
        # data,_ = self.socket.recvfrom(MAX_BYTES)
        # text = data.decode('ascii')
        # print(text)
        self.socket.close()

    # 建立socket
    def build_socket(self, order=0):
        self.order = order
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        print(f"Binding to IP: {self.ip}, Port: {self.port_server}")
        self.socket.bind((self.ip, self.port_server))
        print('Listening at {}'.format(self.socket.getsockname()))
        self.collect_data()


    def collect_data(self):
        ''' 实时采集数据的函数 子线程执行 '''
        if self.flag == True:
            start = 'X'
            start = start.encode("ascii")
            address = (self.ip, self.port_client)
            self.socket.sendto(start, address)
            # self.socket.sendall(start)
        self.text = []
        self.num = self.n_pre*self.Fs   # 5*8=40    5s要采集的总样本数
        self.out_info = []
        self.end_l = 0
        self.pos_l = 0
        self.direct_num = 500
        self.pos=0
        npans=[]

        while True:
            ''' 采集流程 '''
            if self.num == 0: # 一次采集结束
                self.stop_collect()
                break
            else:
                data,address = self.socket.recvfrom(MAX_BYTES)
                text = data.decode('ascii')
                print('The client at {} says {!r}'.format(address, text))

                if self.n_pre*self.Fs == self.num:  # 开始接收数据
                    self.begin_recieve = True
                    self.begin_recieve_trigger.emit()
                if self.begin_recieve:
                    self.text.append(text)
                    self.end = len(self.text)

            self.lock.acquire()
            self.num -= 1
            self.lock.release()

            ''' 处理数据并传输 '''
            # @@UDP模式
            if self.pos != self.end:
                for epoch in self.text[self.pos:self.end]:  # 处理 未处理部分
                    lines = epoch.split('\t\r\n')  # 按行切分
                    lines.pop()
                    for line in lines:
                        line_np = line.split('\t')
                        self.out_info.append(line_np)

            self.pos = self.end

            if len(self.out_info) == 0:
                npans=np.array([0, 0, 0, 0, 0, 0, 0, 0])
            else:
                self.pos_l = self.end_l
                self.end_l = len(self.out_info)
                if self.pos_l != self.end_l:
                    out_info = [[float(element) for element in sublist] for sublist in self.out_info[0:self.end_l]]
                    npans= np.array(out_info)
                else:
                    npans= np.array([])

            self.datasignal.emit(npans)
            print(f'self.datasignal.emit(npans), {npans.shape}')


        self.over.emit()

        ''' save '''
        if self.text != None:
            self.direct = self.data_load()
            self.trigger.emit()

    # 停止接受
    def stop_collect(self):
        terminal = 'Y'
        terminal = terminal.encode("ascii")
        address = (self.ip, self.port_client)
        self.socket.sendto(terminal, address)
        self.socket.close()

    def simu_collect_data(self, order=0):
        self.order = order
        self.data_load()

    # 存储所采集的数据到data文件夹
    def data_load(self):
        print("--Data loading--")
        out_info = []
        #self.out_path = self.out_path_pre + '\\' + '{}{}'.format(self.label, '.txt')
        if self.order != 0:
            out_path = rf'{self.out_path_pre}/{self.order}'
            if os.path.exists(out_path) == False:
                os.makedirs(out_path)
            self.out_path = rf'{out_path}/{self.label}.txt'
        else:
            self.out_path = rf'{self.out_path_pre}/{self.label}.txt'
        print(f'have set self.out_path={self.out_path}')

        if self.simu_flag==False:
            '''实时模式'''
            for epoch in self.text:
                lines = epoch.split('\t\r\n')
                lines.pop()
                for line in lines:
                    line_np = line.split('\t')
                    # line_np.append(self.label)
                    line_np_change = [float(element) for element in line_np]
                    line_np_change.append(self.label)
                    out_info.append(line_np_change)
        else:
            '''simu模式'''
            out_info=self.get_simudata(no_end=True)

        np.savetxt(self.out_path, out_info, fmt="%s")
        return np.array(out_info)

    # 修改标签
    def change_label(self, label):
        self.label = label

    # @@ 读取模拟数据self.simu_file.txt为list格式，并返回之。用于simu模式。no_end：是否保留每行最后的label
    def get_simudata(self,no_end:bool):
        print('---SIMULATION mode---')
        out_info=[]    # 先清空

        self.simu_file = rf'{self.simu_file_pre}/{self.label}.txt'
        print(f'have set simu_file={self.simu_file}')

        with open(self.simu_file, 'r') as file:
            lines = file.readlines()

        for line in lines:
            # 移除每行末尾的换行符并按空格分割
            line_data = line.strip().split()
            # 将字符串转换为浮点数，并且不包括最后一个数据
            if no_end==True: data_row = [float(val) for val in line_data[0:8]]
            else: data_row = [float(val) for val in line_data[:]]
            # 添加处理后的数据行到二维列表中
            out_info.append(data_row)

        return out_info

    def collect_data_simu(self):
        ''' 仿真模式下的数据采集 子线程执行 '''
        npans=[]
        self.pos_l=0
        self.end_l=0
        self.out_info=self.get_simudata(no_end=True) # 清空并读取内容到out_info中
        while True:
            if self.end_l >= 4000:  # txt传输完成
                break
            '''每次提供一批数据'''
            self.pos_l = self.end_l
            self.end_l +=80
            npans = np.array(self.out_info[0:self.end_l])

            self.datasignal.emit(npans)
            print(f'self.datasignal.emit(npans), {npans.shape}')
            time.sleep(0.1)     # 模拟暂停

        self.over.emit()


    #供给实时数据给看肌肉变化
    def support_direct(self):
        if self.end_l > 100 and self.num != 0:
            return np.array(self.out_info[self.end_l-100:]),self.end_l
        else:
            return [],0


    # 供给实时数据给绘制运动轨迹
    def support_move(self):
        end = len(self.out_info)
        # print('0')
        if end > 300 and self.num != 0:

            return np.array(self.out_info[end-300:end]),end
        elif self.num == 0 and end > 300:
            return [],-1
        else:
            return [],0


    # 关闭设备连接
    def close_bind(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind((self.ip, self.port_server))
        close = 'T'
        close = close.encode("ascii")
        address = (self.ip, self.port_client)
        self.socket.sendto(close, address)
        self.socket.close()

    #提供实际接收数据以进行信号绘制
    # def support_data(self):
    #     # @@仿真模式，直接提供文本数据
    #     if self.simu_flag==True:
    #         if self.end_l >= 4000:  # txt传输完成
    #             return [], False
    #
    #         if self.simu_fst==True :
    #             self.out_info=self.get_simudata(no_end=True) # 清空并读取内容到out_info中
    #
    #         '''每次提供一批数据'''
    #         self.simu_fst=False
    #         self.pos_l = self.end_l
    #         self.end_l +=70
    #         print(f'device supporting: end_l={self.end_l}')
    #
    #         return np.array(self.out_info[0:self.end_l]),True     # 传送数据
    #
    #     # @@UDP模式
    #     if self.pos != self.end:
    #         for epoch in self.text[self.pos:self.end]:  # 处理 未处理部分
    #             lines = epoch.split('\t\r\n')   # 按行切分
    #             lines.pop()
    #             for line in lines:
    #                 line_np = line.split('\t')
    #                 self.out_info.append(line_np)
    #
    #     self.pos = self.end
    #
    #     if len(self.out_info) == 0:
    #         return np.array([0,0,0,0,0,0,0,0]),False
    #     else:
    #         self.pos_l = self.end_l
    #         self.end_l = len(self.out_info)
    #         self.lock.acquire()
    #         if self.pos_l != self.end_l:
    #             # self.end = len(self.out_info)
    #             # float_lst = [float(item) for item in lst]
    #
    #             out_info = [[float(element) for element in sublist] for sublist in self.out_info[0:self.end_l]]
    #
    #             self.lock.release()
    #             # self.down_f += 500
    #             print(len(out_info))
    #             return np.array(out_info),True
    #
    #         elif self.num != 0:
    #             self.lock.release()
    #             return [],False
    #         else:
    #             self.lock.release()
    #             return [],True





