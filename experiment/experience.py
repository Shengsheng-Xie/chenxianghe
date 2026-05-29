class experience():
    def __init__(self,path=None,label=None,time=None,num=None):
        self.path = path
        self.label = label
        self.time = time
        self.num = num

    def re_path(self):
        return self.path

    def re_label(self, pos: int):
        return self.label[pos]

    def re_time(self):
        return self.time

    def re_num(self):
        return self.num
