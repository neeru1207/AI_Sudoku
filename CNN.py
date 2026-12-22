import numpy as np
import tensorflow as tf
from SyntheticDigits import generate_printed_digits


class CNN:

    '''This function initializes the Convolutional Neural Network (CNN)'''
    def __init__(self):
        self.model = tf.keras.models.Sequential()
        self.modeltrained = False
        self.modelbuilt = False

    '''This function builds the CNN and compiles it'''
    def build_and_compile_model(self):
        if self.modelbuilt:
            return
        self.model.add(tf.keras.layers.Input(shape=(28, 28, 1)))
        self.model.add(tf.keras.layers.Conv2D(32, (3, 3), activation='relu', padding='same'))
        self.model.add(tf.keras.layers.MaxPool2D())
        self.model.add(tf.keras.layers.Conv2D(64, (3, 3), activation='relu', padding='same'))
        self.model.add(tf.keras.layers.MaxPool2D())
        self.model.add(tf.keras.layers.Flatten())
        self.model.add(tf.keras.layers.Dense(128, activation='relu'))
        self.model.add(tf.keras.layers.Dropout(0.25))
        self.model.add(tf.keras.layers.Dense(10, activation='softmax'))
        self.model.compile(
            optimizer="adam",
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        self.modelbuilt = True

    '''Loads MNIST + synthetic printed digits, trains and evaluates the model.'''
    def train_and_evaluate_model(self):
        if not self.modelbuilt:
            raise Exception("Build and compile the model first!")
        if self.modeltrained:
            return
        mnist = tf.keras.datasets.mnist
        (x_train, y_train), (x_test, y_test) = mnist.load_data()

        # Augment with synthetic printed digits (oversampled for printed Sudoku accuracy)
        printed_x, printed_y = generate_printed_digits()
        x_train = np.concatenate([x_train] + [printed_x] * 10, axis=0)
        y_train = np.concatenate([y_train] + [printed_y] * 10, axis=0)

        rng = np.random.default_rng(42)
        perm = rng.permutation(len(x_train))
        x_train, y_train = x_train[perm], y_train[perm]

        x_train = (x_train.reshape(-1, 28, 28, 1).astype(np.float32)) / 255.0
        x_test = (x_test.reshape(-1, 28, 28, 1).astype(np.float32)) / 255.0

        self.model.fit(x=x_train, y=y_train, batch_size=128, epochs=5, verbose=1)
        test_loss, test_acc = self.model.evaluate(x=x_test, y=y_test, verbose=0)
        print('\nTest accuracy (MNIST):', test_acc)
        self.modeltrained = True

    def save_model(self):
        if not self.modelbuilt:
            raise Exception("Build and compile the model first!")
        if not self.modeltrained:
            raise Exception("Train and evaluate the model first!")
        self.model.save("cnn.keras", overwrite=True)
