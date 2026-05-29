import numpy as np
from PyQt5.QtCore import QObject, pyqtSignal
import cv2
import mediapipe as mp
import time
from threading import Thread
from common.utils import get_abs_path

class CameraWidget(QObject):  # 继承自QObject
    change_pixmap = pyqtSignal(np.ndarray)

    def __init__(self):
        super(CameraWidget, self).__init__()
        self.cap = cv2.VideoCapture(0)  # 注意: 设备id一般是0,报错可能是摄像头被占用
        self.mode=0 # 0表示左手单手实验，1表示右手单手，2表示双手对比实验

        self.freq_show=False     # 显示帧数
        self.draw_flag=False    # 记录轨迹, 5秒内为true
        self.end=False          # 结束进程
        self.startTime = 0      # 开始记录时设置时间

        self.set_score = False  # 显示成绩
        self.score=0            # 成绩

        #  加入引导轨迹图
        self.picture = []
        self.trajfilepre=get_abs_path("img/cv_trajectory/")   # 轨迹文件名prefix
        self.trajfilename = "0.jpg"             # 轨迹文件名
        self.trajset=False       # 初始未显示轨迹,必须是0喔

        #  加入可视化轨迹
        self.imgCanvas = np.zeros((720, 1280, 3), np.uint8)  # Initialize as RGBA canvas

        # 记录实时轨迹
        self.xtraj_lt=[]
        self.ytraj_lt=[]
        self.timeseq_lt = []

        self.xtraj_rt = []
        self.ytraj_rt = []
        self.timeseq_rt=[]

    def start(self):
        self.run()

    def setmode(self,mode):
        if(mode=='left'):       self.mode=0
        elif(mode=='right'):    self.mode=1
        else:                   self.mode=2
        print(f'setmode={mode}')

    def run(self):
        ''' camera线程的执行逻辑 '''
        pTime = 0
        centerColor=(255,0,0)
        drawColor = (0, 0, 255)
        brushThickness = 25
        self.cnt_rt = 0
        self.cnt_lt = 0
        detector = handDetector()
        if self.mode!=2:
            capwidth, capheight = 640,480
        else:
            capwidth, capheight = 1280,720

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, capwidth)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, capheight)

        while True:
            success, img = self.cap.read()

            img = cv2.flip(img, 1)               # flip the img
            if self.mode==2:                             # 是否为双手模式
                img = detector.findHands(img,show=True)  # 标注左右手
                img = cv2.resize(img, (int(1280*0.65), int(720*0.65)))
            else:
                img = detector.findHands(img, show=False)
                img = cv2.resize(img, (640, 480))

            lmList_lt, bbox_lt = detector.findPosition(img,0)    # bbox = xmin, ymin, xmax, ymax
            lmList_rt, bbox_rt = detector.findPosition(img,1)    # bbox = xmin, ymin, xmax, ymax

            if self.freq_show:  ## 计算频率
                cTime = time.time()
                fps = 1 / (cTime - pTime)
                pTime = cTime
                cv2.putText(img, str(int(fps)), (10, 70), cv2.FONT_HERSHEY_PLAIN, 3, (255, 0, 255), 3)

            if self.set_score:  ## 显示分数
                status='Above Standard'
                if self.score>15: status='Latent Subject'
                if self.score> 40: status='Below Standard'

                cv2.putText(img, 'Frechet Dist:', (10, 45),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,244,202), 2,
                            lineType=cv2.LINE_AA)
                cv2.putText(img, str(int(self.score)), (150, 50),
                            cv2.FONT_HERSHEY_PLAIN, 2, (255, 222, 160), 3,
                            lineType=cv2.LINE_AA)
                cv2.putText(img, f'{status}', (10, 85),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,244,202), 2,
                            lineType=cv2.LINE_AA)


            if self.draw_flag and len(lmList_rt) != 0 and self.mode!=0:
                draw_flag_rt = True
            else:
                draw_flag_rt = False

            if self.draw_flag and len(lmList_lt) != 0 and self.mode!=1:
                draw_flag_lt = True
            else:
                draw_flag_lt = False

            ''' 记录轨迹 '''
            if draw_flag_rt:
                x1 = (bbox_rt[0] + bbox_rt[2]) // 2
                y1 = (bbox_rt[1] + bbox_rt[3]) // 2
                if self.mode!=2 or (int(x1*100/ img.shape[1])>=50):
                    self.xtraj_rt.append(int(x1*100/ img.shape[1])) # 归一化
                    self.ytraj_rt.append(int(y1*100/ img.shape[0]))
                    self.timeseq_rt.append(int((time.time()-self.startTime)*10))
                    if self.cnt_rt == 0:
                        xp, yp = x1, y1
                        self.cnt_rt += 1

                    cv2.line(img, (xp, yp), (x1, y1), centerColor, brushThickness)
                    cv2.line(self.imgCanvas, (xp, yp), (x1, y1), drawColor, brushThickness)
                    xp = x1
                    yp = y1

            if draw_flag_lt:
                x2 = (bbox_lt[0] + bbox_lt[2]) // 2
                y2 = (bbox_lt[1] + bbox_lt[3]) // 2
                if self.mode!=2 or (int(x2 * 100 / img.shape[1]) < 50):
                    self.xtraj_lt.append(int(x2 * 100 / img.shape[1]))  # 归一化
                    self.ytraj_lt.append(int(y2 * 100 / img.shape[0]))
                    self.timeseq_lt.append(int((time.time() - self.startTime) * 10))
                    if self.cnt_lt == 0:
                        xp2, yp2 = x2, y2
                        self.cnt_lt += 1

                    cv2.line(img, (xp2, yp2), (x2, y2), centerColor, brushThickness)
                    cv2.line(self.imgCanvas, (xp2, yp2), (x2, y2), drawColor, brushThickness)
                    xp2 = x2
                    yp2 = y2

            ''' 显示轨迹 '''
            self.imgCanvas = cv2.resize(self.imgCanvas, (img.shape[1], img.shape[0]))
            img = cv2.addWeighted(img, 1, self.imgCanvas, 0.6, 0)  # Blend only the brush strokes
            if self.trajset:
                self.picture = cv2.resize(self.picture, (img.shape[1], img.shape[0]))
                img = cv2.addWeighted(img,1,self.picture,1,0)

            self.change_pixmap.emit(img)

        cap.release()


    def clean_canvas(self):
        # reset，每个范式开始前调用的函数
        self.cnt_lt=0 # self.cnt=0
        self.cnt_rt=0
        self.xtraj_lt.clear()
        self.ytraj_lt.clear()
        self.xtraj_rt.clear()
        self.ytraj_rt.clear()
        self.timeseq_lt.clear()
        self.timeseq_rt.clear()
        self.imgCanvas = np.zeros((720, 1280, 3), np.uint8)  # Initialize as RGBA canvas

        self.set_score=False


    def get_trajectory(self):
        # 范式结束后调用的轨迹获取函数
        if self.mode==0:    # left hand only
            return self.xtraj_lt,self.ytraj_lt,self.timeseq_lt
        elif self.mode==1:  # right hand only
            return self.xtraj_rt,self.ytraj_rt,self.timeseq_rt
        else:               # both hands
            self.xtraj_rt=[-x+100 for x in self.xtraj_rt]      # x的中心偏移并反转 为了比较左右手
            return self.xtraj_lt,self.ytraj_lt,self.timeseq_lt,self.xtraj_rt,self.ytraj_rt,self.timeseq_rt

    def set_traj(self,id):  # 传入当前范式标号
        ''' 用于设置轨迹指导 '''
        if self.mode!=2:
            self.trajfilepre=get_abs_path("img/cv_trajectory/") + '/'  # 轨迹文件名prefix
        else:
            self.trajfilepre = get_abs_path("img/cv_trajectory/both_")  # 轨迹文件名prefix

        self.trajfile=self.trajfilepre+str(id)+'.jpg'
        print(self.trajfile)
        self.picture = cv2.imread(self.trajfile)    # BGR
        gray_picture = cv2.cvtColor(self.picture, cv2.COLOR_BGR2GRAY)
        _, binary_picture = cv2.threshold(gray_picture, 200, 255, cv2.THRESH_BINARY_INV)
        self.picture = cv2.cvtColor(binary_picture, cv2.COLOR_GRAY2BGR)  # 转换回BGR格式

        self.trajset = True # 放最后 否则线程内报错

    def shade_dist(self,num):
        self.set_score=True
        self.score=num

