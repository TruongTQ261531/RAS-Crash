import cv2, onnx, numpy as np
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)
MEAN=np.array([.485,.456,.406],np.float32)
STD=np.array([.229,.224,.225],np.float32)

def mobile():
    model=onnx.load('visual.onnx',load_external_data=False)
    for dim,size in zip(model.graph.input[0].type.tensor_type.shape.dim,(1,3,224,224)):
        dim.dim_value=size
    name=model.graph.node[-1].input[0]
    model.graph.output.extend([onnx.helper.make_tensor_value_info(name,onnx.TensorProto.FLOAT,[1,1024])])
    onnx.checker.check_model(model)
    net=cv2.dnn.readNetFromONNX(np.frombuffer(model.SerializeToString(),np.uint8))
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
    return net

def render(rgb,box):
    h,w=rgb.shape[:2]
    scale=224/max(w,h) if box else 256/min(w,h)
    pic=cv2.resize(rgb,(int(w*scale),int(h*scale)),interpolation=cv2.INTER_AREA)
    h,w=pic.shape[:2]
    if box:
        out=np.zeros((224,224,3),np.float32)
        t,l=(224-h)//2,(224-w)//2
        out[t:t+h,l:l+w]=(pic/np.float32(255)-MEAN)/STD
    else:
        t,l=(h-224)//2,(w-224)//2
        out=(pic[t:t+224,l:l+224]/np.float32(255)-MEAN)/STD
    return np.ascontiguousarray(out.transpose(2,0,1)[None])

def encode(net,batch):
    net.setInput(batch)
    a,b=sorted(net.forward(net.getUnconnectedOutLayersNames()),key=lambda x:x.size)
    assert a.size==1000 and b.size==1024 and np.isfinite(b).all()
    return a.ravel(),b.ravel()
