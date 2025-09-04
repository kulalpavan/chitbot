import unittest
from chitapp.service.ai_processor import AIProcessor

class TestWordSplit(unittest.TestCase):
    """Test splitting words individually."""
    
    def setUp(self):
        self.processor = AIProcessor()
    
    def test_individual_words(self):
        """Test individual word splits."""
        cases = {
            'Nicetomeetyou': 'Nice to meet you',
            'howareyou': 'How are you',
            'WhatcanIhelp': 'What can I help',
            'helpyouwith': 'help you with',
            'today': 'today',
            'Imglad': "I'm glad",
            'toHelp': 'to Help'
        }
        for input_text, expected in cases.items():
            result = ' '.join(self.processor.find_best_split(input_text))
            self.assertEqual(result, expected)
