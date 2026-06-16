import os
import logging
import numpy as np
from PIL import Image
from django.conf import settings

logger = logging.getLogger(__name__)

# SAFE IMPORTS
try:
    import torch
    from diffusers import StableDiffusionPipeline, StableDiffusionImg2ImgPipeline
    TORCH_AVAILABLE = True
except Exception as e:
    logger.error(f"Torch import failed: {str(e)}")
    TORCH_AVAILABLE = False


class VisualGenerator:

    def __init__(self):
        self.device = "cpu"
        self.pipe = None
        self.img2img_pipe = None

    def _load_models(self):
        """
        Load lightweight Stable Diffusion model
        optimized for CPU systems
        """

        if not TORCH_AVAILABLE:
            logger.warning("Torch unavailable — fallback mode enabled")
            return

        try:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"

            logger.info(f"Loading model on {self.device}")

            # LIGHTWEIGHT MODEL
            model_id = "runwayml/stable-diffusion-v1-5"

            logger.info(f"Downloading/loading model: {model_id} - this may take several minutes on first run...")

            self.pipe = StableDiffusionPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None,
                requires_safety_checker=False,
                low_cpu_mem_usage=True
            )

            # LOAD IMG2IMG PIPELINE FOR UPLOADED IMAGES
            self.img2img_pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None,
                requires_safety_checker=False,
                low_cpu_mem_usage=True
            )

            # CPU OPTIMIZATIONS
            self.pipe.enable_attention_slicing()
            self.img2img_pipe.enable_attention_slicing()

            if self.device == "cuda":
                self.pipe = self.pipe.to("cuda")
                self.img2img_pipe = self.img2img_pipe.to("cuda")
            else:
                self.pipe = self.pipe.to("cpu")
                self.img2img_pipe = self.img2img_pipe.to("cpu")

            logger.info(f"Stable Diffusion loaded successfully on {self.device}")

        except Exception as e:
            logger.error(f"Model loading failed: {str(e)}")
            self.pipe = None
            self.img2img_pipe = None
            raise Exception(
                f"Failed to load Stable Diffusion model: {str(e)}. "
                "Ensure you have internet connection for first-time model download."
            )

    def generate_scene_images(self, image_prompts, target_platform, output_dir, uploaded_image=None):

        if self.pipe is None:
            self._load_models()

        # LOWER RESOLUTION (IMPORTANT)
        dimensions = {
            "instagram": (512, 768),
            "tiktok": (512, 768),
            "youtube": (768, 512)
        }

        width, height = dimensions.get(target_platform, (512, 768))

        generated_images = []

        # FAIL IF TORCH IS NOT AVAILABLE
        if not TORCH_AVAILABLE or self.pipe is None:
            raise Exception(
                "PyTorch and diffusers are required for AI image generation. "
                "Please install: pip install torch diffusers transformers accelerate"
            )

        # AI GENERATION
        for i, prompt in enumerate(image_prompts):

            try:

                enhanced_prompt = self._enhance_prompt(
                    prompt,
                    target_platform
                )

                logger.info(f"Generating AI image {i+1}/{len(image_prompts)}")

                # USE UPLOADED IMAGE IF AVAILABLE (IMG2IMG)
                if uploaded_image and os.path.exists(uploaded_image):
                    logger.info(f"Using uploaded image for img2img generation: {uploaded_image}")
                    
                    # Load and resize uploaded image
                    init_image = Image.open(uploaded_image).convert("RGB")
                    init_image = init_image.resize((width, height))
                    
                    # Use img2img pipeline
                    logger.info(f"Running img2img generation with 20 steps...")
                    image = self.img2img_pipe(
                        prompt=enhanced_prompt,
                        image=init_image,
                        negative_prompt=self._get_negative_prompt(),
                        strength=0.75,  # How much to transform the image
                        guidance_scale=7.5,
                        num_inference_steps=5
                    ).images[0]
                else:
                    # Use txt2img pipeline
                    logger.info(f"Running txt2img generation with 20 steps...")
                    image = self.pipe(
                        prompt=enhanced_prompt,
                        negative_prompt=self._get_negative_prompt(),

                        # MEMORY SAFE SETTINGS
                        width=width,
                        height=height,
                        num_inference_steps=5,
                        guidance_scale=7.5,

                    ).images[0]

                image_path = os.path.join(
                    output_dir,
                    f"scene_{i+1}.png"
                )

                image.save(image_path)

                generated_images.append(image_path)

                logger.info(f"Saved image {i+1}/{len(image_prompts)}: {image_path}")

                # CLEAN MEMORY
                if TORCH_AVAILABLE:
                    torch.cuda.empty_cache()

            except Exception as e:

                logger.error(f"AI generation failed for scene {i+1}: {str(e)}")

                raise Exception(
                    f"Failed to generate scene {i+1}: {str(e)}. "
                    "Ensure Stable Diffusion model is properly loaded."
                )

        return generated_images

    def _enhance_prompt(self, prompt, platform):

        styles = {
            "instagram": "modern instagram advertisement, aesthetic, cinematic lighting",
            "tiktok": "viral tiktok ad, vibrant colors, trendy design",
            "youtube": "professional youtube commercial, studio lighting"
        }

        style = styles.get(platform, "high quality advertisement")

        return f"""
        {prompt},
        {style},
        product photography,
        ultra realistic,
        4k,
        commercial advertisement,
        highly detailed
        """

    def _get_negative_prompt(self):

        return """
        blurry,
        low quality,
        watermark,
        distorted,
        ugly,
        bad anatomy,
        cropped,
        duplicate,
        low resolution
        """

    def _create_fallback_image(
        self,
        scene_number,
        prompt,
        output_dir,
        width,
        height
    ):

        try:

            import matplotlib.pyplot as plt

            fig, ax = plt.subplots(
                figsize=(width / 100, height / 100)
            )

            gradient = np.linspace(0, 1, 256).reshape(256, 1)
            gradient = np.hstack([gradient] * 256)

            ax.imshow(
                gradient,
                extent=[0, width, 0, height],
                aspect='auto'
            )

            ax.text(
                width / 2,
                height / 2,
                f"Scene {scene_number}\n{prompt[:40]}...",
                ha='center',
                va='center',
                color='white',
                fontsize=20
            )

            ax.axis('off')

            path = os.path.join(
                output_dir,
                f"scene_{scene_number}_fallback.png"
            )

            plt.savefig(path)
            plt.close()

            logger.info(f"Fallback image created: {path}")

            return path

        except Exception as e:

            logger.error(f"Fallback generation failed: {str(e)}")

            return None