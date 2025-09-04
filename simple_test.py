from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
import os

def init_model():
    print("Initializing model...")
    
    # Use microsoft/DialoGPT-small which is much smaller and faster
    model_name = "microsoft/DialoGPT-small"
    cache_dir = os.path.join(os.path.dirname(__file__), "models")
    os.makedirs(cache_dir, exist_ok=True)
    
    try:
        print(f"Loading tokenizer from {model_name}...")
        tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            local_files_only=False
        )
        
        print(f"Loading model from {model_name}...")
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            local_files_only=False
        )
        
        return model, tokenizer
        
    except Exception as e:
        print(f"Error loading model: {str(e)}")
        raise

def generate_response(model, tokenizer, user_input, max_length=100):
    try:
        # Encode the input
        new_user_input_ids = tokenizer.encode(
            user_input + tokenizer.eos_token,
            return_tensors='pt'
        )

        # Generate response
        chat_history_ids = model.generate(
            new_user_input_ids,
            max_length=max_length,
            pad_token_id=tokenizer.eos_token_id,
            no_repeat_ngram_size=3,
            do_sample=True,
            top_k=50,
            top_p=0.95,
            temperature=0.7
        )

        # Decode the response
        response = tokenizer.decode(
            chat_history_ids[:, new_user_input_ids.shape[-1]:][0],
            skip_special_tokens=True
        )
        
        return response.strip()
        
    except Exception as e:
        print(f"Error generating response: {str(e)}")
        return "I apologize, but I encountered an error generating a response."

def main():
    try:
        # Initialize model and tokenizer
        model, tokenizer = init_model()
        
        # Test prompts
        test_prompts = [
            "Hello! How are you?",
            "What is Python?",
            "Tell me a joke"
        ]
        
        # Generate responses
        print("\nTesting responses:")
        print("-" * 50)
        
        for prompt in test_prompts:
            print(f"\nUser: {prompt}")
            response = generate_response(model, tokenizer, prompt)
            print(f"Bot: {response}")
            print("-" * 50)
            
    except Exception as e:
        print(f"\nFatal error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
