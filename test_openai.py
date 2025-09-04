from chitapp.service.language_models import LanguageModelService

def test_chat():
    try:
        print("Initializing language model service...")
        lm_service = LanguageModelService()
        
        print("\nTesting chat response...")
        chat_response = lm_service.generate_chat_response("Write a hello world program in Python")
        print(f"Model used: {chat_response['model_used']}")
        print(f"Response: {chat_response['response']}")
        
        print("\nTesting code generation...")
        code_response = lm_service.generate_code("python", "print hello world")
        print(f"Model used: {code_response['model_used']}")
        print(f"Code: {code_response['code']}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_chat()
