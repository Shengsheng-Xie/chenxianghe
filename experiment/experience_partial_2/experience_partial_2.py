import os
from ..experience import experience

class experience_partial_2(experience):
    def __init__(self):
        super(experience_partial_2,self).__init__()
        self.path = r'experiment\experience_partial_2\0.gif'
        self.label = ['0','1','4','5','7','9']
        self.time = 5
        self.num = 10

    # def re_path(self):
    #     return self.path
    #
    # def re_label(self, pos: int):
    #     return self.label[pos]
    #
    # def re_time(self):
    #     return self.time
