from pathlib import Path
import os
from app.config import ROOT

class OCREngine:
    def __init__(self, use_easyocr_fallback=False):
        self.engine=None; self.kind=None; self.error=None; self.use_easyocr_fallback=use_easyocr_fallback

    def load(self):
        if self.engine: return True
        try:
            from paddleocr import PaddleOCR
            cache=Path(os.getenv("SMARTVISION_CACHE_DIR", "/tmp/smartvision-cache" if os.getenv("VERCEL") else str(ROOT/"models"/".paddleocr"))); cache.mkdir(parents=True,exist_ok=True)
            self.engine=PaddleOCR(use_angle_cls=True,lang="en",show_log=False,det_model_dir=str(cache/"det"),rec_model_dir=str(cache/"rec"),cls_model_dir=str(cache/"cls")); self.kind="paddle"; return True
        except Exception as exc:
            self.error=f"PaddleOCR unavailable: {exc}"
        return self._load_easyocr()

    def _load_easyocr(self):
        if not self.use_easyocr_fallback: return False
        try:
            import easyocr
            cache=Path(os.getenv("SMARTVISION_CACHE_DIR", "/tmp/smartvision-cache" if os.getenv("VERCEL") else str(ROOT/"models"/".easyocr"))); cache.mkdir(parents=True,exist_ok=True)
            self.engine=easyocr.Reader(["en"],gpu=False,model_storage_directory=str(cache),user_network_directory=str(cache/"user_network")); self.kind="easyocr"; return True
        except Exception as exc:
            self.error=f"{self.error or 'PaddleOCR unavailable'}; EasyOCR unavailable: {exc}"
            return False

    @property
    def ready(self): return self.engine is not None

    def read(self, image):
        if not self.load(): return []
        try:
            if self.kind=="paddle":
                raw=self.engine.ocr(image, cls=True) or []
                lines=raw[0] if raw else []
                return [{"text":str(item[1][0]),"confidence":float(item[1][1])} for item in lines if item and len(item)>1]
            return [{"text":str(text),"confidence":float(conf)} for _,text,conf in self.engine.readtext(image)]
        except Exception as exc:
            self.error=str(exc)
            if self.kind=="paddle" and self._load_easyocr():
                try: return [{"text":str(text),"confidence":float(conf)} for _,text,conf in self.engine.readtext(image)]
                except Exception as fallback_exc: self.error=f"{self.error}; EasyOCR failed: {fallback_exc}"
            return []
