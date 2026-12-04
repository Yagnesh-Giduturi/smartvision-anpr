"""Decode browser-captured frames; camera permissions and device choice stay in browser."""
import base64
import cv2
import numpy as np

def discover_cameras(max_index=6):
    """Probe local OpenCV camera indices; every handle is released immediately."""
    found=[]
    for index in range(max(0,min(int(max_index),12))):
        cap=cv2.VideoCapture(index,cv2.CAP_DSHOW if hasattr(cv2,"CAP_DSHOW") else cv2.CAP_ANY)
        try:
            if cap.isOpened():
                ok,frame=cap.read()
                if ok and frame is not None:
                    h,w=frame.shape[:2]
                    found.append({"index":index,"label":f"Camera {index}","width":w,"height":h,"backend":"opencv"})
        finally: cap.release()
    return found

def decode_frame(encoded: str):
    if "," in encoded: encoded=encoded.split(",",1)[1]
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>8_000_000: raise ValueError("Frame exceeds 8 MB limit")
    image=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_COLOR)
    if image is None: raise ValueError("Invalid image frame")
    return image
