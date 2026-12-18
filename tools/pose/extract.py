import sys,json,cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision,BaseOptions
src,out=sys.argv[1],sys.argv[2]
opt=vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path='/tmp/pl.task'),running_mode=vision.RunningMode.VIDEO,num_poses=1,min_pose_detection_confidence=.5,min_tracking_confidence=.5)
lm=vision.PoseLandmarker.create_from_options(opt)
cap=cv2.VideoCapture(src);fps=cap.get(cv2.CAP_PROP_FPS);i=0;res=[]
while True:
    ok,fr=cap.read()
    if not ok:break
    img=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB))
    r=lm.detect_for_video(img,int(i*1000/fps))
    if r.pose_world_landmarks:
        res.append({'t':i/fps,'w':[[p.x,p.y,p.z,p.visibility] for p in r.pose_world_landmarks[0]],'n':[[p.x,p.y] for p in r.pose_landmarks[0]]})
    else: res.append({'t':i/fps,'w':None})
    i+=1
json.dump({'fps':fps,'size':[fr.shape[1] if False else int(cap.get(3)),int(cap.get(4))],'frames':res},open(out,'w'))
print(i,'frames',sum(1 for r in res if r['w']),'detected')
