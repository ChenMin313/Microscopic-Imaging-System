from PyQt5.uic import loadUi
from cameraControl import CameraController
from motor import MotorController
from imageProcess import ImageProcessing
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtWidgets import *



class MyWindow(QMainWindow):
    def __init__(self):
        super(MyWindow, self).__init__()
        loadUi('MyUI.ui', self)

        self.camController = CameraController(self)
        self.motorController = MotorController(self)
        self.imageProcessing = ImageProcessing(self)
        self.treeWidget.expandAll()

        self.treeWidget.setStyleSheet("""
        QTreeView {
            alternate-background-color: #e0e0e0;
            background: #f0f0f0;
        }

        QTreeView::item {
            border: 1px solid #d9d9d9;
            padding: 5px;
            margin: 1px;
        }

        QTreeView::item:selected {
            background-color: #6897bb;
            color: white;
        }
        """)
        self.initUI()

        self.treeWidget.setColumnWidth(0, 250)
        self.treeWidget.setColumnWidth(1, 150)
        self.treeWidget.header().setSectionResizeMode(0, QHeaderView.Fixed)
        self.treeWidget.header().setSectionResizeMode(1, QHeaderView.Fixed)
        self.treeWidget.setFixedWidth(440)

    def initUI(self):
        # 获取屏幕分辨率
        screen = QDesktopWidget().screenGeometry()
        # 设置窗口大小为屏幕的 80%，并将结果转换为整数
        self.resize(int(screen.width() * 0.8), int(screen.height() * 0.8))
        # 窗口居中显示
        self.center()

    def center(self):
        # 获取窗口的几何信息
        qr = self.frameGeometry()
        # 获取屏幕的中心点
        cp = QDesktopWidget().availableGeometry().center()
        # 将窗口的中心点设置为屏幕的中心点
        qr.moveCenter(cp)
        # 移动窗口的左上角到其几何矩形的左上角，实际上就是让窗口居中
        self.move(qr.topLeft())

    def closeEvent(self, event):
        """重写关闭事件处理函数，确保应用程序关闭时释放资源"""
        reply = QMessageBox.question(self, '消息',
                                     "你确定要退出吗?", QMessageBox.Yes |
                                     QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            self.imageProcessing.eng.quit()
            # self.motorController.cleanUp()  # 调用清理函数
            event.accept()
        else:
            event.ignore()


if __name__ == "__main__":
    try:
        app = QApplication([])
        window = MyWindow()
        window.show()
        app.exec_()
    except Exception as e:
        print("Caught an exception: ", e)