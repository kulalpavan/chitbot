# -*- coding: utf-8 -*-
from chitapp.service.ai_processor import AIProcessor

processor = AIProcessor()

# Test different types of responses
test_inputs = [
    "hello",  # Quick response
    "1+2",    # Calculation
    "what is python",  # Search
    "asdfqwerty",  # Unknown input
]

print("Testing different response types:\n")
for input_text in test_inputs:
    print(f"Input: {input_text}")
    result = processor.process_query(input_text)
    print(f"Response: {result['response']}\n")
