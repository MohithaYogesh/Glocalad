import os
import logging
import numpy as np
from PIL import Image
from django.conf import settings

logger = logging.getLogger(__name__)

# ✅ SAFE IMPORT (VERY IMPORTANT)
try:
    import torch
    from diffusers import StableDiffusionPipeline, StableDiffusionImg2ImgPipeline
    TORCH_AVAILABLE = True
except:
    TORCH_AVAILABLE = False


class VisualGenerator:
    def __init__(self):
        self.device = "cpu"
        self.pipe = None
        self.img2img_pipe = None

    def _load_models(self):
        """Load models only if torch is available"""
        if not TORCH_AVAILABLE:
            logger.warning("Torch not available — using fallback images")
            return

        try:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"

            model_id = "runwayml/stable-diffusion-v1-5"

            self.pipe = StableDiffusionPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None,
                requires_safety_checker=False
            ).to(self.device)

            self.img2img_pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None,
                requires_safety_checker=False
            ).to(self.device)

            logger.info(f"Models loaded on {self.device}")

        except Exception as e:
            logger.error(f"Model loading failed: {str(e)}")
            self.pipe = None
            self.img2img_pipe = None

    def generate_scene_images(self, image_prompts, target_platform, output_dir):
        """Generate images (AI or fallback)"""

        # ✅ Load models only when needed
        if self.pipe is None:
            self._load_models()

        aspect_ratios = {
            'tiktok': (9, 16),
            'instagram': (9, 16),
            'youtube': (9, 16)
        }

        width, height = aspect_ratios.get(target_platform, (9, 16))
        width, height = width * 128, height * 128

        generated_images = []

        # 🔥 FALLBACK MODE (NO TORCH)
        if not TORCH_AVAILABLE or not self.pipe:
            logger.warning("Using fallback image generation")

            for i, prompt in enumerate(image_prompts):
                fallback = self._create_fallback_image(i+1, prompt, output_dir, width, height)
                if fallback:
                    generated_images.append(fallback)

            return generated_images

        # ✅ AI MODE
        for i, prompt in enumerate(image_prompts):
            try:
                enhanced_prompt = self._enhance_prompt(prompt, target_platform)

                logger.info(f"Generating AI image {i+1}")

                image = self.pipe(
                    prompt=enhanced_prompt,
                    width=width,
                    height=height,
                    num_inference_steps=20,
                    guidance_scale=7.5,
                    negative_prompt=self._get_negative_prompt()
                ).images[0]

                path = os.path.join(output_dir, f"scene_{i+1}.png")
                image.save(path)
                generated_images.append(path)

            except Exception as e:
                logger.error(f"AI generation failed: {str(e)}")
                fallback = self._create_fallback_image(i+1, prompt, output_dir, width, height)
                if fallback:
                    generated_images.append(fallback)

        return generated_images

    def _enhance_prompt(self, prompt, platform):
        styles = {
            'tiktok': "vibrant, trendy, bold colors",
            'instagram': "aesthetic, soft lighting",
            'youtube': "professional, clear lighting"
        }
        return f"{prompt}, {styles.get(platform, 'high quality')}, cinematic lighting, ultra detailed"

    def _get_negative_prompt(self):
        return "blurry, low quality, watermark, distorted"

    def _create_fallback_image(self, scene_number, prompt, output_dir, width, height):
        try:
            import matplotlib.pyplot as plt

            fig, ax = plt.subplots(figsize=(width/100, height/100))

            gradient = np.linspace(0, 1, 256).reshape(256, 1)
            gradient = np.hstack([gradient] * 256)

            ax.imshow(gradient, extent=[0, width, 0, height], aspect='auto')

            ax.text(width/2, height/2,
                    f"Scene {scene_number}\n{prompt[:40]}...",
                    ha='center', va='center', color='white')

            ax.axis('off')

            path = os.path.join(output_dir, f"scene_{scene_number}_fallback.png")
            plt.savefig(path)
            plt.close()

            return path

        except Exception as e:
            logger.error(f"Fallback failed: {str(e)}")
            return None