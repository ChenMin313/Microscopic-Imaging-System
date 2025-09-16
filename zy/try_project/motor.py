import serial
import serial.tools.list_ports
import threading
import time
from PyQt5.QtWidgets import QMainWindow, QMessageBox
from PyQt5.QtCore import QCoreApplication
from PyQt5.QtWidgets import QApplication, QMainWindow, QTreeWidget, QTreeWidgetItem, QPushButton, QComboBox, QLineEdit

class MotorController:
    def __init__(self, parent):
        self.parent = parent
        self.ser = None  # 串口实例
        self.isSerialOpen = False  # 串口状态标志位

        self.dianjimax = 28400
        self.dianjimin = 0
        # 将全局变量转换为类的属性
        self.dianjiweizhiX_old = 19200  # 电机X老位置
        self.dianjiweizhiX_now = 0  # 电机X新位置

        self.dianjiweizhiY_old = 19200  # 电机Y老位置
        self.dianjiweizhiY_now = 0  # 电机Y新位置

        self.dianjiweizhiZ_old = 19200  # 电机Z老位置
        self.dianjiweizhiZ_now = 0  # 电机Z新位置

        # 相机控制模块的节点
        parent_item = self.parent.treeWidget.topLevelItem(1)

        # 串口号 第1行
        child_item_seialport = parent_item.child(0)
        # 添加复选框按钮
        self.comboBox_serial = QComboBox()
        self.parent.treeWidget.setItemWidget(child_item_seialport, 1, self.comboBox_serial)


        # 串口扫描 第2行
        child_item_scan = parent_item.child(1)
        # 添加扫描串口按钮
        self.btn_serialScan = QPushButton("扫描串口")
        self.parent.treeWidget.setItemWidget(child_item_scan, 1, self.btn_serialScan)

        # 开关串口 第3行
        child_item_serialOn_Off = parent_item.child(2)
        # 添加开关串口按钮
        self.btn_serialOn_Off = QPushButton("打开串口")
        self.parent.treeWidget.setItemWidget(child_item_serialOn_Off, 1, self.btn_serialOn_Off)

        # 电机 第4行
        child_item_motor = parent_item.child(3)
        # 添加复选框按钮
        self.comboBox_motorInit = QComboBox()
        self.comboBox_motorInit.addItem("MotorX")
        self.comboBox_motorInit.addItem("MotorY")
        self.comboBox_motorInit.addItem("MotorZ")
        self.parent.treeWidget.setItemWidget(child_item_motor, 1, self.comboBox_motorInit)

        # 电机初始化 第5行
        child_item_motorInit = parent_item.child(4)
        # 添加电机初始化按钮
        self.btn_motorInit = QPushButton("电机使能")
        self.parent.treeWidget.setItemWidget(child_item_motorInit, 1, self.btn_motorInit)

        # 关闭电机 第6行
        child_item_autoFocus = parent_item.child(5)
        # 添加自动对焦按钮
        self.btn_autoFocus = QPushButton("关闭电机")
        self.parent.treeWidget.setItemWidget(child_item_autoFocus, 1, self.btn_autoFocus)

        # 电机X位置 第7行
        child_item_motor_x = parent_item.child(6)
        self.lineEdit_motor_x = QLineEdit()  # 创建QLineEdit对象
        self.lineEdit_motor_x.setText(str(self.dianjiweizhiX_old))  # 设置QLineEdit的初始值为1000
        # 在子节点的第2列添加QLineEdit控件
        self.parent.treeWidget.setItemWidget(child_item_motor_x, 1, self.lineEdit_motor_x)

        # 电机Y位置 第8行
        child_item_motor_y = parent_item.child(7)
        self.lineEdit_motor_y = QLineEdit()  # 创建QLineEdit对象
        self.lineEdit_motor_y.setText(str(self.dianjiweizhiY_old))  # 设置QLineEdit的初始值为1000
        # 在子节点的第2列添加QLineEdit控件
        self.parent.treeWidget.setItemWidget(child_item_motor_y, 1, self.lineEdit_motor_y)

        # 电机Z位置 第9行
        child_item_motor_z = parent_item.child(8)
        self.lineEdit_motor_z = QLineEdit()  # 创建QLineEdit对象
        self.lineEdit_motor_z.setText(str(self.dianjiweizhiZ_old))  # 设置QLineEdit的初始值为1000
        # 在子节点的第2列添加QLineEdit控件
        self.parent.treeWidget.setItemWidget(child_item_motor_z, 1, self.lineEdit_motor_z)


        self.btn_serialScan.clicked.connect(self.serialScan)
        self.btn_serialOn_Off.clicked.connect(self.serialControl)
        self.btn_motorInit.clicked.connect(self.dianjiInit)
        self.btn_autoFocus.clicked.connect(self.autoFocus)
        self.lineEdit_motor_x.returnPressed.connect(self.dianjiX)
        self.lineEdit_motor_y.returnPressed.connect(self.dianjiY)
        self.lineEdit_motor_z.returnPressed.connect(self.dianjiZ)

        self.serialScan()

    def scan_ports(self):
        """扫描并返回所有可用的串口列表"""
        ports = serial.tools.list_ports.comports()
        available_ports = [port.device for port in ports]
        return available_ports

    def cleanUp(self):
        """关闭串口并停止线程"""
        if self.isSerialOpen:
            try:
                self.serial_thread_running = False
                if self.serial_thread is not None:
                    self.serial_thread.join()  # 等待线程结束
                self.ser.close()
                print("串口已关闭")
            except Exception as e:
                print(f"关闭串口时出现错误: {e}")
        QCoreApplication.quit()  # 安全退出应用程序

    def read_serial(self):
        while self.serial_thread_running:
            if self.ser.in_waiting:
                data = self.ser.readline().decode('utf-8').strip()
                print(f"Received data: {data}")
            time.sleep(0.1)  # sleep for a short time to reduce CPU usage

    # 以下是按钮点击事件的处理函数
    def serialScan(self):
        print("点击串口扫描按钮")
        """扫描可用串口并添加到comboBox中"""
        self.comboBox_serial.clear()  # 清除当前comboBox中的所有项
        ports = self.scan_ports()
        for port in ports:
            self.comboBox_serial.addItem(port)  # 为每个可用串口添加一个项到comboBox

    def serialControl(self):
        print("点击串口开关按钮")
        """打开或关闭串口，并更新按钮文本"""
        if self.isSerialOpen:
            try:
                self.serial_thread_running = False
                if self.serial_thread is not None:
                    self.serial_thread.join()  # wait for the thread to finish
                self.ser.close()
                self.isSerialOpen = False
                self.btn_serialOn_Off.setText("打开串口")
                print("串口已关闭")
            except Exception as e:
                QMessageBox.critical(self.parent, "错误", f"关闭串口失败: {e}")
        else:
            try:
                selectedPort = self.comboBox_serial.currentText()
                self.ser = serial.Serial(selectedPort, baudrate=115200, bytesize=8, parity='N', stopbits=1, timeout=1)
                self.isSerialOpen = True
                self.btn_serialOn_Off.setText("关闭串口")
                print(f"串口{selectedPort}已打开")
                # # Start the serial thread
                self.serial_thread_running = True
                self.serial_thread = threading.Thread(target=self.read_serial)
                self.serial_thread.daemon = True
                self.serial_thread.start()
            except Exception as e:
                QMessageBox.critical(self.parent, "错误", f"打开串口失败: {e}")
                self.isSerialOpen = False  # 确保标志位反映当前状态

    def dianjiInit(self):
        try:
            print("点击电机使能按钮")
            if self.isSerialOpen:
                # 获取cmb_Motorname的当前选中文本
                motor_name = self.comboBox_motorInit.currentText()

                # 根据选中的电机名称执行相应的操作
                if motor_name == 'MotorX':
                    self.ser.write("WJXEN\r\n".encode())
                    time.sleep(0.1)
                    self.lineEdit_motor_x.setText("19200")
                    self.dianjiweizhiX_old =19200
                    # 这里可以添加针对MotorX的初始化代码
                    print("初始化MotorX")
                elif motor_name == 'MotorY':
                    self.ser.write("WJYEN\r\n".encode())
                    time.sleep(0.1)
                    self.lineEdit_motor_y.setText("19200")
                    self.dianjiweizhiY_old = 19200
                    # 这里可以添加针对MotorY的初始化代码
                    print("初始化MotorY")
                elif motor_name == 'MotorZ':
                    self.ser.write("WJXEN\r\n".encode())
                    time.sleep(0.1)
                    self.lineEdit_motor_z.setText("19200")
                    self.dianjiweizhiZ_old = 19200
                    # 这里可以添加针对MotorZ的初始化代码
                    print("初始化MotorZ")
            else:
                QMessageBox.critical(self.parent, "错误", f"串口未打开无法初始化电机")

        except Exception as e:
            print("出现错误:", e)
    def autoFocus(self):
        try:
            print("点击电机关闭按钮")
            if self.isSerialOpen:
            # 获取cmb_Motorname的当前选中文本
                motor_name = self.comboBox_motorInit.currentText()

            # 根据选中的电机名称执行相应的操作
                if motor_name == 'MotorX':
                    self.ser.write("WJXDN\r\n".encode())
                    time.sleep(0.1)
                # 这里可以添加针对MotorX的初始化代码
                    print("关闭电机MotorX")
                elif motor_name == 'MotorY':
                    self.ser.write("WJYDN\r\n".encode())
                    time.sleep(0.1)
                # 这里可以添加针对MotorY的初始化代码
                    print("关闭电机MotorY")
                elif motor_name == 'MotorZ':
                    self.ser.write("WJXDN\r\n".encode())
                    time.sleep(0.1)
                # 这里可以添加针对MotorZ的初始化代码
                    print("关闭电机MotorZ")
            else:
                QMessageBox.critical(self.parent, "错误", f"串口未打开无电机")

        except Exception as e:
            print("出现错误:", e)

    def dianjiX(self):
        if self.isSerialOpen:
            motor_x_value = int(self.lineEdit_motor_x.text())
            if self.dianjimin <= motor_x_value <= self.dianjimax:
                # print("电机X移动")
                # self.dianjiweizhiX_now = motor_x_value
                # print(f"电机X现在的位置：{self.dianjiweizhiX_now}")  # 打印当前值以验证
                # dianjiX_Move = self.dianjiweizhiX_now - self.dianjiweizhiX_old
                # self.dianjiweizhiX_old = self.dianjiweizhiX_now
                # print(f"电机X移动距离：{dianjiX_Move}")  # 打印当前值以验证
                # # 将dianjiX_Move转换为字符串，并编码为bytes，然后通过串口发送
                move_str = "WJX:"+format(motor_x_value)+"\r\n"
                self.ser.write(move_str.encode())
                print(f"已向串口发送：{move_str}")  # 打印发送的字符串以验证
            else:
                QMessageBox.warning(self.parent, u"Warning", u"X轴输入错误")
        else:
            QMessageBox.warning(self.parent, u"Warning", u"串口未打开")

    def dianjiY(self):
        if self.isSerialOpen:
            motor_y_value = int(self.lineEdit_motor_y.text())
            if self.dianjimin <= motor_y_value <= 28400:
                # print("电机Y移动")
                # self.dianjiweizhiY_now = motor_y_value
                # print(f"电机Y现在的位置：{self.dianjiweizhiY_now}")  # 打印当前值以验证
                # dianjiY_Move = self.dianjiweizhiY_now - self.dianjiweizhiY_old
                # self.dianjiweizhiY_old = self.dianjiweizhiY_now
                # print(f"电机Y移动距离：{dianjiY_Move}")  # 打印当前值以验证
                # # 将dianjiY_Move转换为字符串，并编码为bytes，然后通过串口发送
                move_str = "WJY:"+format(motor_y_value)+"\r\n"
                self.ser.write(move_str.encode())
                print(f"已向串口发送：{move_str}")  # 打印发送的字符串以验证
            else:
                QMessageBox.warning(self.parent, u"Warning", u"Y轴输入错误")
        else:
            QMessageBox.warning(self.parent, u"Warning", u"串口未打开")


    def dianjiZ(self):
        if self.isSerialOpen:
            motor_z_value = int(self.lineEdit_motor_z.text())
            # if self.dianjimin <= motor_z_value <= self.dianjimax:
            if 0 <= motor_z_value <= 40000:
                # print("电机Z移动")
                # self.dianjiweizhiZ_now = motor_z_value
                # print(f"电机Z现在的位置：{self.dianjiweizhiZ_now}")  # 打印当前值以验证
                # dianjiZ_Move = self.dianjiweizhiZ_now - self.dianjiweizhiZ_old
                # self.dianjiweizhiZ_old = self.dianjiweizhiZ_now
                # print(f"电机Z移动距离：{dianjiZ_Move}")  # 打印当前值以验证
                # # 将dianjiZ_Move转换为字符串，并编码为bytes，然后通过串口发送
                move_str = "WJX:" +format(motor_z_value)+"\r\n"
                self.ser.write(move_str.encode())
                print(f"已向串口发送：{move_str}")  # 打印发送的字符串以验证
            else:
                QMessageBox.warning(self.parent, u"Warning", u"Z轴输入错误")
        else:
            QMessageBox.warning(self.parent, u"Warning", u"串口未打开")