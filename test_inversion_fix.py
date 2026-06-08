#!/usr/bin/env python3
"""
Test script to verify the image inversion fix
"""
import numpy as np
from tensorflow.keras.models import load_model

# Load the model
cnn_model = load_model("osteoporosis_cnn_dxa.h5")
CLASS_NAMES = ["Normal", "Osteopenia", "Osteoporosis"]

print("=" * 70)
print("TESTING IMAGE INVERSION FIX")
print("=" * 70)

# Test 1: All zeros (black) - WITHOUT inversion (OLD WAY)
print("\n1. All zeros (BLACK) - WITHOUT inversion (OLD approach):")
zeros = np.zeros((1, 224, 224, 3), dtype=np.float32)
pred_old = cnn_model.predict(zeros, verbose=0)
print(f"   Prediction: {CLASS_NAMES[np.argmax(pred_old[0])]}")
print(f"   Confidences: Normal={pred_old[0][0]:.2%}, Osteopenia={pred_old[0][1]:.2%}, Osteoporosis={pred_old[0][2]:.2%}")

# Test 2: All zeros inverted (WHITE) - WITH inversion (NEW WAY)
print("\n2. All zeros inverted to ONES (WHITE) - WITH inversion (NEW approach):")
zeros_inverted = 1.0 - np.zeros((1, 224, 224, 3), dtype=np.float32)
pred_new = cnn_model.predict(zeros_inverted, verbose=0)
print(f"   Prediction: {CLASS_NAMES[np.argmax(pred_new[0])]}")
print(f"   Confidences: Normal={pred_new[0][0]:.2%}, Osteopenia={pred_new[0][1]:.2%}, Osteoporosis={pred_new[0][2]:.2%}")

# Test 3: All ones (white) - WITHOUT inversion
print("\n3. All ones (WHITE) - WITHOUT inversion (OLD approach):")
ones = np.ones((1, 224, 224, 3), dtype=np.float32)
pred_old_ones = cnn_model.predict(ones, verbose=0)
print(f"   Prediction: {CLASS_NAMES[np.argmax(pred_old_ones[0])]}")
print(f"   Confidences: Normal={pred_old_ones[0][0]:.2%}, Osteopenia={pred_old_ones[0][1]:.2%}, Osteoporosis={pred_old_ones[0][2]:.2%}")

# Test 4: All ones inverted (BLACK) - WITH inversion
print("\n4. All ones inverted to ZEROS (BLACK) - WITH inversion (NEW approach):")
ones_inverted = 1.0 - np.ones((1, 224, 224, 3), dtype=np.float32)
pred_new_ones = cnn_model.predict(ones_inverted, verbose=0)
print(f"   Prediction: {CLASS_NAMES[np.argmax(pred_new_ones[0])]}")
print(f"   Confidences: Normal={pred_new_ones[0][0]:.2%}, Osteopenia={pred_new_ones[0][1]:.2%}, Osteoporosis={pred_new_ones[0][2]:.2%}")

print("\n" + "=" * 70)
print("INTERPRETATION:")
print("=" * 70)
if np.argmax(pred_old[0]) == 2 and np.argmax(pred_new[0]) != 2:
    print("✅ INVERSION FIX WORKS!")
    print(f"   Old (no inversion): {CLASS_NAMES[np.argmax(pred_old[0])]} (WRONG)")
    print(f"   New (with inversion): {CLASS_NAMES[np.argmax(pred_new[0])]} (BETTER)")
else:
    print("⚠️  Inversion didn't help. The model might need different preprocessing.")
    print("   Consider checking:")
    print("   - If images need to be in BGR instead of RGB")
    print("   - If ImageNet normalization is needed")
    print("   - If training images were preprocessed differently")
print("=" * 70)
