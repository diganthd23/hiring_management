import os
import base64
import numpy as np
import cv2

class ProctoringService:
    def __init__(self):
        # Load OpenCV Haar Cascade classifier for frontal face detection
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        if self.face_cascade.empty():
            print("Warning: Haar Cascade face classifier could not be loaded.")
            
    def detect_face(self, base64_image_str):
        """
        Decodes a base64 encoded webcam image frame and checks if a face is detected.
        Returns:
            (face_detected: bool, message: str)
        """
        try:
            if not base64_image_str:
                return False, "Empty image data."
                
            # Strip data URL prefix if present (e.g. "data:image/jpeg;base64,")
            if ',' in base64_image_str:
                base64_image_str = base64_image_str.split(',')[1]
                
            # Decode the base64 string
            img_data = base64.b64decode(base64_image_str)
            
            # Convert bytes to numpy array
            nparr = np.frombuffer(img_data, np.uint8)
            
            # Decode image into OpenCV format
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return False, "Failed to decode image data into OpenCV matrix."
                
            # Convert to grayscale for face detection
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            # scaleFactor=1.1, minNeighbors=4 is a balanced default configuration
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30))
            
            face_count = len(faces)
            if face_count == 1:
                return True, "One face detected."
            elif face_count == 0:
                return False, "No face detected in frame."
            else:
                return True, f"Multiple faces ({face_count}) detected in frame."
                
        except Exception as e:
            print(f"Error in proctoring face detection: {e}")
            return False, f"Proctoring processing error: {str(e)}"

    def detect_face_centered(self, base64_image_str, center_threshold=0.6):
        """
        Detects face(s) and determines if the primary face is centered within
        the given center_threshold proportion of the frame width.
        Returns: (face_detected: bool, face_centered: bool, message: str)
        """
        try:
            if not base64_image_str:
                return False, False, "Empty image data."

            if ',' in base64_image_str:
                base64_image_str = base64_image_str.split(',')[1]

            img_data = base64.b64decode(base64_image_str)
            nparr = np.frombuffer(img_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return False, False, "Failed to decode image data into OpenCV matrix."

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30))

            if len(faces) == 0:
                return False, False, "No face detected in frame."

            # Choose largest detected face as primary
            x, y, w, h = max(faces, key=lambda r: r[2] * r[3])
            img_w = img.shape[1]
            face_center_x = x + (w / 2.0)

            # Compute centered region bounds (center_threshold proportion of width)
            side_margin = (1.0 - center_threshold) / 2.0
            center_left = img_w * side_margin
            center_right = img_w * (1.0 - side_margin)
            face_centered = (face_center_x >= center_left and face_center_x <= center_right)

            if len(faces) == 1:
                return True, face_centered, "One face detected."
            else:
                return True, face_centered, f"Multiple faces ({len(faces)}) detected in frame."

        except Exception as e:
            print(f"Error in proctoring center detection: {e}")
            return False, False, f"Proctoring processing error: {str(e)}"

# Instantiate a global instance of the service
proctoring_service = ProctoringService()
