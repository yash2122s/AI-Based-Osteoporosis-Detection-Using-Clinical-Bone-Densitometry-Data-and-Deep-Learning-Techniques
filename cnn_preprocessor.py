#!/usr/bin/env python3
"""
Alternative CNN preprocessing module with multiple strategies
Use this if the basic inversion fix doesn't fully resolve the issue
"""

import numpy as np
from PIL import Image

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

class CNNImagePreprocessor:
    """
    Different preprocessing strategies for DXA CNN model
    """
    
    @staticmethod
    def strategy_1_basic_inversion(img_pil):
        """
        Standard approach: Simple normalization + inversion
        Recommended: YES ✅
        """
        img_resized = img_pil.resize((224, 224))
        img_array = np.array(img_resized, dtype=np.float32) / 255.0
        img_array = 1.0 - img_array  # Invert
        return np.expand_dims(img_array, axis=0)
    
    @staticmethod
    def strategy_2_histogram_equalization(img_pil):
        """
        Enhance contrast using histogram equalization
        Useful if: Images have poor contrast
        """
        if not HAS_CV2:
            # If OpenCV not available, use PIL's ImageOps
            from PIL import ImageOps
            img_enhanced = ImageOps.equalize(img_pil)
            img_resized = img_enhanced.resize((224, 224))
            img_array = np.array(img_resized, dtype=np.float32) / 255.0
        else:
            img_cv = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
            img_resized = cv2.resize(img_cv, (224, 224))
            
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            img_enhanced = img_resized.copy()
            for i in range(3):
                img_enhanced[:, :, i] = clahe.apply(img_resized[:, :, i])
            
            img_array = img_enhanced.astype(np.float32) / 255.0
        
        img_array = 1.0 - img_array  # Still apply inversion
        return np.expand_dims(img_array, axis=0)
    
    @staticmethod
    def strategy_3_imagenet_normalization(img_pil):
        """
        ImageNet normalization (for models trained with pretrained weights)
        Useful if: Model uses VGG16/ResNet50 pretrained weights
        """
        img_resized = img_pil.resize((224, 224))
        img_array = np.array(img_resized, dtype=np.float32) / 255.0
        img_array = 1.0 - img_array  # Invert first
        
        # ImageNet normalization
        imagenet_mean = np.array([0.485, 0.456, 0.406])
        imagenet_std = np.array([0.229, 0.224, 0.225])
        
        for i in range(3):
            img_array[:, :, i] = (img_array[:, :, i] - imagenet_mean[i]) / imagenet_std[i]
        
        return np.expand_dims(img_array, axis=0)
    
    @staticmethod
    def strategy_4_grayscale_conversion(img_pil):
        """
        Convert to grayscale (for models trained on grayscale images)
        Useful if: DXA images are naturally grayscale
        """
        img_gray = img_pil.convert('L')  # Convert to grayscale
        img_resized = img_gray.resize((224, 224))
        
        # Create 3-channel image from grayscale
        img_array = np.array(img_resized, dtype=np.float32) / 255.0
        img_array = 1.0 - img_array  # Invert
        
        # Replicate across 3 channels
        img_3channel = np.stack([img_array] * 3, axis=-1)
        return np.expand_dims(img_3channel, axis=0)
    
    @staticmethod
    def strategy_5_no_inversion(img_pil):
        """
        No inversion - test if original was correct
        Useful if: Debugging to see original behavior
        """
        img_resized = img_pil.resize((224, 224))
        img_array = np.array(img_resized, dtype=np.float32) / 255.0
        # Do NOT invert
        return np.expand_dims(img_array, axis=0)
    
    @classmethod
    def preprocess(cls, img_pil, strategy='basic_inversion'):
        """
        Apply selected preprocessing strategy
        
        Parameters:
        -----------
        img_pil : PIL.Image
            Input image
        strategy : str
            'basic_inversion' (default) - Simple inversion (RECOMMENDED)
            'histogram_equalization' - Enhanced contrast
            'imagenet_normalization' - ImageNet normalization
            'grayscale_conversion' - Convert to grayscale
            'no_inversion' - For debugging
        
        Returns:
        --------
        np.ndarray : Preprocessed image with shape (1, 224, 224, 3)
        """
        strategies = {
            'basic_inversion': cls.strategy_1_basic_inversion,
            'histogram_equalization': cls.strategy_2_histogram_equalization,
            'imagenet_normalization': cls.strategy_3_imagenet_normalization,
            'grayscale_conversion': cls.strategy_4_grayscale_conversion,
            'no_inversion': cls.strategy_5_no_inversion,
        }
        
        if strategy not in strategies:
            raise ValueError(f"Unknown strategy: {strategy}")
        
        return strategies[strategy](img_pil)


if __name__ == "__main__":
    # Test different strategies
    print("Testing different preprocessing strategies...")
    
    # Create a test image
    test_img = Image.new('RGB', (224, 224), color=(128, 128, 128))
    
    for strategy_name in ['basic_inversion', 'histogram_equalization', 
                          'imagenet_normalization', 'grayscale_conversion', 
                          'no_inversion']:
        try:
            result = CNNImagePreprocessor.preprocess(test_img, strategy_name)
            print(f"✅ {strategy_name}: Shape = {result.shape}, Min = {result.min():.3f}, Max = {result.max():.3f}")
        except Exception as e:
            print(f"❌ {strategy_name}: {str(e)}")
