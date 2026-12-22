'''
This Class takes a 2D array of size 9X9 of processed cell images, recognizes each cell's entry and
returns the final detected grid. Before sending each grid cell image to the model for prediction,
it is first determined if the grid cell has any number or not by adding up all the pixels and
comparing with some threshold.
'''
import cv2
import numpy as np
from Recognizer import DigitRecognizer
import os


class ConstructGrid:

    def __init__(self, cellarray, modeltype):
        self.cellarray = cellarray
        self.recognizer = DigitRecognizer(modeltype)
        self.finalgrid = [[0 for _ in range(9)] for _ in range(9)]
        self.imagewritten = False

    '''This function uses a threshold of 5 white pixels to determine if a grid cell is empty.
    If the grid cell isn't empty, the prediction of the model is used to determine the number.
    This function writes the 13th/14th stage images to StagesImages and
    finally returns the final grid of predicted numbers'''
    def constructgrid(self):
        threshold = 5 * 255
        for i in range(9):
            for j in range(9):
                # First preprocess and clean the board cell
                tmp = np.copy(self.cellarray[i][j])
                tmp = self.recognizer.preprocess_image(tmp)
                cv2.imwrite(f"CleanedBoardCells/cell{i}{j}.png", tmp)
                # Checking if the board cell is empty or not
                finsum = int(np.sum(tmp))
                if finsum < threshold:
                    self.finalgrid[i][j] = 0
                    continue
                if not self.imagewritten:
                    for p in ("StagesImages/13.jpg", "StagesImages/14.jpg"):
                        try:
                            os.remove(p)
                        except OSError:
                            pass
                    cv2.imwrite("StagesImages/13.jpg", self.cellarray[i][j])
                    cv2.imwrite("StagesImages/14.jpg", tmp)
                    self.imagewritten = True
                pred = self.recognizer.make_prediction(tmp)
                self.finalgrid[i][j] = int(pred)
        return self.finalgrid
