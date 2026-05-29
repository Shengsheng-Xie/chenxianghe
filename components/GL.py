import os.path
import sys
from pathlib import Path

import numpy as np
import pyrender
import trimesh
from PyQt5.QtOpenGL import QGLWidget
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget


class PyrenderWidget(QGLWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = None
        self.viewer = None

    def initializeGL(self):
        # 加载GLTF模型
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        base_dir = Path.cwd()
        scene = trimesh.load(base_dir / "img" / "3d_model" / "scene.gltf")

        # 创建pyrender场景
        render_scene = pyrender.Scene()

        # 提取并修改目标几何体
        for name, mesh in scene.geometry.items():
            render_scene.add(pyrender.Mesh.from_trimesh(mesh))

        # 创建pyrender视口并显示模型
        self.viewer = pyrender.Viewer(
            render_scene, use_raymond_lighting=True, run_in_thread=False
        )

    def change_model(self):
        # 加载GLTF模型
        scene = trimesh.load("scene_modified.gltf")

        # 创建pyrender场景
        render_scene = pyrender.Scene()

        # 提取并修改目标几何体
        for name, mesh in scene.geometry.items():
            render_scene.add(pyrender.Mesh.from_trimesh(mesh))

        # 创建pyrender视口并显示模型
        self.viewer = pyrender.Viewer(
            render_scene, use_raymond_lighting=True, run_in_thread=False
        )

    def paintGL(self):
        if self.viewer:
            self.viewer.render_lock.acquire()
            self.viewer._renderer._render_scene(self.viewer.scene)
            self.viewer.render_lock.release()
