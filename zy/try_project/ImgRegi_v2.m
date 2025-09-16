function [t] = ImgRegi_v2(I_l, I_r, r_radia, n_iter)
%IMGREGI_V2 此处显示有关此函数的摘要
    %设置初始参数
    [optimizer,metric] = imregconfig('multimodal');
    optimizer.InitialRadius = optimizer.InitialRadius .* r_radia(1);
    optimizer.MaximumIterations = n_iter(1);

    %一阶段校准
    tform_1 = imregtform(I_l,I_r,'similarity',optimizer, metric); 
    disp("    state 1 end");
    
    %设置精细参数，进行二阶段校准
    optimizer.InitialRadius = optimizer.InitialRadius .* r_radia(2);
    optimizer.MaximumIterations = n_iter(2);
    tform_2 = imregtform(I_l,I_r,'similarity',optimizer, metric,...
        'InitialTransformation',tform_1);
    t = tform_2.T;                         % 返回估算的校准仿射变换矩阵
    disp("    state 2 end");
end

