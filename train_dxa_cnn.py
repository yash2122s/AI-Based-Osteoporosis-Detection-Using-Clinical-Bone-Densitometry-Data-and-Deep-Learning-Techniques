#!/usr/bin/env python3
"""
🦴 DXA CNN Training Script - Osteoporosis Detection System
Includes mandatory image inversion and data augmentation.
"""

import os
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix

import tensorflow as tf
from tensorflow.keras import layers, models, callbacks
from tensorflow.keras.preprocessing.image import ImageDataGenerator

# ==========================================
# ⚙️ CONFIGURATION & PATHS
# ==========================================

# 👉 STEP 1: Update this path to your actual DXA image folder
IMAGE_DIR = r"C:\Users\yaswa\OneDrive\Desktop\25CSEC10\DSAIML3286-AI-Based Osteoporosis Detection Using Clinical Bone Densitometry Data and Deep Learning Techniques\dataset\images" # Example path, UPDATE THIS

# 👉 STEP 2: Update this to your dataset.csv path
DATA_PATH = r"C:\Users\yaswa\OneDrive\Desktop\25CSEC10\DSAIML3286-AI-Based Osteoporosis Detection Using Clinical Bone Densitometry Data and Deep Learning Techniques\dataset\dataset.csv"

# Training Hyperparameters
IMG_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 15      # Adjust based on performance
LEARNING_RATE = 0.001

# ==========================================
# 📊 DATA PREPARATION
# ==========================================

def load_data():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"❌ Dataset CSV not found at: {DATA_PATH}")
    
    df = pd.read_csv(DATA_PATH)
    print(f"✅ Loaded dataset: {df.shape[0]} patients")

    # 1) Generate labels from T-scores (similar to original logic)
    # Using HIPNECK_TSCORE primarily, SPINE_TSCORE as fallback
    ts = df['HIPNECK_TSCORE'].copy()
    if 'SPINE_TSCORE' in df.columns:
        ts = ts.fillna(df['SPINE_TSCORE'])
        
    def tscore_to_label(t):
        if pd.isna(t): return np.nan
        if t >= -1.0: return 'Normal'
        elif t > -2.5: return 'Osteopenia'
        else: return 'Osteoporosis'

    df['label'] = ts.apply(tscore_to_label)
    df = df.dropna(subset=['label'])
    
    # 2) Link to images
    ID_COL = 'IDENTIFIER_1'
    df[ID_COL] = df[ID_COL].astype(str)
    
    image_paths, labels = [], []
    for _, row in df.iterrows():
        pid, label = row[ID_COL], row['label']
        # Look for any .png/.jpg file starting with the patient ID
        pattern = os.path.join(IMAGE_DIR, f"{pid}*.*")
        matches = glob.glob(pattern)
        if matches:
            image_paths.append(matches[0])
            labels.append(label)
    
    if not image_paths:
        raise ValueError(f"❌ No images found in {IMAGE_DIR}. Please check the folder path.")
        
    image_df = pd.DataFrame({'image_path': image_paths, 'label': labels})
    print(f"✅ Matched {len(image_df)} images with labels")
    print(image_df['label'].value_counts())
    
    return train_test_split(image_df, test_size=0.2, random_state=42, stratify=image_df['label'])

# ==========================================
# 🖼️ PREPROCESSING & AUGMENTATION
# ==========================================

# ✅ Mandatory Inversion Function (Fixes Prediction Bias)
def preprocess_image(img):
    """
    Normalization and Inversion:
    1. Rescale is handled by ImageDataGenerator (rescale=1./255)
    2. Here we just apply inversion: white bones -> black bones
    """
    return 1.0 - img

# Generators
train_df, val_df = load_data()

train_datagen = ImageDataGenerator(
    rescale=1./255.0,
    preprocessing_function=preprocess_image,  # ✅ ACTIVE PRE-INVERSION
    rotation_range=15,
    width_shift_range=0.1,
    height_shift_range=0.1,
    zoom_range=0.1,
    horizontal_flip=True,
    fill_mode='nearest'
)

val_datagen = ImageDataGenerator(
    rescale=1./255.0,
    preprocessing_function=preprocess_image   # ✅ KEEP CONSISTENT
)

train_gen = train_datagen.flow_from_dataframe(
    dataframe=train_df, x_col='image_path', y_col='label',
    target_size=IMG_SIZE, color_mode='rgb', class_mode='categorical',
    batch_size=BATCH_SIZE, shuffle=True
)

val_gen = val_datagen.flow_from_dataframe(
    dataframe=val_df, x_col='image_path', y_col='label',
    target_size=IMG_SIZE, color_mode='rgb', class_mode='categorical',
    batch_size=BATCH_SIZE, shuffle=False
)

# ==========================================
# 🧠 MODEL ARCHITECTURE
# ==========================================

def build_model(num_classes):
    model = models.Sequential([
        layers.Input(shape=(IMG_SIZE[0], IMG_SIZE[1], 3)),
        
        layers.Conv2D(32, (3,3), activation='relu'),
        layers.MaxPooling2D(2,2),
        
        layers.Conv2D(64, (3,3), activation='relu'),
        layers.MaxPooling2D(2,2),
        
        layers.Conv2D(128, (3,3), activation='relu'),
        layers.MaxPooling2D(2,2),
        
        layers.Conv2D(256, (3,3), activation='relu'),
        layers.MaxPooling2D(2,2),
        
        layers.Flatten(),
        layers.Dense(256, activation='relu'),
        layers.Dropout(0.5),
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
cnn_model = build_model(num_classes)
cnn_model.summary()

# Callbacks for better training
my_callbacks = [
    callbacks.ModelCheckpoint("osteoporosis_cnn_dxa_v2.keras", save_best_only=True, monitor='val_accuracy'),
    callbacks.EarlyStopping(patience=5, monitor='val_loss', restore_best_weights=True),
    callbacks.ReduceLROnPlateau(factor=0.2, patience=3, monitor='val_loss')
]

print("\n🚀 Starting Training...")
history = cnn_model.fit(
    train_gen,
    epochs=EPOCHS,
    validation_data=val_gen,
    callbacks=my_callbacks,
    verbose=1
)

# ==========================================
# 📈 EVALUATION
# ==========================================

print("\n📊 Evaluating Model...")
val_gen.reset()
y_prob = cnn_model.predict(val_gen)
y_pred = np.argmax(y_prob, axis=1)
y_true = val_gen.classes
class_names = list(train_gen.class_indices.keys())

# Classification Report
print("\nClassification Report:")
print(classification_report(y_true, y_pred, target_names=class_names))

# Save Final Plot
plt.figure(figsize=(12, 4))
plt.subplot(1, 2, 1)
plt.plot(history.history['accuracy'], label='Train Accuracy')
plt.plot(history.history['val_accuracy'], label='Val Accuracy')
plt.title('Accuracy')
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history['loss'], label='Train Loss')
plt.plot(history.history['val_loss'], label='Val Loss')
plt.title('Loss')
plt.legend()
plt.savefig('training_curves_v2.png')

print(f"\n✅ Training Complete. Best model saved as 'osteoporosis_cnn_dxa_v2.keras'")
print(f"📊 Training curves saved as 'training_curves_v2.png'")
