'''This class takes an input parameter modeltype. If the modeltype is CNN then initialization of
and prediction by the CNN are carried out else the KNN algorithm. This class also preprocesses
each grid cell by removing grid-line borders and centering the digit into a 28x28 canvas.'''
import numpy as np
import cv2
import os
import pickle


class DigitRecognizer:

    '''This function initializes a CNN/KNN based on the input parameter modeltype'''
    def __init__(self, modeltype):
        self.writeimg = True
        self.modeltype = modeltype
        if modeltype == "CNN":
            import tensorflow as tf
            model_path = "cnn.keras" if os.path.exists("cnn.keras") else "cnn.hdf5"
            try:
                self.model = tf.keras.models.load_model(model_path)
            except Exception as e:
                raise Exception(f"Failed to load CNN model ({model_path}): {e}")
        elif modeltype == "KNN":
            try:
                with open("knn.sav", "rb") as f:
                    self.model = pickle.load(f)
            except Exception as e:
                raise Exception(f"knn.sav not found or unreadable: {e}")

    '''This function takes a preprocessed 28x28 image (file path or numpy array) and
    returns the predicted digit (1-9) made by the CNN or KNN based on the modeltype'''
    def make_prediction(self, img_or_path):
        if isinstance(img_or_path, np.ndarray):
            cleanedimg = img_or_path.astype(np.uint8)
        else:
            cleanedimg = cv2.imread(img_or_path, 0)
            if cleanedimg is None:
                raise Exception("Invalid Image path!")

        if cleanedimg.shape != (28, 28):
            cleanedimg = cv2.resize(cleanedimg, (28, 28), interpolation=cv2.INTER_AREA)

        if self.modeltype == "CNN":
            arr = cleanedimg.astype(np.float32) / 255.0
            arr = np.reshape(arr, (1, 28, 28, 1))
            pred = self.model.predict(arr, verbose=0)[0]
            # Sudoku digits are 1-9; ignore class 0
            return int(np.argmax(pred[1:]) + 1)
        elif self.modeltype == "KNN":
            flat = cleanedimg.astype(np.float32).reshape(1, -1)
            prediction = self.model.predict(flat)[0]
            return int(prediction)

    '''Removes border-touching grid lines, isolates the centered digit, scales it to fit
    a 20x20 box while preserving aspect ratio, and centers it in a 28x28 uint8 canvas.'''
    def preprocess_image(self, img):
        work = np.copy(img).astype(np.uint8)
        _, work = cv2.threshold(work, 127, 255, cv2.THRESH_BINARY)
        h, w = work.shape[:2]

        # Clear outer 2-pixel rim so grid lines are guaranteed to touch the border
        rim = max(2, min(h, w) // 16)
        work[:rim, :] = 0
        work[-rim:, :] = 0
        work[:, :rim] = 0
        work[:, -rim:] = 0

        # Remove connected components touching the new inner border (residual grid lines)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(work, connectivity=8)
        cleaned = np.zeros_like(work)
        min_area = max(12, int(0.006 * h * w))
        max_area = int(0.45 * h * w)
        margin = max(2, min(h, w) // 12)

        kept_boxes = []
        for lbl in range(1, num_labels):
            x, y, bw, bh, area = stats[lbl]
            cx, cy = centroids[lbl]
            if area < min_area or area > max_area:
                continue
            # Discard components that touch the cell border (grid line remnants)
            touches_edge = (x <= rim) or (y <= rim) or (x + bw >= w - rim) or (y + bh >= h - rim)
            if touches_edge:
                continue
            # Keep components whose centroid lies reasonably inside the cell
            if margin <= cx <= (w - margin) and margin <= cy <= (h - margin):
                cleaned[labels == lbl] = 255
                kept_boxes.append((x, y, x + bw, y + bh))

        if self.writeimg:
            try:
                os.remove("StagesImages/14.jpg")
            except OSError:
                pass
            cv2.imwrite("StagesImages/14.jpg", cleaned)

        if not kept_boxes:
            newimg = np.zeros((28, 28), dtype=np.uint8)
        else:
            x1 = min(b[0] for b in kept_boxes)
            y1 = min(b[1] for b in kept_boxes)
            x2 = max(b[2] for b in kept_boxes)
            y2 = max(b[3] for b in kept_boxes)
            roi = cleaned[y1:y2, x1:x2]
            rh, rw = roi.shape[:2]

            # Reject very small or overly flat noise artifacts
            if rh < max(6, int(0.22 * h)) or rw < 2:
                newimg = np.zeros((28, 28), dtype=np.uint8)
            else:
                # Scale preserving aspect ratio so the longer side is 20px (MNIST convention)
                scale = 20.0 / max(rh, rw)
                new_w = max(1, int(round(rw * scale)))
                new_h = max(1, int(round(rh * scale)))
                resized = cv2.resize(roi, (new_w, new_h), interpolation=cv2.INTER_AREA)

                newimg = np.zeros((28, 28), dtype=np.uint8)
                y_off = (28 - new_h) // 2
                x_off = (28 - new_w) // 2
                newimg[y_off:y_off + new_h, x_off:x_off + new_w] = resized

        if self.writeimg:
            try:
                os.remove("StagesImages/15.jpg")
            except OSError:
                pass
            cv2.imwrite("StagesImages/15.jpg", newimg)
            self.writeimg = False
        return newimg
