"""
Test script to check available Gemini models and API connectivity
"""

import os
from dotenv import load_dotenv
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("Error: GEMINI_API_KEY not found in .env file")
    exit(1)

print(f"API Key found: {api_key[:10]}...")
print("\nConfiguring Gemini API...")
genai.configure(api_key=api_key)

print("\nListing available models...")
try:
    models = list(genai.list_models())
    print(f"\nFound {len(models)} total models")
    
    # Filter models that support generateContent
    generate_models = [m for m in models if 'generateContent' in m.supported_generation_methods]
    print(f"Found {len(generate_models)} models with generateContent support:\n")
    
    for i, model in enumerate(generate_models[:10], 1):  # Show first 10
        print(f"{i}. {model.name}")
        print(f"   Display name: {model.display_name}")
        print(f"   Description: {model.description[:100] if model.description else 'N/A'}...")
        print()
    
    # Try to use the first available model
    if generate_models:
        test_model_name = generate_models[0].name.split('/')[-1]
        print(f"\nTesting model: {test_model_name}")
        try:
            model = genai.GenerativeModel(test_model_name)
            response = model.generate_content("Say 'Hello' in one word.")
            print(f"[OK] Model works! Response: {response.text}")
            print(f"\n[OK] Recommended model name to use: '{test_model_name}'")
        except Exception as e:
            print(f"[ERROR] Model test failed: {e}")
    else:
        print("\n[ERROR] No models with generateContent support found")
        
except Exception as e:
    print(f"\n[ERROR] Error listing models: {e}")
    print("\nTrying direct model access...")
    try:
        model = genai.GenerativeModel('gemini-pro')
        response = model.generate_content("Hello")
        print(f"[OK] Direct access to 'gemini-pro' works! Response: {response.text[:50]}")
    except Exception as e2:
        print(f"[ERROR] Direct access failed: {e2}")
