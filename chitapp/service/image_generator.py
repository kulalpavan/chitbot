# app/services/image_generator.py
import logging
import requests
from flask import current_app
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import textwrap

logger = logging.getLogger(__name__)

class ImageGenerator:
    def generate_image(self, prompt):
        try:
            # Check if OpenAI API is configured for DALL-E
            api_key = current_app.config.get('OPENAI_API_KEY')
            
            if api_key:
                # Use DALL-E for image generation
                return self._generate_with_dalle(prompt)
            else:
                # Fallback to simple text-based image
                return self._generate_text_image(prompt)
                
        except Exception as e:
            logger.error(f"Image generation error: {str(e)}")
            return self._generate_text_image(prompt)
    
    def _generate_with_dalle(self, prompt):
        try:
            # This would be the actual implementation with DALL-E
            # For now, we'll return a placeholder
            return self._generate_text_image(prompt)
            
            # Actual implementation would look like:
            # import openai
            # openai.api_key = current_app.config.get('OPENAI_API_KEY')
            # response = openai.Image.create(
            #     prompt=prompt,
            #     n=1,
            #     size="512x512"
            # )
            # return response['data'][0]['url']
            
        except Exception as e:
            logger.error(f"DALL-E generation error: {str(e)}")
            return self._generate_text_image(prompt)
    
    def _generate_text_image(self, prompt):
        try:
            # Create a simple image with text
            img = Image.new('RGB', (512, 512), color=(73, 109, 137))
            d = ImageDraw.Draw(img)
            
            # Try to load a font, use default if not available
            try:
                font = ImageFont.truetype("arial.ttf", 20)
            except:
                font = ImageFont.load_default()
            
            # Wrap text to fit in image
            wrapped_text = textwrap.fill(f"Image: {prompt}", width=40)
            d.text((10, 10), wrapped_text, fill=(255, 255, 255), font=font)
            
            # Save image to bytes
            img_byte_arr = io.BytesIO()
            img.save(img_byte_arr, format='PNG')
            img_byte_arr = img_byte_arr.getvalue()
            
            # Encode as base64 for HTML
            img_base64 = base64.b64encode(img_byte_arr).decode('utf-8')
            
            return f"data:image/png;base64,{img_base64}"
            
        except Exception as e:
            logger.error(f"Text image generation error: {str(e)}")
            return "I couldn't generate an image at this time. Please try again later."