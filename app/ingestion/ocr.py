# app/ingestion/ocr.py

import os
# 1. Disable oneDNN / MKLDNN PIR backend before importing/initializing paddle
# oneDNN- Intel's deep learning math library acceleration
os.environ["FLAGS_use_onednn"] = "0" # to avoid the  paddle ocr version + CPU environment compatibility or initialization issues.
os.environ["FLAGS_enable_pir_api"] = "0" #PIR (Paddle Intermediate Representation)

import io
import numpy as np
from PIL import Image # used to create, manipulate, and format digital images in memory.
from paddleocr import PaddleOCR

class OCRProcessor:
    _instance = None

    def __init__(self, lang: str = "en", use_angle_cls: bool = True): # use_angle_cls: bool = True ->which allows the model to automatically rotate text if an image is sideways or upside down.
        # Explicitly set enable_mkldnn=False to avoid the PIR oneDNN instruction error
        self.ocr = PaddleOCR( # creating paddleOcr object
            use_angle_cls=use_angle_cls, # if the text is rotated correct the angle or else continue
            lang=lang,
            enable_mkldnn=False
        )

    @classmethod
    def get_instance(cls, lang: str = "en", use_angle_cls: bool = True):
        if cls._instance is None: # if we didnt create a instance of the class yet, we create one and store it in the class variable _instance. If an instance already exists, we simply return that existing instance.
            cls._instance = cls(lang=lang, use_angle_cls=use_angle_cls) # creating the actual OCRProcessor object
        return cls._instance

    def extract_from_image_array(self, image_np: np.ndarray) -> str:
        results = self.ocr.ocr(image_np) # sending the image to the paddleocr object to extract text from the image and store the result in results variable
        lines = []

        if not results:
            return ""

        for res in results:
            if not res:
                continue
            if isinstance(res, dict): # if the res is a dictionary,it can return structured dictionary-like results. 
                texts = res.get("rec_texts", []) #Get the value associated with "rec_texts".
                lines.extend(texts)
            elif isinstance(res, list):
                for item in res:
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[1], (list, tuple)):
                        lines.append(item[1][0])
                    elif isinstance(item, str):
                        lines.append(item)

        return "\n".join(lines)

    def extract_from_bytes(self, image_bytes: bytes) -> str:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB") #This converts the raw bytes into an in-memory file-like object
        return self.extract_from_image_array(np.array(img))