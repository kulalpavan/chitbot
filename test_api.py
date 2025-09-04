import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Get the API key
api_key = os.getenv('OPENAI_API_KEY')
print(f"API Key starts with: {api_key[:7]}...")  # Only print first few characters for security

try:
    # Initialize the client
    client = OpenAI()
    
    # Try a simple completion
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "user", "content": "Say hello!"}
        ]
    )
    
    print("Success! Response:", response.choices[0].message.content)
except Exception as e:
    print(f"Error: {str(e)}")
