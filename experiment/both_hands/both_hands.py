import os
from ..experience import experience

# experience 的 派生类
class both_hands(experience):
    def __init__(self):
        super(both_hands,self).__init__()
        self.path = 'experiment/both_hands/circle.gif'
        self.label = ['circle','squre']
        self.time = 5
        self.num = 1

