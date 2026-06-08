#!/usr/bin/env python3
"""
Diagnostic script to check CNN model predictions and identify issues
"""
import numpy as np
from tensorflow.keras.models import load_model

# Load the model
print("Loading model...")
cnn_model = load_model("osteoporosis_cnn_dxa.h5")

print("\n" + "=" * 70)
print("TEST PREDICTIONS - Check if model is biased towards class 2")
print("=" * 70)

# Test 1: All zeros image
print("\n1. All zeros (0.0):")
zeros = np.zeros((1, 224, 224, 3), dtype=np.float32)
pred_zeros = cnn_model.predict(zeros, verbose=0)
print(f"   Raw output: {pred_zeros[0]}")
print(f"   Class 0 (Normal):       {pred_zeros[0][0]:.4f}")
print(f"   Class 1 (Osteopenia):   {pred_zeros[0][1]:.4f}")
print(f"   Class 2 (Osteoporosis): {pred_zeros[0][2]:.4f}")
print(f"   Predicted class: {np.argmax(pred_zeros[0])}")

# Test 2: All ones image
print("\n2. All ones (1.0):")
ones = np.ones((1, 224, 224, 3), dtype=np.float32)
pred_ones = cnn_model.predict(ones, verbose=0)
print(f"   Raw output: {pred_ones[0]}")
print(f"   Class 0 (Normal):       {pred_ones[0][0]:.4f}")
print(f"   Class 1 (Osteopenia):   {pred_ones[0][1]:.4f}")
print(f"   Class 2 (Osteoporosis): {pred_ones[0][2]:.4f}")
print(f"   Predicted class: {np.argmax(pred_ones[0])}")

# Test 3: Medium gray
print("\n3. Medium gray (0.5):")
gray = np.full((1, 224, 224, 3), 0.5, dtype=np.float32)
pred_gray = cnn_model.predict(gray, verbose=0)
print(f"   Raw output: {pred_gray[0]}")
print(f"   Class 0 (Normal):       {pred_gray[0][0]:.4f}")
print(f"   Class 1 (Osteopenia):   {pred_gray[0][1]:.4f}")
print(f"   Class 2 (Osteoporosis): {pred_gray[0][2]:.4f}")
print(f"   Predicted class: {np.argmax(pred_gray[0])}")

# Test 4: Random
print("\n4. Random normal (mean=0.5, std=0.2):")
random_normal = np.random.normal(0.5, 0.2, (1, 224, 224, 3)).astype(np.float32)
random_normal = np.clip(random_normal, 0, 1)
pred_random = cnn_model.predict(random_normal, verbose=0)
print(f"   Raw output: {pred_random[0]}")
print(f"   Class 0 (Normal):       {pred_random[0][0]:.4f}")
print(f"   Class 1 (Osteopenia):   {pred_random[0][1]:.4f}")
print(f"   Class 2 (Osteoporosis): {pred_random[0][2]:.4f}")
print(f"   Predicted class: {np.argmax(pred_random[0])}")

print("\n" + "=" * 70)
print("ANALYSIS:")
if all([np.argmax(p[0]) == 2 for p in [pred_zeros, pred_ones, pred_gray, pred_random]]):
    print("⚠️  MODEL IS HEAVILY BIASED - Always predicts class 2 (Osteoporosis)")
    print("   Likely causes:")
    print("   1. Imbalanced training data (too many osteoporosis samples)")
    print("   2. Wrong preprocessing in app2.py")
    print("   3. Model was trained with specific normalization that's missing")
else:
    print("✓ Model seems to vary predictions")
print("=" * 70)
