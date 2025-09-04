from transformers import AutoTokenizer, AutoModelForCausalLM

def test_dialogpt():
    try:
        # Initialize the model
        print("Loading DialoGPT model...")
        model_name = "microsoft/DialoGPT-small"
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(model_name)
        
        # Test a simple query
        query = "Write a Python hello world program"
        print(f"\nTesting query: {query}")
        
        # Encode and generate
        inputs = tokenizer.encode(query + tokenizer.eos_token, return_tensors='pt')
        outputs = model.generate(
            inputs, 
            max_length=100,
            pad_token_id=tokenizer.eos_token_id,
            no_repeat_ngram_size=3,
            do_sample=True,
            top_k=50,
            top_p=0.95
        )
        
        # Decode and print response
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print("\nResponse:", response)
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_dialogpt()
