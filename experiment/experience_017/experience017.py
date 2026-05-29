import os
from ..experience import experience

# experience 的 派生类
class experience_017(experience):
    def __init__(self):
        super(experience_017,self).__init__()
        self.path = 'experiment/experience_017/0.gif'
        self.label = ['0','1','7']
        self.time = 5
        self.num = 1

    # def re_path(self):
    #     return self.path
    #
    # def re_label(self, pos: int):
    #     return self.label[pos]
    #
    # def re_time(self):
    #     return self.time
