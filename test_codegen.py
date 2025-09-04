from transformers import AutoTokenizer, AutoModelForCausalLM

def test_code_generation():
    try:
        # Initialize the model
        print("Loading CodeGen model...")
        model_name = "Salesforce/codegen-350M-mono"
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(model_name)
        
        # Test a simple query
        prompt = "# Python code to print hello world\n\n"
        print(f"\nPrompt:\n{prompt}")
        
        # Generate code
        inputs = tokenizer.encode(prompt, return_tensors='pt')
        outputs = model.generate(
            inputs,
            max_length=100,
            do_sample=True,
            top_p=0.95,
            top_k=50,
            num_return_sequences=1,
            pad_token_id=tokenizer.eos_token_id
        )
        
        # Get the generated code
        generated_code = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print("\nGenerated Code:")
        print(generated_code)
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_code_generation()
