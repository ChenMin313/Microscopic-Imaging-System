import cv2
import numpy as np


isShow = 1  # 是否显示中间结果

image = cv2.imread(r"D:\feiaicell\1.png")
b, g, r = cv2.split(image)



def show_image(title, img):
    """
    显示图像并设置窗口标题
    @param title: 窗口标题
    @param img: 要显示的图像
    """
    cv2.namedWindow(title, cv2.WINDOW_NORMAL)
    cv2.imshow(title, img)
    cv2.waitKey(0)




def fillHole(im_in):
    """
    填充二值图像中的孔洞
    @param im_in: 输入的二值图像
    @return: 填充孔洞后的二值图像
    """
    th, im_th = cv2.threshold(im_in, 55, 255, cv2.THRESH_BINARY)
    if isShow:
        show_image("Binarized Image", im_th)  # 显示二值化后的图像
    im_floodfill = im_th.copy()
    h, w = im_th.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(im_floodfill, mask, (0, 0), 255)
    im_floodfill_inv = cv2.bitwise_not(im_floodfill)
    im_out = im_th | im_floodfill_inv
    return im_out



def baweraopen(image, size):
    """
    去除二值化图像上的小区域
    :param image: 二值化图像
    :param size: 区域尺寸
    :return: 输出结果
    """
    output = image.copy()
    nlabels, labels, stats, centroids = cv2.connectedComponentsWithStats(image)
    for i in range(1, nlabels - 1):
        regions_size = stats[i, 4]
        if regions_size < size:
            x0 = stats[i, 0]
            y0 = stats[i, 1]
            x1 = stats[i, 0] + stats[i, 2]
            y1 = stats[i, 1] + stats[i, 3]
            for row in range(y0, y1):
                for col in range(x0, x1):
                    if labels[row, col] == i:
                        output[row, col] = 0
    if isShow:
        show_image("baweraopen", output)
    return output



def CannyDet(gray_img):
    """
    Canny边缘检测
    @param gray_img: 灰度图
    @return: 边缘检测结果
    """
    blurred = cv2.GaussianBlur(gray_img, (9, 9), 0)
    if isShow:
        show_image("blurred", blurred)

    edges = cv2.Canny(blurred, threshold1=0, threshold2=53)
    if isShow:
        show_image("cannyEdges", edges)
    out = fillHole(edges)
    if isShow:
        show_image("fillHole", out)
    return out


def useHsv(img):
    """
    使用HSV颜色空间识别淡紫色区域
    @param img: 图像
    @return:处理后的图像
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    minRed = np.array([26, 27, 31])
    maxRed = np.array([179, 143, 255])
    result = cv2.inRange(hsv, minRed, maxRed)
    if isShow:
        show_image("hsv", result)
    return result



def DrawContours(binary_image, gray_image):
    """
    绘制矩形框
    @param binary_image: 二值化图像
    @param gray_image: 灰度图像
    """
    # 将灰度图像转换为三通道图像
    gray_image_colored = cv2.cvtColor(gray_image, cv2.COLOR_GRAY2BGR)

    # 求轮廓
    contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 遍历每个轮廓
    for contour in contours:
        # 计算轮廓的最小外接矩形
        area = cv2.contourArea(contour)
        if area < 30:
            continue
        rect = cv2.minAreaRect(contour)
        x, y, w, h = cv2.boundingRect(contour)
        # 获取最小外接矩形的中心坐标、尺寸和角度
        center, size, angle = rect
        # 判断轮廓是正方形还是长方形
        aspect_ratio = size[0] / (size[1] + 0.0001)
        if abs(aspect_ratio - 1) < 0.6:
            color = (0, 128, 255)
        elif area > 100:
            color = (255, 128, 0)
        else:
            color = (255, 255, 255)
        # 在灰度图像上绘制矩形框
        cv2.rectangle(gray_image_colored, (x, y), (x + w, y + h), color, 2)

    return gray_image_colored


if __name__ == '__main__':
    edges = CannyDet(r)
    hsv = useHsv(image)

    ret = cv2.bitwise_or(edges, hsv)
    out = baweraopen(ret, 150)
    show_image("out", out)

    # 在灰度图像上绘制矩形框
    result_image = DrawContours(out, r)
    show_image("Image with Contours", result_image)
