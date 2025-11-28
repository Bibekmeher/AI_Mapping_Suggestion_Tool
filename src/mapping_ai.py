"""
SAP CPI Message Mapping AI Model (Using FREE Hugging Face Models)
NO API KEY REQUIRED - Runs locally on your computer
"""

import json
import re
import os
from typing import Dict, List, Tuple
from difflib import SequenceMatcher

# Try to import transformers (Hugging Face)
try:
    from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
    import torch
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False
    print("⚠️  Hugging Face not installed. Install with: pip install transformers torch")


class SAPCPIMappingAI:
    """AI Model for SAP CPI Message Mapping (FREE - Uses Hugging Face models locally)"""
    
    def __init__(self, model_name: str = "microsoft/phi-2"):
        """
        Initialize with a free Hugging Face model
        
        Available models (all FREE):
        - "microsoft/phi-2" (2.7B params, BEST quality, ~5GB)
        - "distilgpt2" (82M params, fastest, ~250MB)
        - "gpt2" (124M params, good balance, ~500MB)
        - "gpt2-medium" (355M params, better quality, ~1.5GB)
        """
        self.training_examples = []
        self.model_name = model_name
        
        if not HF_AVAILABLE:
            print("❌ Hugging Face transformers not installed!")
            print("📦 Install with: pip install transformers torch")
            print("⚡ Using rule-based fallback mode...")
            self.model = None
            self.use_ai = False
            return
        
        try:
            print(f"📥 Loading model: {model_name}")
            print("⏳ First time will download model (may take a few minutes)...")
            print("💾 Model will be cached for future use")
            
            # Check if CUDA is available
            device = 0 if torch.cuda.is_available() else -1
            if device == 0:
                print("🚀 Using GPU acceleration")
            else:
                print("💻 Using CPU (slower but works fine)")
            
            # Load model with specific configuration for code generation
            if "phi" in model_name.lower():
                # Phi models are better for technical tasks
                self.model = pipeline(
                    "text-generation",
                    model=model_name,
                    torch_dtype=torch.float16 if device == 0 else torch.float32,
                    device=device,
                    trust_remote_code=True
                )
            else:
                # GPT-2 models
                self.model = pipeline(
                    "text-generation",
                    model=model_name,
                    device=device
                )
            
            self.use_ai = True
            print("✅ Model loaded successfully!")
            print(f"✅ Using: {model_name}")
            
        except Exception as e:
            print(f"⚠️  Could not load AI model: {e}")
            print("⚡ Using rule-based fallback mode...")
            self.model = None
            self.use_ai = False
    
    def add_training_example(self, input_payload: str, output_payload: str, 
                           mapping_logic: str = None):
        """Add a training example"""
        self.training_examples.append({
            'input': input_payload,
            'output': output_payload,
            'mapping': mapping_logic
        })
    
    def load_training_data(self, filepath: str):
        """Load training examples from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
            for example in data:
                self.add_training_example(
                    example['input'],
                    example['output'],
                    example.get('mapping')
                )
    
    def _extract_field_paths(self, payload: str) -> List[str]:
        """Extract field paths from payload"""
        paths = []
        try:
            if payload.strip().startswith('{'):
                data = json.loads(payload)
                paths = self._extract_json_paths(data)
            else:
                paths = re.findall(r'<([^/>]+)>', payload)
        except:
            pass
        return paths
    
    def _extract_json_paths(self, obj, prefix: str = '$') -> List[str]:
        """Recursively extract JSON paths"""
        paths = []
        if isinstance(obj, dict):
            for key, value in obj.items():
                path = f"{prefix}.{key}"
                paths.append(path)
                if isinstance(value, (dict, list)):
                    paths.extend(self._extract_json_paths(value, path))
        elif isinstance(obj, list) and obj:
            paths.extend(self._extract_json_paths(obj[0], f"{prefix}[0]"))
        return paths
    
    def _generate_with_ai(self, prompt: str) -> str:
        """Generate response using AI model"""
        if not self.use_ai or not self.model:
            return None
        
        try:
            # Generate with the model
            result = self.model(
                prompt,
                max_new_tokens=1500,
                num_return_sequences=1,
                temperature=0.3,
                do_sample=True,
                pad_token_id=self.model.tokenizer.eos_token_id
            )
            
            generated_text = result[0]['generated_text']
            # Remove the prompt from the output
            response = generated_text[len(prompt):].strip()
            return response
            
        except Exception as e:
            print(f"⚠️  AI generation failed: {e}")
            return None
    
    def _generate_rule_based(self, input_paths: List[str], output_paths: List[str]) -> str:
        """Generate mapping using rule-based approach (fallback)"""
        result = []
        result.append("SAP CPI MESSAGE MAPPING SUGGESTIONS (Rule-Based)")
        result.append("=" * 80)
        result.append("")
        result.append("1. FIELD MAPPINGS")
        result.append("-" * 80)
        
        # Simple field matching
        for i, out_field in enumerate(output_paths[:10], 1):
            out_name = out_field.split('.')[-1].lower()
            best_match = None
            best_score = 0
            
            for in_field in input_paths:
                in_name = in_field.split('.')[-1].lower()
                score = SequenceMatcher(None, in_name, out_name).ratio()
                if score > best_score:
                    best_score = score
                    best_match = in_field
            
            if best_match and best_score > 0.4:
                result.append(f"{i}. {out_field} = {best_match}")
        
        result.append("")
        result.append("2. GROOVY SCRIPT TEMPLATE")
        result.append("-" * 80)
        result.append("def Message processData(Message message) {")
        result.append("    def body = message.getBody(String)")
        result.append("    def input = new groovy.json.JsonSlurper().parseText(body)")
        result.append("    def output = [:]")
        result.append("    ")
        result.append("    // Add your mappings here")
        result.append("    ")
        result.append("    message.setBody(groovy.json.JsonOutput.toJson(output))")
        result.append("    return message")
        result.append("}")
        
        return "\n".join(result)
    
    def generate_mapping(self, input_payload: str, output_payload: str,
                        include_examples: bool = True) -> Dict:
        """Generate mapping suggestions"""
        
        input_paths = self._extract_field_paths(input_payload)
        output_paths = self._extract_field_paths(output_payload)
        
        # Build prompt for AI
        prompt = f"""Task: Generate SAP CPI message mapping for the following payloads.

