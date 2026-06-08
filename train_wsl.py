#!/usr/bin/env python3
"""
🦴 DXA CNN Training Script - WSL (Linux) + GPU Edition
Tailored for RTX 3050 GPU in WSL2
"""

import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils import class_weight

import tensorflow as tf
from tensorflow.keras import layers, models, callbacks
from tensorflow.keras.preprocessing.image import ImageDataGenerator

# ==========================================
# 🚀 GPU OPTIMIZATION (RTX 3050 Ready)
# ==========================================
gpus = tf.config.list_physical_devices('GPU')
if gpus:
    try:
        # Increase memory growth to prevent sudden crashes on RTX 3050 (4GB/8GB)
        for gpu in gpus:
            tf.config.experimental.set_memory_growth(gpu, True)
        print(f"✅ GPU detected: {len(gpus)} device(s) found. Accelerating training!")
    except RuntimeError as e:
        print(f"❌ GPU Error: {e}")
else:
    print("⚠ No GPU found in WSL. Running on CPU (this will be slow).")

# ==========================================
# ⚙️ WSL PATH CONFIGURATION
# ==========================================
BASE_DIR = os.path.expanduser("~/osteoporosis_project")
DATASET_DIR = os.path.join(BASE_DIR, "dataset", "OS Collected Data")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Training Hyperparameters
IMG_SIZE = (224, 224)
BATCH_SIZE = 64  # Increased for GPU (3050 can handle 64 or 128)
EPOCHS = 35      # More epochs to find the global minimum
LEARNING_RATE = 1e-4

# ==========================================
# 🖼️ DATA LOADING & INVERSION FIX
# ==========================================
def preprocess_image(img):
    """Mandatory Inversion for DXA images (White -> Black)"""
    return 1.0 - img

datagen = ImageDataGenerator(
    rescale=1./255.0,
    preprocessing_function=preprocess_image,
    rotation_range=20,
    width_shift_range=0.2,
    height_shift_range=0.2,
    zoom_range=0.15,
    horizontal_flip=True,
    fill_mode='nearest',
    validation_split=0.2
)

print(f"📂 Loading data from: {DATASET_DIR}")

train_gen = datagen.flow_from_directory(
    DATASET_DIR, target_size=IMG_SIZE, batch_size=BATCH_SIZE,
    class_mode='categorical', subset='training', shuffle=True, seed=42
)

val_gen = datagen.flow_from_directory(
    DATASET_DIR, target_size=IMG_SIZE, batch_size=BATCH_SIZE,
    class_mode='categorical', subset='validation', shuffle=False, seed=42
)

# ==========================================
# 🧠 MODEL ARCHITECTURE (MobileNetV2)
# ==========================================
def build_gpu_model(num_classes):
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3),
        include_top=False, weights='imagenet'
    )
    base_model.trainable = False  # Fine-tune later if needed
    
    model = models.Sequential([
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.Dense(256, activation='relu'),
        layers.Dropout(0.3),
        layers.Dense(num_classes, activation='softmax')
    ])
    
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss='categorical_crossentropy', metrics=['accuracy']
    )
    return model

# ==========================================
# 🚀 TRAINING
# ==========================================
num_classes = len(train_gen.class_indices)
print(f"✅ Classes: {train_gen.class_indices}")

# Handle Imbalance
classes = train_gen.classes
weights = class_weight.compute_class_weight('balanced', classes=np.unique(classes), y=classes)
weight_dict = dict(enumerate(weights))

model = build_gpu_model(num_classes)

checkpoint_path = os.path.join(BASE_DIR, "code", "collected_data_cnn_wsl.keras")
callbacks_list = [
    callbacks.ModelCheckpoint(checkpoint_path, save_best_only=True, monitor='val_accuracy'),
    callbacks.EarlyStopping(patience=10, monitor='val_loss', restore_best_weights=True),
    callbacks.ReduceLROnPlateau(factor=0.2, patience=5, monitor='val_loss')
]

print("\n🚀 Starting GPU-Accelerated Training...")
history = model.fit(
    train_gen, epochs=EPOCHS, validation_data=val_gen,
    callbacks=callbacks_list, class_weight=weight_dict, verbose=1
)

# ==========================================
# 📉 FINAL EVALUATION
# ==========================================
print("\n📊 Evaluating GPU Model...")
val_gen.reset()
y_pred = np.argmax(model.predict(val_gen), axis=1)
y_true = val_gen.classes
class_names = list(train_gen.class_indices.keys())

print(classification_report(y_true, y_pred, target_names=class_names))

cm = confusion_matrix(y_true, y_pred)
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', xticklabels=class_names, yticklabels=class_names)
plt.savefig(os.path.join(OUTPUT_DIR, "wsl_cnn_cm.png"))
print(f"🎨 Confusion Matrix saved to {OUTPUT_DIR}/wsl_cnn_cm.png")

# Save training curves
plt.figure(figsize=(12, 5))
plt.subplot(1, 2, 1)
plt.plot(history.history['accuracy'], label='Train Accuracy')
plt.plot(history.history['val_accuracy'], label='Val Accuracy')
plt.title('Accuracy Curve')
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history['loss'], label='Train Loss')
plt.plot(history.history['val_loss'], label='Val Loss')
plt.title('Loss Curve')
plt.legend()
plt.savefig(os.path.join(OUTPUT_DIR, "wsl_cnn_curves.png"))
print(f"🎨 Training Curves saved to {OUTPUT_DIR}/wsl_cnn_curves.png")

print(f"\n✅ Training Complete. Best model saved at: {checkpoint_path}")
