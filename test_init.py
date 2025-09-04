import sys
print("Python path:", sys.path)

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM
    print("Transformers package loaded successfully")
except Exception as e:
    print("Error loading transformers:", e)

try:
    import torch
    print("PyTorch loaded successfully")
except Exception as e:
    print("Error loading PyTorch:", e)

try:
    from chitapp.service.language_models import LanguageModelService
    print("LanguageModelService loaded successfully")
    service = LanguageModelService()
    print("LanguageModelService initialized successfully")
except Exception as e:
    print("Error:", e)
