#!/usr/bin/env python3
"""
🦴 DXA CNN Training Script - Collected OS Data
Tailored for images organized in class-subdirectories:
Normal/, Osteopenia/, Osteoporosis/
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
# ⚙️ CONFIGURATION & PATHS
# ==========================================

# Base Directory
BASE_DIR = r"C:\Users\yaswa\OneDrive\Desktop\25CSEC10\DSAIML3286-AI-Based Osteoporosis Detection Using Clinical Bone Densitometry Data and Deep Learning Techniques"
DATASET_DIR = os.path.join(BASE_DIR, "dataset", "OS Collected Data")

# Training Hyperparameters
IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 30      # Increased for better convergence
LEARNING_RATE = 0.0001 # Slightly lower for stability

# ==========================================
# 🖼️ PREPROCESSING & DATA LOADING
# ==========================================

def preprocess_image(img):
    """
    Normalization and Mandatory Inversion:
    1. Rescale is handled by ImageDataGenerator (rescale=1./255)
    2. Here we apply inversion: white background -> dark background
       This ensures bones are highlighted correctly for the CNN.
    """
    return 1.0 - img

# Generators with Validation Split
datagen = ImageDataGenerator(
    rescale=1./255.0,
    preprocessing_function=preprocess_image,
    rotation_range=20,
    width_shift_range=0.2,
    height_shift_range=0.2,
    shear_range=0.15,
    zoom_range=0.15,
    horizontal_flip=True,
    fill_mode='nearest',
    validation_split=0.2  # 20% for validation
)

print(f"📂 Loading images from: {DATASET_DIR}")

train_gen = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    subset='training',
    shuffle=True,
    seed=42
)

val_gen = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    subset='validation',
    shuffle=False,
    seed=42
)

# ==========================================
# 🧠 MODEL ARCHITECTURE (Enhanced)
# ==========================================

def build_transfer_learning_model(num_classes):
    """
    Using MobileNetV2 for lightweight but powerful feature extraction
    MobileNetV2 is great for medical images when data is limited.
    """
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3),
        include_top=False,
        weights='imagenet'
    )
    
    # Freeze the base model initially
    base_model.trainable = False
    
    model = models.Sequential([
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.Dense(128, activation='relu'),
        layers.Dropout(0.3),
        layers.Dense(64, activation='relu'),
        layers.Dense(num_classes, activation='softmax')
    ])
    
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    return model

# ==========================================
# 🚀 TRAINING
# ==========================================

num_classes = len(train_gen.class_indices)
print(f"✅ Classes found: {train_gen.class_indices}")

# Calculate Class Weights to handle imbalance (Osteopenia has fewer samples)
classes = train_gen.classes
class_weights = class_weight.compute_class_weight(
    class_weight='balanced',
    classes=np.unique(classes),
    y=classes
)
class_weight_dict = dict(enumerate(class_weights))
print(f"⚖️ Calculated Class Weights: {class_weight_dict}")

model = build_transfer_learning_model(num_classes)
model.summary()

# Callbacks
checkpoint_path = os.path.join(BASE_DIR, "code", "collected_data_cnn.keras")
my_callbacks = [
    callbacks.ModelCheckpoint(checkpoint_path, save_best_only=True, monitor='val_accuracy'),
    callbacks.EarlyStopping(patience=7, monitor='val_loss', restore_best_weights=True),
    callbacks.ReduceLROnPlateau(factor=0.5, patience=3, monitor='val_loss', verbose=1)
]

print("\n🚀 Starting Training on Collected Data...")
history = model.fit(
    train_gen,
    epochs=EPOCHS,
    validation_data=val_gen,
    callbacks=my_callbacks,
    class_weight=class_weight_dict,   # ✅ Added class weight
    verbose=1
)

# ==========================================
# 📈 EVALUATION & VISUALIZATION
# ==========================================

print("\n📊 Evaluating Model Performance...")
val_gen.reset()
y_prob = model.predict(val_gen)
y_pred = np.argmax(y_prob, axis=1)
y_true = val_gen.classes
class_names = list(train_gen.class_indices.keys())

# Classification Report
print("\nClassification Report:")
print(classification_report(y_true, y_pred, target_names=class_names))

# Confusion Matrix
cm = confusion_matrix(y_true, y_pred)
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=class_names, yticklabels=class_names)
plt.title('Confusion Matrix - Collected Data CNN')
plt.ylabel('True Label')
plt.xlabel('Predicted Label')
cm_plot_path = os.path.join(BASE_DIR, "outputs", "collected_cnn_cm.png")
plt.savefig(cm_plot_path)
print(f"🖼️ Confusion Matrix saved to: {cm_plot_path}")

# Training Curves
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
curves_plot_path = os.path.join(BASE_DIR, "outputs", "collected_cnn_curves.png")
plt.savefig(curves_plot_path)
print(f"🖼️ Training Curves saved to: {curves_plot_path}")

print(f"\n✅ All Done! Final model saved at: {checkpoint_path}")
