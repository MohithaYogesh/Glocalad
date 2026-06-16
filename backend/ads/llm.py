import json
import openai
import groq
from django.conf import settings

class ScriptGenerator:
    def __init__(self):
        self.openai_client = None
        self.groq_client = None
        
        if settings.OPENAI_API_KEY:
            self.openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            
        if settings.GROQ_API_KEY:
            self.groq_client = groq.Groq(api_key=settings.GROQ_API_KEY)
    
    def generate_script(self, product_name, product_description, target_culture, target_platform):
        """
        Generate a culturally adapted ad script for the specified platform
        """
        
        # Platform-specific instructions
        platform_instructions = {
            'tiktok': {
                'duration': '15-30 seconds',
                'tone': 'energetic, fast-paced, casual, trend-focused',
                'format': 'vertical video (9:16)',
                'hook_style': 'immediate attention-grabbing, often controversial or surprising'
            },
            'instagram': {
                'duration': '15-60 seconds',
                'tone': 'visually appealing, lifestyle-focused, polished',
                'format': 'vertical video (9:16)',
                'hook_style': 'visually stunning opening, emotional connection'
            },
            'youtube': {
                'duration': '30-60 seconds',
                'tone': 'informative, engaging, slightly longer format',
                'format': 'vertical or horizontal (9:16 or 16:9)',
                'hook_style': 'problem-solution, educational hook'
            }
        }
        
        # Cultural context prompts
        cultural_contexts = {
            'American': 'direct, benefit-focused, individualistic values',
            'Indian': 'family-oriented, value-conscious, festive themes, emotional storytelling',
            'Japanese': 'polite, subtle, quality-focused, minimal aesthetic',
            'British': 'understated, witty, sophisticated, dry humor',
            'Chinese': 'prosperity themes, family values, modern lifestyle',
            'Brazilian': 'energetic, festive, social, passionate',
            'German': 'practical, quality-focused, efficient, straightforward'
        }
        
        platform_info = platform_instructions.get(target_platform, platform_instructions['tiktok'])
        cultural_info = cultural_contexts.get(target_culture, 'universal appeal')
        
        prompt = f"""
        You are an expert copywriter specializing in short-form video advertisements for {target_culture} audiences.
        
        Create a compelling ad script for:
        
        Product: {product_name}
        Description: {product_description}
        Target Culture: {target_culture} ({cultural_info})
        Platform: {target_platform}
        Duration: {platform_info['duration']}
        Tone: {platform_info['tone']}
        Format: {platform_info['format']}
        Hook Style: {platform_info['hook_style']}
        
        IMPORTANT CULTURAL GUIDELINES:
        - Be culturally sensitive and avoid stereotypes
        - Use appropriate cultural references and values
        - Consider local language patterns and communication styles
        - Ensure the message resonates with the target culture's values and preferences
        
        Generate a complete script structure in JSON format with the following fields:
        {{
            "hook": "First 3 seconds - must grab attention immediately",
            "body": "Main content - showcase product benefits in culturally relevant way",
            "cta": "Call to action - clear and compelling",
            "voiceover_text": "Complete text for voiceover (readable in {platform_info['duration']})",
            "image_prompts": [
                "Detailed description for scene 1 visual generation",
                "Detailed description for scene 2 visual generation",
                "Detailed description for scene 3 visual generation"
            ],
            "on_screen_text": {{
                "hook_text": "Text overlay for hook (optional)",
                "cta_text": "Text overlay for call to action"
            }},
            "cultural_elements": ["List of cultural elements incorporated"],
            "estimated_duration": "Estimated video duration in seconds"
        }}
        
        Ensure the script is:
        1. Culturally authentic and respectful
        2. Optimized for the platform's format and audience
        3. Engaging and memorable
        4. Clear about the product's value proposition
        5. Appropriate length for the specified duration
        
        Return ONLY valid JSON without any additional text or explanation.
        """
        
        try:
            # Try OpenAI first since Groq models are decommissioned
            if self.openai_client:
                try:
                    response = self.openai.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=[
                            {"role": "system", "content": "You are an expert advertising copywriter."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                        max_tokens=2000
                    )
                    script_content = response.choices[0].message.content.strip()
                except Exception as openai_error:
                    print(f"OpenAI API error: {str(openai_error)}")
                    # Try Groq as fallback
                    if self.groq_client:
                        try:
                            response = self.groq_client.chat.completions.create(
                               model="llama-3.3-70b-versatile",
                                messages=[
                                    {"role": "system", "content": "You are an expert advertising copywriter."},
                                    {"role": "user", "content": prompt}
                                ],
                                temperature=0.7,
                                max_tokens=2000
                            )
                            script_content = response.choices[0].message.content.strip()
                        except Exception as groq_error:
                            print(f"Groq API error: {str(groq_error)}")
                            raise Exception("Both OpenAI and Groq APIs failed")
                    else:
                        raise Exception("OpenAI API failed and no Groq fallback available")
                
            # Fallback to Groq if OpenAI is not configured
            elif self.groq_client:
                try:
                    response = self.groq_client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {"role": "system", "content": "You are an expert advertising copywriter."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                        max_tokens=2000
                    )
                    script_content = response.choices[0].message.content.strip()
                except Exception as groq_error:
                    print(f"Groq API error: {str(groq_error)}")
                    raise Exception("Groq API failed and no OpenAI fallback available")
            else:
                raise Exception("No LLM API configured")
            
            # Parse and validate JSON
            try:
                script_data = json.loads(script_content)
                
                # Validate required fields
                required_fields = ['hook', 'body', 'cta', 'voiceover_text', 'image_prompts']
                for field in required_fields:
                    if field not in script_data:
                        raise ValueError(f"Missing required field: {field}")
                
                return script_data
                
            except json.JSONDecodeError:
                # Try to extract JSON from the response
                import re
                json_match = re.search(r'\{.*\}', script_content, re.DOTALL)
                if json_match:
                    script_data = json.loads(json_match.group())
                    return script_data
                else:
                    raise ValueError("Could not parse valid JSON from LLM response")
                    
        except Exception as e:
            print(f"Script generation error: {str(e)}")
            raise Exception(
                f"Failed to generate script using AI APIs. "
                f"Please configure OPENAI_API_KEY or GROQ_API_KEY in your .env file. "
                f"Error: {str(e)}"
            )
