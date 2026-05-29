import os
from ..experience import experience

class sequential_ex(experience):
    def __init__(self):
        super(sequential_ex,self).__init__()
        self.path = r'experiment\sequential_experiment\f1.gif'
        self.label = ['f1','f2','f3','f4']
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
