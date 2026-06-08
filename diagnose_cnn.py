#!/usr/bin/env python3
"""
Diagnostic script to check CNN model predictions and identify issues
"""
import numpy as np
from tensorflow.keras.models import load_model
from PIL import Image
import os

# Load the model
cnn_model = load_model("osteoporosis_cnn_dxa.h5")

# Print model info
print("=" * 60)
print("CNN MODEL INFORMATION")
print("=" * 60)
print(f"Model summary:")
cnn_model.summary()

print("\n" + "=" * 60)
print("OUTPUT LAYER DETAILS")
print("=" * 60)
output_layer = cnn_model.layers[-1]
print(f"Output shape: {output_layer.output_shape}")
print(f"Number of classes: {output_layer.units}")
print(f"Output activation: {output_layer.activation}")

# Create test data and see what the model predicts
print("\n" + "=" * 60)
print("TEST PREDICTIONS")
print("=" * 60)

# Test 1: All zeros image
zeros = np.zeros((1, 224, 224, 3), dtype=np.float32)
pred_zeros = cnn_model.predict(zeros, verbose=0)
print(f"\nAll zeros (0.0): {pred_zeros}")
print(f"Argmax: {np.argmax(pred_zeros)} (Class index)")
print(f"Probabilities: {np.round(pred_zeros[0], 4)}")

# Test 2: All ones image (fully white after /255)
ones = np.ones((1, 224, 224, 3), dtype=np.float32)
pred_ones = cnn_model.predict(ones, verbose=0)
print(f"\nAll ones (1.0): {pred_ones}")
print(f"Argmax: {np.argmax(pred_ones)} (Class index)")
print(f"Probabilities: {np.round(pred_ones[0], 4)}")

# Test 3: Random normal distribution
random_normal = np.random.normal(0.5, 0.2, (1, 224, 224, 3)).astype(np.float32)
random_normal = np.clip(random_normal, 0, 1)
pred_random = cnn_model.predict(random_normal, verbose=0)
print(f"\nRandom normal (mean=0.5): {pred_random}")
print(f"Argmax: {np.argmax(pred_random)} (Class index)")
print(f"Probabilities: {np.round(pred_random[0], 4)}")

# Test 4: Medium gray (0.5)
medium_gray = np.full((1, 224, 224, 3), 0.5, dtype=np.float32)
pred_gray = cnn_model.predict(medium_gray, verbose=0)
print(f"\nMedium gray (0.5): {pred_gray}")
print(f"Argmax: {np.argmax(pred_gray)} (Class index)")
print(f"Probabilities: {np.round(pred_gray[0], 4)}")

print("\n" + "=" * 60)
print("OBSERVATION:")
print("The model is biased towards class 2 (Osteoporosis)")
print("if majority of predictions return argmax=2")
print("=" * 60)
