import unittest
from chitapp.service.ai_processor import AIProcessor

class TestSpacingFinal(unittest.TestCase):
    """Test the final version of fix_spacing method."""
    
    def setUp(self):
        self.processor = AIProcessor()
        
    def test_basic_spacing(self):
        """Test basic word spacing."""
        self.assertEqual(
            self.processor.fix_spacing("Hey!👋Nicetomeetyou.WhatcanIhelpyouwithtoday?"),
            "Hey! 👋 Nice to meet you. What can I help you with today?"
        )
        
    def test_greetings(self):
        """Test common greeting patterns."""
        test_cases = {
            "Howareyou?": "How are you?",
            "IamgoodthanksforAsking": "I am good thanks for Asking",
            "Nicetomeetyou!": "Nice to meet you!",
            "WhatcanIhelpyouwith?": "What can I help you with?"
        }
        for input_text, expected in test_cases.items():
            self.assertEqual(self.processor.fix_spacing(input_text), expected)
            
    def test_contractions(self):
        """Test contractions handling."""
        test_cases = {
            "ImgladtoHelpyou": "I'm glad to Help you",
            "Illbehereifyouneedme": "I'll be here if you need me"
        }
        for input_text, expected in test_cases.items():
            self.assertEqual(self.processor.fix_spacing(input_text), expected)
            
    def test_emoji_spacing(self):
        """Test emoji spacing."""
        test_cases = {
            "Hi!👋Howareyou?": "Hi! 👋 How are you?",
            "Gladtohelp!😊Whatelsecaniassistwith?": "Glad to help! 😊 What else can i assist with?"
        }
        for input_text, expected in test_cases.items():
            self.assertEqual(self.processor.fix_spacing(input_text), expected)
            
    def test_punctuation_spacing(self):
        """Test punctuation spacing."""
        test_cases = {
            "Hello.How.Are.You?": "Hello. How. Are. You?",
            "Great!Thanks!See.You.Later": "Great! Thanks! See. You. Later"
        }
        for input_text, expected in test_cases.items():
            self.assertEqual(self.processor.fix_spacing(input_text), expected)

if __name__ == '__main__':
    unittest.main()