class handDetector():
    def __init__(self, mode=False, maxHands=2, detectionCon=0.5, trackCon=0.5):
        self.mode = mode
        self.maxHands = maxHands
        self.detectionCon = detectionCon
        self.trackCon = trackCon

        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(self.mode, self.maxHands,1,
        self.detectionCon, self.trackCon)
        self.mpDraw = mp.solutions.drawing_utils
        self.tipIds = [4, 8, 12, 16, 20]

    def findHands(self, img,show=False, draw=True):
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(imgRGB)
        # 初始化绘图工具
        mp_drawing = mp.solutions.drawing_utils

        if self.results.multi_hand_landmarks:
            for hand_landmarks, handedness in zip(self.results.multi_hand_landmarks, self.results.multi_handedness):
                if draw:
                    self.mpDraw.draw_landmarks(
                        img,
                        hand_landmarks,
                        self.mpHands.HAND_CONNECTIONS,
                        connection_drawing_spec=mp_drawing.DrawingSpec(thickness=2),
                    )
                    if show:
                        # 获取手的类型（左手或右手）
                        hand_label = handedness.classification[0].label
                        # 在图像上显示手的类型
                        h, w, _ = img.shape
                        cx, cy = int(hand_landmarks.landmark[0].x * w), int(hand_landmarks.landmark[0].y * h)
                        cv2.putText(img, hand_label, (cx - 20, cy - 20), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2,
                                    cv2.LINE_AA)

        return img

    # def findPosition(self, img, handNo=0, draw=True):
    #     xList = []
    #     yList = []
    #     bbox = []
    #     self.lmList = []
    #     if self.results.multi_hand_landmarks and len(self.results.multi_hand_landmarks) > handNo:
    #         myHand = self.results.multi_hand_landmarks[handNo]
    #         for id, lm in enumerate(myHand.landmark):
    #             # print(id, lm)
    #             h, w, c = img.shape
    #             cx, cy = int(lm.x * w), int(lm.y * h)
    #             xList.append(cx)
    #             yList.append(cy)
    #             # print(id, cx, cy)
    #             self.lmList.append([id, cx, cy])
    #             if draw:
    #                 cv2.circle(img, (cx, cy), 5, (255, 0, 255), cv2.FILLED)
    #
    #     if xList and yList:
    #         xmin, xmax = min(xList), max(xList)
    #         ymin, ymax = min(yList), max(yList)
    #     else:
    #         xmin=xmax=ymin=ymax=0
    #
    #     bbox = xmin, ymin, xmax, ymax
    #
    #     if draw and xList and yList:
    #         cv2.rectangle(img, (xmin - 20, ymin - 20), (xmax + 20, ymax + 20),
    #         (0, 255, 0), 2)
    #
    #     return self.lmList, bbox

    def findPosition(self, img, handtype=0, draw=True):
        # handtype==0:捕捉左手 ；==1：捕捉右手
        xList = []
        yList = []
        bbox = []
        self.lmList = []

        hand_label = "Left" if handtype == 0 else "Right"

        if self.results.multi_handedness:
            for idx, hand_info in enumerate(self.results.multi_handedness):
                if hand_info.classification[0].label == hand_label:
                    myHand = self.results.multi_hand_landmarks[idx]

                    for id, lm in enumerate(myHand.landmark):
                        h, w, c = img.shape
                        cx, cy = int(lm.x * w), int(lm.y * h)
                        xList.append(cx)
                        yList.append(cy)
                        self.lmList.append([id, cx, cy])
                        if draw:
                            cv2.circle(img, (cx, cy), 5, (255, 0, 255), cv2.FILLED)

                    if xList and yList:
                        xmin, xmax = min(xList), max(xList)
                        ymin, ymax = min(yList), max(yList)
                    else:
                        xmin = xmax = ymin = ymax = 0

                    bbox = xmin, ymin, xmax, ymax

                    if draw and xList and yList:
                        cv2.rectangle(img, (xmin - 20, ymin - 20), (xmax + 20, ymax + 20), (0, 255, 0), 2)

                    break  # 只处理第一个匹配的手

        return self.lmList, bbox