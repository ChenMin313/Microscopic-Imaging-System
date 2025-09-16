import cv2
import numpy as np
import matplotlib.pyplot as plt

# 设置 Matplotlib 显示中文
plt.rcParams['font.sans-serif'] = ['SimHei']  # 适用于 Windows
plt.rcParams['axes.unicode_minus'] = False   # 解决负号显示问题

# 读取图像文件列表
image_files = [
    "A549/549-1.png",
    "A549/549-2.png",
    "A549/549-3.png",
    "A549/549-4.png",
    "A549/549-5.png"
]

def process_and_detect_cells(image_path, min_area=50, min_box_area=1000):
    """ 处理图像并检测细胞，使用矩形框标记（去除小矩形框） """
    # 读取图像
    image = cv2.imread(image_path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # 直方图均衡化增强对比度
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    clahe_gray = clahe.apply(gray)  # 直方图均衡化后的图像

    # 进行高斯模糊去噪
    blurred = cv2.GaussianBlur(clahe_gray, (5, 5), 0)

    # Otsu 阈值分割
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # 形态学操作（闭运算填充，开运算去噪）
    kernel = np.ones((3, 3), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)

    # 预处理过程的可视化显示
    fig, axes = plt.subplots(1, 4, figsize=(20, 5))
    images = [gray, clahe_gray, blurred, binary]
    titles = ["1. 灰度图", "2. 直方图均衡化", "3. 高斯模糊去噪", "4. Otsu 阈值二值化"]

    for i in range(4):
        axes[i].imshow(images[i], cmap='gray')
        axes[i].set_title(titles[i])  # 添加标题
        axes[i].axis("off")

    plt.show()  # 显示预处理步骤

    # 查找轮廓
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 在原图上绘制矩形框
    result = image.copy()

    for contour in contours:
        # 计算轮廓面积
        area = cv2.contourArea(contour)
        if area < min_area:  # 过滤掉过小的噪点
            continue

        # 计算最小外接矩形
        x, y, w, h = cv2.boundingRect(contour)

        # 计算矩形面积
        box_area = w * h
        if box_area < min_box_area:  # 过滤掉太小的矩形框
            continue

        # 画矩形框（绿色）
        cv2.rectangle(result, (x, y), (x + w, y + h), (0, 255, 0), 2)

    return result


# 逐张显示处理后的图像
for img_file in image_files:
    result_img = process_and_detect_cells(img_file, min_area=100, min_box_area=1000)

    # 显示最终标注细胞的结果
    plt.figure(figsize=(6, 6))
    plt.imshow(cv2.cvtColor(result_img, cv2.COLOR_BGR2RGB))
    plt.axis("off")
    plt.title("最终细胞标注结果")
    plt.show()
