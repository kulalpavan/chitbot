import os
import torch
from transformers import GPT2LMHeadModel, GPT2Tokenizer

class ChatBot:
    def __init__(self):
        self.model_name = "gpt2"
        self.cache_dir = os.path.join(os.path.dirname(__file__), "models")
        os.makedirs(self.cache_dir, exist_ok=True)
        
        print("Initializing chatbot...")
        print(f"Loading model from {self.cache_dir}...")
        
        self.tokenizer = GPT2Tokenizer.from_pretrained(
            self.model_name, 
            cache_dir=self.cache_dir,
            padding_side='left'
        )
        
        self.model = GPT2LMHeadModel.from_pretrained(
            self.model_name,
            cache_dir=self.cache_dir
        )
        
        # Set the padding token to be the EOS token
        self.tokenizer.pad_token = self.tokenizer.eos_token
        
        print("Model loaded successfully!")
    
    def generate_response(self, prompt, max_length=150):
        # Format the prompt
        formatted_prompt = f"Human: {prompt}\nAssistant: "
        
        # Encode the prompt
        inputs = self.tokenizer.encode(
            formatted_prompt, 
            return_tensors='pt',
            padding=True
        )
        
        # Create attention mask
        attention_mask = torch.ones_like(inputs)
        
        # Generate response
        outputs = self.model.generate(
            inputs,
            attention_mask=attention_mask,
            max_length=max_length,
            num_return_sequences=1,
            pad_token_id=self.tokenizer.eos_token_id,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            top_k=40,
            no_repeat_ngram_size=3,
            num_beams=3,
            length_penalty=1.0,
            early_stopping=True
        )
        
        # Decode the response
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Extract just the Assistant's response
        try:
            response = response.split("Assistant: ")[1].strip()
        except IndexError:
            response = response.split("Human: ")[0].strip()
        
        return response

def test_chat():
    try:
        # Initialize the chatbot
        chatbot = ChatBot()
        
        # Test prompts
        test_prompts = [
            "Hi! How are you doing today?",
            "What is Python and why is it popular?",
            "Can you help me write a simple function that adds two numbers?",
            "Tell me a short joke about programming."
        ]
        
        # Test each prompt
        for prompt in test_prompts:
            print(f"\nHuman: {prompt}")
            response = chatbot.generate_response(prompt)
            print(f"Assistant: {response}")
            print("-" * 50)
            
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_chat()
