%% 读取图片
cameraman         = imread("cameraman.tif");
cameraman_rotated = imrotate(cameraman, 3);  % 旋转图片
cameraman_rotated = imresize(cameraman_rotated,[256, 256]);

%%图像校正
% 图像校正分两个阶段，第一阶段粗略匹配，第二阶段精细匹配
% 设置每步步长在一二阶段分别为 （0.5默认步长， 0.2默认步长）
r_radia = [0.5, 0.2]; 
% 设置每个阶段进行 50次 / 50次 校准
n_iter  = [50,  50];
% ImgRegi_v2参数1为待校准图像，参数2为参考图像，输入校准矩阵
transform_mat = ImgRegi_v2(cameraman_rotated, cameraman, r_radia, n_iter);
tranform      = affine2d(transform_mat);  % 根据校准矩阵生成校准对象
corrected     = imwarp(cameraman_rotated, tranform);  % 图像校准

% 结果显示
figure();
subplot(131);
imshow(cameraman, []);
subplot(132);
imshow(cameraman_rotated, []);
subplot(133);
imshow(corrected(142-128+1:142+128, 142-128+1:142+128), []);