Input Payload Fields:
{', '.join(input_paths[:10])}

Output Payload Fields:
{', '.join(output_paths[:10])}

Provide:
1. Field mappings (which input field maps to which output field)
2. JSONPath expressions
3. Required transformations (concat, split, format)
4. Groovy script for SAP CPI

Mapping Suggestions:
"""

        # Try AI generation first
        mapping_text = None
        if self.use_ai:
            print("🤖 Generating mapping with AI...")
            mapping_text = self._generate_with_ai(prompt)
        
        # Fallback to rule-based if AI fails
        if not mapping_text:
            print("📋 Using rule-based mapping generation...")
            mapping_text = self._generate_rule_based(input_paths, output_paths)
        
        return {
            'mapping_suggestion': mapping_text,
            'input_fields': input_paths,
            'output_fields': output_paths,
            'model_used': self.model_name if self.use_ai else 'rule-based',
            'has_examples': False
        }
    
    def export_mapping(self, mapping_result: Dict, filepath: str):
        """Export mapping suggestion to file"""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("SAP CPI MAPPING SUGGESTION\n")
            f.write(f"Generated by: {mapping_result['model_used']}\n")
            f.write("="*80 + "\n\n")
            f.write(mapping_result['mapping_suggestion'])
            f.write("\n\n" + "="*80 + "\n")
            f.write(f"Input Fields: {len(mapping_result['input_fields'])}\n")
            f.write(f"Output Fields: {len(mapping_result['output_fields'])}\n")
            f.write("="*80 + "\n")


# Alternative: Using Hugging Face Inference API (FREE, cloud-based, no download)
class SAPCPIMappingAI_HF_API:
    """
    Uses Hugging Face Inference API (FREE, no download needed)
    Requires: pip install huggingface-hub
    """
    
    def __init__(self):
        try:
            from huggingface_hub import InferenceClient
            self.client = InferenceClient()
            self.model = "mistralai/Mistral-7B-Instruct-v0.2"  # FREE API
            print("✅ Using Hugging Face Inference API (FREE)")
            print("✅ No download needed - runs in cloud")
            self.use_api = True
        except ImportError:
            print("⚠️  Install: pip install huggingface-hub")
            self.use_api = False
    
    def generate_mapping(self, input_payload: str, output_payload: str) -> Dict:
        """Generate mapping using HF API"""
        if not self.use_api:
            raise Exception("Hugging Face Hub not installed")
        
        prompt = f"""Generate SAP CPI message mapping.

Input: {input_payload[:200]}...
Output: {output_payload[:200]}...

Provide field mappings, JSONPath, and Groovy script."""

        try:
            response = self.client.text_generation(
                prompt,
                model=self.model,
                max_new_tokens=1000
            )
            
            return {
                'mapping_suggestion': response,
                'model_used': 'huggingface-api-mistral-7b'
            }
        except Exception as e:
            raise Exception(f"HF API Error: {e}")