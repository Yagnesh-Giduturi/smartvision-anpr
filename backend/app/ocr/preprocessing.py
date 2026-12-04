import cv2
import numpy as np

def rectify_perspective(image: np.ndarray) -> np.ndarray:
    """Conservatively rectify a clear quadrilateral plate outline when present."""
    if image is None or image.size == 0 or min(image.shape[:2]) < 24: return image
    h,w=image.shape[:2]
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY) if image.ndim==3 else image
    edges=cv2.Canny(cv2.GaussianBlur(gray,(5,5),0),45,135)
    contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours,key=cv2.contourArea,reverse=True)[:12]:
        area=cv2.contourArea(contour)
        if area < .30*w*h: continue
        poly=cv2.approxPolyDP(contour,.025*cv2.arcLength(contour,True),True)
        if len(poly)!=4 or not cv2.isContourConvex(poly): continue
        points=poly.reshape(4,2).astype("float32")
        sums=points.sum(axis=1); diffs=np.diff(points,axis=1).reshape(-1)
        ordered=np.array([points[np.argmin(sums)],points[np.argmin(diffs)],points[np.argmax(sums)],points[np.argmax(diffs)]],dtype="float32")
        tl,tr,br,bl=ordered
        width=max(np.linalg.norm(br-bl),np.linalg.norm(tr-tl)); height=max(np.linalg.norm(tr-br),np.linalg.norm(tl-bl))
        ratio=width/max(1.,height)
        if ratio<1.35 or ratio>8: continue
        out_w=max(32,int(width)); out_h=max(16,int(height))
        target=np.array([[0,0],[out_w-1,0],[out_w-1,out_h-1],[0,out_h-1]],dtype="float32")
        return cv2.warpPerspective(image,cv2.getPerspectiveTransform(ordered,target),(out_w,out_h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return image

def enhance_plate(image: np.ndarray) -> np.ndarray:
    """Quality-gated OCR preprocessing; returns a 3-channel image usable by OCR."""
    if image is None or image.size == 0: return image
    image=rectify_perspective(image)
    h,w=image.shape[:2]
    if min(h,w) < 64: image=cv2.resize(image, (max(160,w*3), max(64,h*3)), interpolation=cv2.INTER_CUBIC)
    gray=cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim==3 else image
    if float(np.std(gray)) < 26:
        clahe=cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8)); gray=clahe.apply(gray)
    if float(cv2.Laplacian(gray, cv2.CV_64F).var()) < 45:
        gray=cv2.GaussianBlur(gray,(0,0),1.2); gray=cv2.addWeighted(gray,1.6,cv2.GaussianBlur(gray,(0,0),2.0),-.6,0)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

def adaptive_threshold(image: np.ndarray) -> np.ndarray:
    """OCR retry variant for uneven illumination; only used after weak primary OCR."""
    if image is None or image.size==0: return image
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY) if image.ndim==3 else image
    binary=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,11)
    return cv2.cvtColor(binary,cv2.COLOR_GRAY2BGR)

def image_quality(image):
    if image is None or image.size==0: return {"usable":False,"blur":0.0,"brightness":0.0}
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY) if image.ndim==3 else image
    blur=float(cv2.Laplacian(gray,cv2.CV_64F).var()); brightness=float(gray.mean())
    return {"usable": image.shape[1]>=36 and image.shape[0]>=12, "blur":blur,"brightness":brightness}
