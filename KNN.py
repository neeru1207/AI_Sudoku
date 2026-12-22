'''This is a K Nearest Neighbours algorithm with k=3. This model is trained on the MNIST
handwritten digits dataset (digits 1-9) augmented with synthetic printed font digits so
both handwritten and printed Sudoku puzzles are recognized accurately.
Then the model is saved using pickle as a knn.sav file.'''
import numpy as np
from sklearn import datasets
from sklearn.metrics import classification_report
from sklearn.neighbors import KNeighborsClassifier
import pickle
from SyntheticDigits import generate_printed_digits

k = 3


class KNN:

    def __init__(self, k):
        self.mnist = datasets.fetch_openml(
            'mnist_784',
            data_home='mnist_dataset/',
            as_frame=False,
            parser='liac-arff',
        )
        raw_x = np.asarray(self.mnist.data, dtype=np.float32)
        raw_y = np.asarray(self.mnist.target, dtype=np.int64)
        # Keep only Sudoku digits (1-9)
        mask = raw_y != 0
        self.data = raw_x[mask]
        self.target = raw_y[mask]
        rng = np.random.default_rng(42)
        self.indx = rng.permutation(len(self.target))
        self.classifier = KNeighborsClassifier(n_neighbors=k, weights='distance', n_jobs=-1)

    def mk_dataset(self, size):
        idx = self.indx[:size]
        return self.data[idx], self.target[idx]

    def skl_knn(self):
        n_train = min(45000, len(self.target) - 10000)
        train_x, train_y = self.mk_dataset(n_train)
        test_idx = self.indx[n_train:n_train + 10000]
        test_x, test_y = self.data[test_idx], self.target[test_idx]

        # Augment with synthetic printed font digits (1-9)
        printed_x, printed_y = generate_printed_digits()
        printed_x = printed_x.reshape(len(printed_x), -1).astype(np.float32)
        # Repeat printed samples so printed fonts have strong neighborhood coverage
        aug_x = np.vstack([train_x] + [printed_x] * 4)
        aug_y = np.concatenate([train_y] + [printed_y] * 4)

        self.classifier.fit(aug_x, aug_y)

        y_pred = self.classifier.predict(test_x)
        with open('knn.sav', 'wb') as f:
            pickle.dump(self.classifier, f)
        print(classification_report(test_y, y_pred))
        print(f"KNN Classifier model saved as knn.sav (trained on {len(aug_x)} samples, incl. {len(printed_x)} unique printed digits)!")
