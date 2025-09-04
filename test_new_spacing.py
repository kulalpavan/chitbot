from chitapp.service.ai_processor import AIProcessor

def test_fix_spacing():
    processor = AIProcessor()
    
    # Test cases
    test_cases = [
        "Hey!👋Nicetomeetyou.WhatcanIhelpyouwithtoday?",
        "Howareyoudoing?Iamhavingagreatday!",
        "IamChitBot!Ilovehelpingpeople.",
        "Thanksforasking!😊Iamexcitedtochatwithyou.",
    ]
    
    print("Testing spacing fixes:")
    print("-" * 50)
    for text in test_cases:
        fixed = processor.fix_spacing(text)
        print(f"Original: {text}")
        print(f"Fixed   : {fixed}")
        print("-" * 50)

if __name__ == "__main__":
    test_fix_spacing()
