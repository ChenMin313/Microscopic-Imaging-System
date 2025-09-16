from PyQt5.QtWidgets import *  # 导入PyQt5中的QtWidgets模块，用于创建GUI应用程序的组件
from PyQt5.QtCore import QTimer, QThread, pyqtSignal  # 导入PyQt5中的QtCore模块，用于处理定时器、线程和信号
from PyQt5.QtCore import *  # 再次导入PyQt5中的QtCore模块
from PyQt5.QtGui import QPalette, QBrush, QPixmap  # 导入PyQt5中的QtGui模块，用于处理GUI的外观
from PyQt5.QtGui import *  # 再次导入PyQt5中的QtGui模块
import cv2  # 导入OpenCV库，用于图像处理和计算机视觉任务
import numpy as np  # 导入NumPy库，用于高性能数值计算
import threading
from cameraControl import CameraController
import matlab.engine
from numpy import fliplr
from skimage.registration import phase_cross_correlation
import skimage as ski
import skimage.transform as ski_transform
from image import LowFrequencyFilter
from numpy.fft import fft2, fftshift, ifft2, ifftshift
import tifffile as tiff
#import pandas as pd
from PIL import Image
import pickle
from scipy.io import savemat



class ImageProcessing:
    def __init__(self, parent):
        self.parent = parent
        self.cameraController = CameraController(self.parent)
        self.defocus = 1
        self.img_minus = None
        self.img_plus = None
        # 启动 MATLAB 引擎
        self.eng = matlab.engine.start_matlab()

        # 从文件加载仿射变换矩阵
        # self.eng.load_transform = self.eng.load('transform.mat')
        # self.loaded_transform_xy = self.load_transforms('tform_xy.pkl')

        self.transform_mat = None

        # 第二次裁剪的黑边设定
        self.left_black_border_width = 100
        self.top_black_border_width = 20
        self.right_black_border_width = 30
        self.bottom_black_border_width = 60

        # 图像处理模块的节点
        parent_item = self.parent.treeWidget.topLevelItem(2)

        # 当前图像清晰度 第1行
        child_item_imgclarity = parent_item.child(0)
        self.label_imgclarity = QLabel("未识别到图像")
        self.parent.treeWidget.setItemWidget(child_item_imgclarity, 1, self.label_imgclarity)

        # 更新配准 第2行
        child_item_updateRegistrationMatrix = parent_item.child(1)
        self.btn_updateRegistrationMatrix = QPushButton("更新配准")
        self.parent.treeWidget.setItemWidget(child_item_updateRegistrationMatrix, 1, self.btn_updateRegistrationMatrix)


        # 图像配准 第3行
        child_item_imageregistration = parent_item.child(2)
        self.btn_imageRegistration = QPushButton("图像配准")
        self.parent.treeWidget.setItemWidget(child_item_imageregistration, 1, self.btn_imageRegistration)

        # TIE参数（离焦距离） 第4行 并将其初始化为1
        child_item_defocus = parent_item.child(3)
        self.lineEdit_defocus = QLineEdit()
        self.lineEdit_defocus.setText("1")
        self.parent.treeWidget.setItemWidget(child_item_defocus, 1, self.lineEdit_defocus)

        # 相位恢复 第5行
        child_item_phaseretrieval = parent_item.child(4)
        self.btn_phaseretrieval = QPushButton("相位恢复")
        self.parent.treeWidget.setItemWidget(child_item_phaseretrieval, 1, self.btn_phaseretrieval)


        # 初始化槽函数
        self.btn_imageRegistration.clicked.connect(self.imageRegistration)
        self.btn_updateRegistrationMatrix.clicked.connect(self.updateRegistrationMatrix)
        self.lineEdit_defocus.returnPressed.connect(self.setDefocus)
        self.btn_phaseretrieval.clicked.connect(self.phaseretrieval)

        # 创建一个子线程，启动时执行call_function_periodically函数
        self.thread = threading.Thread(target=self.calculate_imgclarity)
        self.thread.daemon = True
        self.thread.start()  # 开始线程

    def Laplacian_variance(self, img):
        img = img.astype(float)
        # 使用简化的拉普拉斯算子核
        kernel = np.array([
            [0, -1, 0],
            [-1, 4, -1],
            [0, -1, 0]
        ], dtype=np.float32)
        # 计算整个图像的平均灰度值μ
        mu = np.mean(img)
        Y = cv2.filter2D(img, -1, kernel)
        Y = Y ** 2
        # Y = np.abs(Y)
        # 计算整个图像的灰度方差C
        C = np.var(img)
        # 计算Q(x, y)和累加F
        Q = (img - mu) ** 2
        F = np.sum(Y * (Q / C))
        return F

    def calculate_imgclarity(self):
        try:
            # 设置定时器，每1秒后执行calculate_imgclarity函数
            threading.Timer(1, self.calculate_imgclarity).start()
            if self.cameraController.start_flag == 1:
                image_clarity = self.cameraController.image
                left_half_img = image_clarity[:, :image_clarity.shape[1] // 2]
                self.label_imgclarity.setText(str(int(self.Laplacian_variance(left_half_img))))
        except Exception as e:
            print("出现错误:", e)


    def acquire_img(self):
        if self.cameraController.start_flag == 1:
            image = self.cameraController.image.copy()
            img = image.astype(float)  # 将数组元素的数据类型转换为浮点数
            img = img / 256  # 将图像数据归一化到0-1之间
            img1 = img[:, 0:1280]  # 将图像分割为左半部分
            img2 = img[:, 1280:2560]  # 将图像分割为右半部分
            img2 = fliplr(img2)  # 将右半部分翻转，fliplr是NumPy中用于数组左右翻转的函数
            return img1, img2

    # 离焦和过焦图像的亮度匹配
    def energy_match(self, i_minus, i_plus):
        # 计算两个输入图像的平均值
        v_minus, v_plus = np.mean(i_minus), np.mean(i_plus)
        # 调整亮度以匹配能量 使i_plus的平均亮度与i_minus相匹配
        return i_minus, i_plus * v_minus / v_plus

    # 更新图像配准矩阵
    def updateRegistrationMatrix(self):
        try:
            # # 获取图像
            (img_plus, img_minus) = self.acquire_img()
            # 亮度匹配
            (i_minus, i_plus) = self.energy_match(img_minus, img_plus)
            print("亮度匹配完成")
            r_radia = [0.5, 0.2]
            r_radia = np.array(r_radia)
            n_iter = [50, 50]
            n_iter = np.array(n_iter)
            i_plus_contiguous = np.ascontiguousarray(i_plus)
            i_minus_contiguous = np.ascontiguousarray(i_minus)
            # 调用 MATLAB 函数  参数1为待校准图像，参数2为参考图像，输入校准矩阵
            transform_mat = self.eng.ImgRegi_v2(i_minus_contiguous, i_plus_contiguous, r_radia, n_iter)
            # 保存矩阵到文件
            np.save('transform_matrix.npy', transform_mat)
            print("更新图像配准矩阵成功")
        except Exception as e:
            print("出现错误:", e)


    # 图像配准代码
    def imageRegistration(self):
        try:
            # # 获取图像
            (img_plus, img_minus) = self.acquire_img()
            # 亮度匹配
            (i_minus, i_plus) = self.energy_match(img_minus, img_plus)
            print("亮度匹配完成")

            i_minus_contiguous = np.ascontiguousarray(i_minus)

            # 调用 MATLAB 函数  参数1为待校准图像，参数2为参考图像，输入校准矩阵
            # transform_mat = self.eng.ImgRegi_v2(i_minus_contiguous, i_plus_contiguous, r_radia, n_iter)
            # 从文件读取矩阵
            loaded_transform_mat = np.load('transform_matrix.npy')
            tranform = self.eng.affine2d(loaded_transform_mat)
            i_minus = np.array(self.eng.imwarp(i_minus_contiguous, tranform))
            print("旋转校正完成")
            # 关闭 MATLAB 引擎
            i_minus = self.cropping_Image(i_minus, i_plus)
            print("剪切完成")
            (shift_x, shift_y) = phase_cross_correlation(i_plus, i_minus, return_error=False, upsample_factor=10)
            tform_xy = ski.transform.AffineTransform(translation=(shift_y, shift_x))
            i_minus = ski_transform.warp(i_minus, tform_xy.inverse)
            print("平移校正完成")

            i_minus = i_minus[self.top_black_border_width:(img_minus.shape[0] - self.bottom_black_border_width),
                        self.left_black_border_width:(img_minus.shape[1] - self.right_black_border_width)]

            # 应用相同的裁剪于img1
            i_plus = i_plus[self.top_black_border_width:(img_plus.shape[0] - self.bottom_black_border_width),
                       self.left_black_border_width:(img_plus.shape[1] - self.right_black_border_width)]

            self.img_minus = i_minus
            self.img_plus = i_plus

            cv2.imwrite('img_plus.bmp', (i_plus * 255).astype(np.uint8))
            cv2.imwrite('img_minus.bmp', (i_minus * 255).astype(np.uint8))
            # 在两个label控件上显示校正裁剪后的过焦与欠焦图像
            self.image_display(i_plus, self.parent.correct_plus)
            self.image_display(i_minus, self.parent.correct_minus)

        except Exception as e:
            print("出现错误:", e)

    def cropping_Image(self, img_minus, img_plus):
        # 获取 img_plus 的尺寸
        height_plus, width_plus = img_plus.shape[:2]

        # 获取 img_minus 的尺寸
        height_minus, width_minus = img_minus.shape[:2]

        # 确定裁剪的尺寸
        crop_height = min(height_plus, height_minus)
        crop_width = min(width_plus, width_minus)

        # 计算 img_minus 的中心点
        center_y, center_x = height_minus // 2, width_minus // 2

        # 计算裁剪区域的起始和结束点
        start_y = max(0, center_y - crop_height // 2)
        end_y = start_y + crop_height
        start_x = max(0, center_x - crop_width // 2)
        end_x = start_x + crop_width

        # 如果边界超出 img_minus 的尺寸，重新调整起始点
        if end_y > height_minus:
            start_y -= end_y - height_minus
            end_y = height_minus
        if end_x > width_minus:
            start_x -= end_x - width_minus
            end_x = width_minus
        # 裁剪 img_minus
        img_minus_cropped = img_minus[start_y:end_y, start_x:end_x]
        return img_minus_cropped


    def setDefocus(self):
        self.defocus = int(self.lineEdit_defocus.text())
        print(self.defocus)

    def ft2(self, img, axes=(-2, -1)):
        return fftshift(fft2(ifftshift(img, axes=axes), axes=axes), axes=axes)

    def ift2(self, img, axes=(-2, -1)):
        return fftshift(ifft2(ifftshift(img, axes=axes), axes=axes), axes=axes)

    def tie_solve_differential(self, intensity, differential, wavelength, pixel_size, epsilon):
        k = 2 * np.pi / wavelength
        p_n = intensity.shape
        fx = 2 * np.pi * np.linspace(-1 / pixel_size / 2, 1 / pixel_size / 2, p_n[-1])
        fy = 2 * np.pi * np.linspace(-1 / pixel_size / 2, 1 / pixel_size / 2, p_n[0])
        [fx_mat, fy_mat] = np.meshgrid(fx, fy)

        # TIE solution
        derivative = k * differential
        fmat_square = 1 / (fx_mat ** 2 + fy_mat ** 2 + epsilon)
        temp1 = self.ft2(derivative) * fmat_square
        temp_x = self.ift2(temp1 * fx_mat) / intensity
        temp_x = self.ft2(temp_x) * fx_mat
        temp_y = self.ift2(temp1 * fy_mat) / intensity
        temp_y = self.ft2(temp_y) * fy_mat
        return self.ift2((temp_x + temp_y) * fmat_square).real

    def phaseretrieval(self):
        try:
            # 计算在焦
            focus = self.img_plus / 2 + self.img_minus / 2  # 计算在焦图像
            # 计算微分
            diff = (self.img_plus - self.img_minus) / (2 * self.defocus * 1e-3)
            diff = LowFrequencyFilter.interest_filtering(diff, 10)
            phase = self.tie_solve_differential(focus, diff, wavelength=632.8e-9, pixel_size=48e-7, epsilon=3e7)
            cv2.imwrite('focus.bmp', (focus * 255).astype(np.uint8))
            cv2.imwrite('phase.bmp', (phase * 255).astype(np.uint8))
            tiff.imwrite('phase.tiff ', phase)
            # 将phase图像保存为CSV文件
            df = pd.DataFrame(phase)
            # 保存 DataFrame 到 CSV 文件
            df.to_csv('phase.csv', index=False)

            self.image_display(focus, self.parent.label_focus)
            self.image_display(phase, self.parent.label_phase)
        except Exception as e:
            print("出现错误:", e)

    def image_display(self, img, label):
        # 归一化图像
        frame = cv2.normalize(img, None, alpha=0.0, beta=255.0, norm_type=cv2.NORM_MINMAX)
        # 将浮点数数组转换为8位整数数组
        frame = frame.astype(np.uint8)

        # 将OpenCV图像转换为PIL图像
        pil_image = Image.fromarray(frame)

        # 按比例缩小图像
        target_size = (640, 512)
        pil_image.thumbnail(target_size, Image.Resampling.LANCZOS)

        # 将PIL图像转换回OpenCV图像
        frame = np.array(pil_image)

        # frame = cv2.resize(frame, (512, 256))
        # 创建 QImage 对象
        qimg = QImage(frame.data, frame.shape[1], frame.shape[0], frame.strides[0], QImage.Format_Grayscale8)
        # 创建 QPixmap 对象
        pixmap = QPixmap(qimg)
        # 在 QLabel 控件上显示图像
        label.setPixmap(pixmap)

    def save_transforms(self, transform, filename):
        # 这里是保存transform的代码
        with open(filename, 'wb') as f:
            pickle.dump(transform, f)

    def load_transforms(self,filename):
        with open(filename, 'rb') as f:
            transform = pickle.load(f)
        return transform


