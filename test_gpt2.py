import os
import torch
from transformers import GPT2LMHeadModel, GPT2Tokenizer

def test_chat():
    try:
        # Initialize the model (using the smallest GPT2 model)
        print("Loading GPT2 model...")
        model_name = "gpt2"  # Smallest GPT2 model
        cache_dir = os.path.join(os.path.dirname(__file__), "models")
        os.makedirs(cache_dir, exist_ok=True)
        
        print(f"Loading model from {cache_dir}...")
        print("Downloading/loading tokenizer...")
        
        tokenizer = GPT2Tokenizer.from_pretrained(model_name, 
                                                     cache_dir=cache_dir,
                                                     local_files_only=False,
                                                     use_fast=True)
            
        print("Downloading/loading model...")
        model = GPT2LMHeadModel.from_pretrained(model_name,
                                               cache_dir=cache_dir,
                                               local_files_only=False)
        
        # Test prompts
        prompts = [
            "Human: Hello, how are you?\nAssistant: ",
            "Human: What is Python programming language?\nAssistant: Python is ",
            "Human: Write a simple Python function that adds two numbers.\nAssistant: Here's a simple function that adds two numbers:\n\ndef "
        ]
        
        for prompt in prompts:
            print(f"\nPrompt: {prompt}")
            inputs = tokenizer.encode(prompt, return_tensors='pt')
            # Create attention mask
            attention_mask = torch.ones_like(inputs)
            outputs = model.generate(
                inputs,
                attention_mask=attention_mask,
                max_length=150,
                num_return_sequences=1,
                pad_token_id=tokenizer.eos_token_id,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                top_k=40,
                no_repeat_ngram_size=3,
                num_beams=3,
                length_penalty=1.5
            )
            response = tokenizer.decode(outputs[0], skip_special_tokens=True)
            print(f"Response: {response}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_chat()
