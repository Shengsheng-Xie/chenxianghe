from pathlib import Path

from experience import experience


class adsade(experience):
    # def __init__(self, path=r"D:/python/pythonProject/colect_data/experiment/experience3\0.gif", label=['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'im0', 'im1', 'im2', 'im3', 'im4', 'im5', 'im6', 'im7', 'im8', 'im9'], time=4, num=10):
    def __init__(
        self,
        path=Path.cwd() / "experiment" / "experience3" / "0.gif",
        label=[
            "0",
            "1",
            "2",
            "3",
            "4",
            "5",
            "6",
            "7",
            "8",
            "9",
            "im0",
            "im1",
            "im2",
            "im3",
            "im4",
            "im5",
            "im6",
            "im7",
            "im8",
            "im9",
        ],
        time=4,
        num=10,
    ):
        super().__init__(path, label, time, num)
