# 导入所需的模块和库
import gxipy as gx  # 导入gxipy库，该库用于访问大恒相机的API
from PyQt5.QtWidgets import *  # 导入PyQt5中的QtWidgets模块，用于创建GUI应用程序的组件
from PyQt5.QtCore import QTimer, QThread, pyqtSignal  # 导入PyQt5中的QtCore模块，用于处理定时器、线程和信号
from PyQt5.QtCore import *  # 再次导入PyQt5中的QtCore模块
from PyQt5.QtGui import QPalette, QBrush, QPixmap  # 导入PyQt5中的QtGui模块，用于处理GUI的外观
from PyQt5.QtGui import *  # 再次导入PyQt5中的QtGui模块
import cv2  # 导入OpenCV库，用于图像处理和计算机视觉任务
import datetime  # datetime库用于处理日期和时间
import numpy as np  # 导入NumPy库，用于高性能数值计算
import os
from datetime import datetime
from PIL import Image
import threading


class WorkThread(QThread):
    trigger = pyqtSignal(str)

    def __init__(self):
        super(WorkThread, self).__init__()

    def run(self):
        self.trigger.emit('')

class CameraController(QObject):
    def __init__(self, parent):
        super().__init__(parent)
        self.cam = None
        # 初始化相机扫描成功标志位
        self.camera_scan_success = False
        # 相机开关状态标志位
        self.open_camera_flag = False
        self.image = None
        # 相机开始工作标志位
        self.start_flag = 0
        self.timer = QTimer(self)
        self.parent = parent
        # 创建一个 QTimer 对象用于定时更新界面
        # self.timer = QTimer(self)
        self.fps = 100
        self.parent = parent
        # 创建一个 WorkThread 对象，用于实现子线程的工作
        self.work0 = WorkThread()
        # 将子线程的 trigger 信号连接到 show_camera 槽函数
        self.work0.trigger.connect(self.show_camera)
        # 将定时器的超时信号连接到 show_camera1 槽函数
        self.timer.timeout.connect(self.show_camera1)

        # 相机控制模块的节点
        parent_item = self.parent.treeWidget.topLevelItem(0)

        # 扫描相机 第1行
        child_item_scan = parent_item.child(0)
        self.btn_cameraScan = QPushButton("扫描相机")
        # 在子节点的第2列添加按钮
        self.parent.treeWidget.setItemWidget(child_item_scan, 1, self.btn_cameraScan)

        # 打开相机 第2行
        child_item_On_Off = parent_item.child(1)
        self.btn_cameraOn_Off = QPushButton("打开相机")
        # 在子节点的第2列添加按钮
        self.parent.treeWidget.setItemWidget(child_item_On_Off, 1, self.btn_cameraOn_Off)

        # 开启预览 第3行
        child_item_Preview = parent_item.child(2)
        self.btn_Preview = QPushButton("开启预览")
        # 在子节点的第2列添加按钮
        self.parent.treeWidget.setItemWidget(child_item_Preview, 1, self.btn_Preview)

        # 图像采集 第4行
        child_item_imgGet = parent_item.child(3)
        self.btn_imgGet = QPushButton("图像采集")
        # 在子节点的第2列添加按钮
        self.parent.treeWidget.setItemWidget(child_item_imgGet, 1, self.btn_imgGet)

        # 曝光时间 第5行
        child_item_expTime = parent_item.child(4)
        self.lineEdit_expTime = QLineEdit()  # 创建QLineEdit对象
        self.lineEdit_expTime.setText("5")  # 设置QLineEdit的初始值为5
        # 在子节点的第2列添加QLineEdit控件
        self.parent.treeWidget.setItemWidget(child_item_expTime, 1, self.lineEdit_expTime)

        # 相机增益 第6行
        child_item_cmosGain = parent_item.child(5)
        self.lineEdit_cmosGain = QLineEdit()  # 创建QLineEdit对象
        self.lineEdit_cmosGain.setText("0")  # 设置QLineEdit的初始值为0
        # 在子节点的第2列添加QLineEdit控件
        self.parent.treeWidget.setItemWidget(child_item_cmosGain, 1, self.lineEdit_cmosGain)

        # 采集时间 第7行
        child_item_timeAcquire = parent_item.child(6)
        self.lineEdit_timeAcquisition = QLineEdit()  # 创建QLineEdit对象
        self.lineEdit_timeAcquisition.setText("1")  # 设置QLineEdit的初始值为
        # 在子节点的第2列添加QLineEdit控件
        self.parent.treeWidget.setItemWidget(child_item_timeAcquire, 1, self.lineEdit_timeAcquisition)


        # 定时采集 第8行
        child_item_timeAcquisition = parent_item.child(7)
        self.checkBox_timeAcquisition = QCheckBox()  # 创建QCheckBox对象
        self.parent.treeWidget.setItemWidget(child_item_timeAcquisition, 1, self.checkBox_timeAcquisition)


        # 初始化槽函数
        self.btn_cameraScan.clicked.connect(self.btn_camScan)
        self.btn_cameraOn_Off.clicked.connect(self.btn_camOnorOff)
        self.btn_Preview.clicked.connect(self.btn_camPreview)
        self.btn_imgGet.clicked.connect(self.btn_saveImage)
        self.lineEdit_expTime.returnPressed.connect(self.btn_setExposure)
        self.lineEdit_cmosGain.returnPressed.connect(self.btn_setGain)
        self.timer_acquire = QTimer(self)
        self.checkBox_timeAcquisition.stateChanged.connect(self.toggleTimeAcquisition)
        self.timer_acquire.timeout.connect(self.btn_saveImage)

    def show_camera1(self):
        self.work0.start()

    def show_camera(self):
        self.refresh()

    def show_warning(self, title, message):
        QMessageBox.warning(self.parent, title, message)

    def refresh(self):
        try:
            # 检查是否已开始获取图像，如果已开始，则继续执行
            if self.start_flag == 1:
                # 从相机的数据流中获取原始图像
                raw_image = self.cam.data_stream[0].get_image()
                # 如果无法获取图像，打印错误信息并返回
                if raw_image is None:
                    print("获取图像失败.")
                    return
                # 将原始图像转换为NumPy数组
                numpy_image = raw_image.get_numpy_array()
                # 如果无法将图像转换为NumPy数组，直接返回
                if numpy_image is None:
                    return
                self.image = numpy_image.copy()
                # 这里假设相机直接提供了灰度图像，因此我们使用'L'模式创建图像
                img = Image.fromarray(numpy_image, 'L')
                # 将PIL图像转换为OpenCV格式的图像
                frame = np.asarray(img)
                # # 将当前帧图像复制到self.image中，用于后续处理
                # 调整图像的大小，使其适应显示窗口
                frame1 = cv2.resize(frame, (1280, 512))
                frame1 = frame1.copy()
                # 这里我们使用QImage.Format_Grayscale8格式，因为图像是灰度图像
                img = QImage(frame1.data.tobytes(), frame1.shape[1], frame1.shape[0], frame1.shape[1] * 1,
                             QImage.Format_Grayscale8)

                # 将QImage对象设置到界面的livePreview组件上，以显示图像
                self.parent.livePreview.setPixmap(QPixmap.fromImage(img))

        # 如果在try块中的代码抛出了异常，那么这个异常将会在这里被捕获，并打印出来
        except Exception as e:
            print(e)

    def btn_camScan(self):
        try:
            # 初始化设备管理器
            self.device_manager = gx.DeviceManager()
            # 更新设备列表
            self.dev_num, self.dev_info_list = self.device_manager.update_device_list()
            if self.dev_num == 0:
                # 如果未检测到相机，则显示警告对话框
                self.show_warning(u"Warning", u"未检测到相机")
            else:
                self.camera_scan_success = True
                print("相机扫描成功")
        except Exception as e:
            # 出现异常，相机初始化失败，显示警告对话框
            print("出错了" + str(e))
            self.show_warning(u"Warning", u"相机初始化失败")

    def btn_camOnorOff(self):
        print("点击相机开关按钮")
        if self.camera_scan_success:
            if not self.open_camera_flag:
                try:
                    if self.dev_num != 0:
                        # 打开设备
                        self.cam = self.device_manager.open_device_by_sn(self.dev_info_list[0].get("sn"))
                        print("相机打开成功")
                        # 开始采集
                        self.cam.stream_on()
                        # 标志相机初始化成功
                        self.camera_init_success_flag = 1
                        # 标志相机为已打开状态
                        self.open_camera_flag = True
                    self.btn_cameraOn_Off.setText(u'关闭相机')

                except Exception as e:
                    self.show_warning(u"Warning", u"相机打开失败")
            else:
                try:
                    if self.start_flag == 1:
                        self.show_warning(u"Warning", u"请停止预览")
                    else:
                        # 关闭相机设备，停止采集
                        self.btn_cameraOn_Off.setText(u'打开相机')
                        self.cam.stream_off()
                        self.cam.close_device()
                        # 标志相机为已关闭状态
                        self.open_camera_flag = False
                except Exception as e:
                    print(e)
        else:
            self.show_warning(u"Warning", u"请先扫描相机")

    def btn_camPreview(self):
        print("点击预览按钮")
        if self.open_camera_flag:
            if self.timer.isActive() == False:
                # 如果定时器没有启动，说明当前处于停止预览状态，执行开始预览操作
                self.btn_Preview.setText(u'停止预览')
                self.start_flag = 1
                self.timer.start(int(1000 / self.fps))
                print("正在预览")
            else:
                # 定时器已经启动，说明当前处于预览状态，执行停止预览操作
                self.btn_Preview.setText(u'开始预览')
                self.start_flag = 0
                self.timer.stop()
                # 清空显示区域
                self.parent.livePreview.clear()
        else:
            self.show_warning(u"Warning", u"请先打开相机")

    def btn_setExposure(self):
        print("点击设置曝光按钮")
        try:
            if self.open_camera_flag:
                # 如果相机初始化成功，设置相机的曝光时间为 spinBox_expTime 组件的值
                self.cam.ExposureTime.set(int(self.lineEdit_expTime.text()))
            else:
                self.show_warning(u"Warning", u"请先打开相机")
        except:
            pass


    def btn_setGain(self):
        print("点击设置增益按钮")
        try:
            if self.open_camera_flag:
                # 如果相机初始化成功，设置相机的增益为 spinBox_cmosGain 组件的值
                self.cam.Gain.set(int(self.lineEdit_cmosGain.text()))
            else:
                self.show_warning(u"Warning", u"请先打开相机")
        except:
            pass

    def btn_saveImage(self):
        print("点击保存图像按钮")
        if self.open_camera_flag:
            try:
                # Get current date and time
                now = datetime.now()

                # Create a directory named with current date under "image" directory
                dir_name = os.path.join("image", now.strftime("%Y%m%d"))
                os.makedirs(dir_name, exist_ok=True)

                # Set image file name as current time
                image_name = now.strftime("%H-%M-%S") + ".bmp"

                # Get image from camera
                raw_image = self.cam.data_stream[0].get_image()
                if raw_image is None:
                    print("Getting image failed.")
                    return
                numpy_image = raw_image.get_numpy_array()
                if numpy_image is None:
                    return

                # Convert numpy array to image
                img = Image.fromarray(numpy_image, 'L')

                # Save the image to the directory
                image_path = os.path.join(dir_name, image_name)
                img.save(image_path)

            except Exception as e:
                print(e)
        else:
            self.show_warning(u"Warning", u"请先打开相机")

    def toggleTimeAcquisition(self, state):
        print("勾选发生变化")
        if self.start_flag == 1:
            print("定时采集")
            if not state == self.checkBox_timeAcquisition.isChecked():
                # 获取spinBox的值
                interval = (int(self.lineEdit_timeAcquisition.text())) * 1000  # 秒级
                print(interval)
                self.timer_acquire.start(interval)  # 启动或重置定时器
            else:
                self.timer_acquire.stop()  # 停止定时器



