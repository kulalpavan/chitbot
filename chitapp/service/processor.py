"""AI Processor for chat interactions."""

"""AI Processor for text processing and language model interaction."""
import re
import math
import logging
import torch
import nltk
from nltk import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from typing import Dict, Optional, Any
from deep_translator import GoogleTranslator
from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer
from sklearn.feature_extraction.text import TfidfVectorizer
from .search_engine import SearchEngine
from .language_detector import LanguageDetector
from .calculator import Calculator
from .language_models import LanguageModelService

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')
    nltk.download('wordnet')

logger = logging.getLogger(__name__)

class AIProcessor:
    """AI Processor class for handling chat messages."""
    
    def __init__(self):
        """Initialize services."""
        self.search_engine = SearchEngine()
        self.language_detector = LanguageDetector()
        self.calculator = Calculator()
        self.language_models = LanguageModelService()
        self._init_templates()
        self._init_nlp()

    def _init_templates(self):
        """Initialize code templates."""
        self.templates = {
            'python': {
                'basics': '''# Python basics example
print("Hello, World!")  # Simple print statement
x = 42                  # Variable assignment
name = "Python"         # String variable
numbers = [1, 2, 3]     # List
''',
                'functions': '''# Function definition in Python
def greet(name):
    """Simple greeting function"""
    return f"Hello, {name}!"

# Function with multiple parameters and type hints
def calculate_area(length: float, width: float) -> float:
    """Calculate area of a rectangle"""
    return length * width
''',
                'classes': '''# Class definition in Python
class Person:
    def __init__(self, name, age):
        self.name = name
        self.age = age
    
    def greet(self):
        return f"Hello, my name is {self.name} and I'm {self.age} years old."
''',
                'loops': '''# Python loop examples
# For loop
for i in range(5):
    print(i)

# While loop
count = 0
while count < 5:
    print(count)
    count += 1

# List comprehension
squares = [x**2 for x in range(10)]
''',
            },
            'javascript': {
                'basics': '''// JavaScript basics
console.log("Hello, World!");  // Print to console
let x = 42;                    // Variable declaration
const name = "JavaScript";     // Constant
let numbers = [1, 2, 3];      // Array
''',
                'functions': '''// Function definitions in JavaScript
// Regular function
function greet(name) {
    return `Hello, ${name}!`;
}

// Arrow function
const calculate_area = (length, width) => length * width;

// Async function
async function fetchData() {
    const response = await fetch('https://api.example.com/data');
    return await response.json();
}
''',
                'classes': '''// Class definition in JavaScript
class Person {
    constructor(name, age) {
        this.name = name;
        this.age = age;
    }
    
    greet() {
        return `Hello, my name is ${this.name} and I'm ${this.age} years old.`;
    }
}
''',
                'async': '''// Async/Await example
async function processData() {
    try {
        const data = await fetchData();
        console.log('Data:', data);
    } catch (error) {
        console.error('Error:', error);
    }
}
''',
            }
        }

    def _init_nlp(self):
        """Initialize NLP components."""
        try:
            # Initialize text generation model with specific device
            model_name = "microsoft/DialoGPT-small"  # Small model for faster responses
            logger.info(f"Loading DialoGPT model: {model_name}")
            
            # Set device to CPU for consistent performance
            device = torch.device('cpu')
            logger.info(f"Device set to use {device}")
            
            # Load tokenizer with optimization settings
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                padding_side='left',
                truncation_side='left',
                model_max_length=512  # Limit max length for faster processing
            )
            
            # Load model with optimizations
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                low_cpu_mem_usage=True,
                torch_dtype=torch.float32  # Use float32 for CPU
            ).to(device)
            
            # Set padding token
            self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Initialize text preprocessing tools
            self.lemmatizer = WordNetLemmatizer()
            self.stop_words = set(stopwords.words('english'))
            
            logger.info("NLP components initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing NLP components: {str(e)}")
            raise

    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for NLP analysis."""
        # Tokenize
        tokens = word_tokenize(text.lower())
        
        # Remove stopwords and lemmatize
        tokens = [
            self.lemmatizer.lemmatize(token)
            for token in tokens
            if token not in self.stop_words and token.isalnum()
        ]
        
        return ' '.join(tokens)

    def _analyze_intent(self, text: str) -> Dict[str, Any]:
        """Analyze the intent of the message."""
        # Preprocess text
        processed_text = self._preprocess_text(text)
        
        # Perform sentiment analysis
        sentiment = self.sentiment_analyzer(text)[0]
        
        # Define code-related keywords
        code_keywords = {
            'general': ['code', 'program', 'script', 'example', 'implement', 'create'],
            'python': ['python', 'pip', 'django', 'flask', 'pandas', 'numpy'],
            'javascript': ['javascript', 'js', 'node', 'npm', 'react', 'express'],
            'actions': ['write', 'generate', 'show', 'create', 'make'],
            'concepts': ['function', 'class', 'loop', 'array', 'list', 'dictionary', 'object']
        }
        
        # Check for specific intents
        intents = {
            'greeting': any(word in processed_text for word in ['hello', 'hi', 'hey', 'greet']),
            'farewell': any(word in processed_text for word in ['bye', 'goodbye', 'cya']),
            'question': any(word in text for word in ['?', 'what', 'how', 'why', 'when', 'where']),
            'code_request': any(word in processed_text for word in code_keywords['actions']) and 
                          any(word in processed_text for word in code_keywords['general'] + 
                              code_keywords['python'] + code_keywords['javascript'] + 
                              code_keywords['concepts']),
            'python_specific': any(word in processed_text for word in code_keywords['python']),
            'javascript_specific': any(word in processed_text for word in code_keywords['javascript']),
            'sentiment': sentiment['label'],
            'sentiment_score': sentiment['score']
        }
        
        return intents

    def _generate_code_response(self, text: str, language: str) -> str:
        """Generate a code response based on the query and language."""
        text_lower = text.lower()
        
        # Determine the coding task
        task = None
        if 'function' in text_lower or 'method' in text_lower:
            task = 'function or method implementation'
        elif 'class' in text_lower or 'object' in text_lower:
            task = 'class definition'
        elif 'loop' in text_lower or 'iteration' in text_lower:
            task = 'loop implementation'
        elif 'async' in text_lower or 'await' in text_lower:
            task = 'asynchronous programming'
        else:
            # Extract task from the query
            task = text_lower.replace('code', '').replace('generate', '').replace('write', '').strip()
            if not task:
                task = 'basic code example'

        try:
            # Try to generate code using language models
            result = self.language_models.generate_code(language, task)
            if result['code'] and not result['code'].isspace():
                return result['code']
        except Exception as e:
            logger.error(f"Code generation error: {str(e)}")

        # Fallback to templates if model generation fails
        lang_templates = self.templates.get(language, self.templates['python'])
        if 'function' in text_lower or 'method' in text_lower:
            return lang_templates['functions']
        elif 'class' in text_lower or 'object' in text_lower:
            return lang_templates['classes']
        elif 'loop' in text_lower or 'iteration' in text_lower:
            return lang_templates.get('loops', lang_templates['basics'])
        elif 'async' in text_lower or 'await' in text_lower:
            return lang_templates.get('async', lang_templates['basics'])
        else:
            return lang_templates['basics']

    def _generate_response(self, text: str, intents: Dict[str, Any]) -> str:
        """Generate a response based on the input and intents."""
        try:
            # Preprocess input text to ensure proper spacing
            text = self.fix_text_spaces(text)
            text_lower = text.lower().strip()
            
            # Quick response patterns - using explicit spacing
            responses = {
                "hi": "Hello! How can I assist you today?",
                "hello": "Hello! How can I assist you today?",
                "hey": "Hello! How can I assist you today?",
                "bye": "Goodbye! Have a great day!",
                "goodbye": "Goodbye! Have a great day!",
                "thank you": "You're welcome! Let me know if you need anything else.",
                "thanks": "You're welcome! Let me know if you need anything else.",
                "": "I'm here to help. What would you like to know?"
            }
            
            # Check for exact matches
            if text_lower.strip() in responses:
                return self.fix_text_spaces(responses[text_lower.strip()])
            
            # Check for "how are you" pattern
            if "how are you" in text_lower:
                # Use explicit spacing in response
                response = " ".join([
                    "I'm",
                    "functioning",
                    "well,",
                    "thank",
                    "you!",
                    "How",
                    "can",
                    "I",
                    "help",
                    "you?"
                ])
                return self.fix_text_spaces(response)
            
            # Preprocess and format the input text
            processed_text = self.ensure_word_spacing(text)
            formatted_input = f"User: {processed_text}\nAssistant: Let me help you with that. "
            
            # Encode the input with truncation
            input_ids = self.tokenizer.encode(
                formatted_input,
                return_tensors='pt',
                truncation=True,
                max_length=128  # Shorter context for faster response
            )
            
            # Create attention mask
            attention_mask = torch.ones(input_ids.shape, dtype=torch.long)
            
            # Generate response with optimized parameters
            outputs = self.model.generate(
                input_ids,
                attention_mask=attention_mask,
                max_length=100,  # Shorter responses
                min_length=10,   # Allow shorter responses
                do_sample=True,
                top_p=0.92,
                top_k=40,
                temperature=0.85,
                no_repeat_ngram_size=3,
                num_beams=2,     # Light beam search
                pad_token_id=self.tokenizer.eos_token_id,
                num_return_sequences=1
            )
            
            # Decode response
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Helper function for text formatting
            def format_text(text):
                # Break down concatenated words
                text = re.sub(r'(?<!^)(?<![\W])([A-Z][a-z])', r' \1', text)  # Add space before capital letters
                text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)  # Space between lower and upper case
                text = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', text)  # Space after punctuation
                text = re.sub(r"'([a-zA-Z])", r"' \1", text)  # Space after contractions
                text = re.sub(r'([a-zA-Z])([.!?])', r'\1\2 ', text)  # Space after sentence endings
                text = re.sub(r'I\s*\'m', "I'm", text)  # Fix I'm spacing
                text = re.sub(r'\s+', ' ', text.strip())  # Clean up multiple spaces
                return text

            # Extract assistant's response
            try:
                response = response.split("Assistant: ")[1].strip()
            except IndexError:
                try:
                    response = response.replace(formatted_input, "").strip()
                except:
                    response = response.split("User: ")[0].strip()
            
            # Clean up and normalize the response
            response = response.replace("Let me help you with that.", "").strip()
            
            # Break response into words and rebuild with proper spacing
            words = re.findall(r'[A-Za-z0-9\']+|[.,!?]', response)
            response = ' '.join(words)
            
            # Apply multiple passes of text formatting
            response = self.ensure_word_spacing(response)
            response = self.preprocess_text(response)
            
            # Ensure proper sentence spacing
            response = re.sub(r'([.!?])\s*([A-Za-z])', r'\1 \2', response)
            response = re.sub(r'\s*([,.!?])\s*', r'\1 ', response)
            response = re.sub(r'\s+', ' ', response)
            
            # Final spacing cleanup
            response = re.sub(r'\s+([,.!?])', r'\1', response)  # Remove space before punctuation
            response = re.sub(r'([,.!?])\s+', r'\1 ', response)  # Ensure single space after punctuation
            response = response.strip()
            
            # Verify response quality
            if not response or len(response.split()) < 3:
                if "?" in text:
                    return self.ensure_word_spacing("Let me try to help you with that. Could you please provide more details?")
                else:
                    return self.ensure_word_spacing("I understand. How can I assist you further?")
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I'm having trouble processing that. Could you try asking in a different way?"

    def format_message(self, text: str) -> str:
        """Format a message with proper spacing and punctuation."""
        if not text or not isinstance(text, str):
            return text

        # 1. Basic preprocessing
        text = text.strip()
        
        # 2. Handle contractions and special cases
        contractions = {
            r"\bI'?m\b": "I'm",
            r"\bi'?m\b": "I'm",
            r"\bIm\b": "I'm",
            r"\bim\b": "I'm",
            r"\byoure\b": "you're",
            r"\bdont\b": "don't",
            r"\bcant\b": "can't",
            r"\bwont\b": "won't",
            r"\bive\b": "I've",
            r"\bid\b": "I'd",
            r"\bhes\b": "he's",
            r"\bshes\b": "she's",
            r"\bits\b": "it's",
            r"\bthats\b": "that's",
            r"\bwhos\b": "who's",
            r"\bwheres\b": "where's"
        }
        
        for pattern, replacement in contractions.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        # 3. Split camelCase and handle word boundaries
        text = re.sub(r'(?<!^)(?=[A-Z])', ' ', text)  # Split before any capital letter
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)  # Split camelCase
        text = re.sub(r'([A-Z])([A-Z][a-z])', r'\1 \2', text)  # Split ABCD -> AB CD
        text = re.sub(r'([a-zA-Z])([0-9])', r'\1 \2', text)  # Split letter and numbers
        text = re.sub(r'([0-9])([a-zA-Z])', r'\1 \2', text)  # Split numbers and letters

        # 4. Split into tokens
        words = []
        current_word = []
        
        for char in text:
            # Skip multiple spaces
            if char.isspace() and (not current_word or words and words[-1] == ' '):
                continue

            if char.isalnum() or char == "'":
                current_word.append(char)
            else:
                if current_word:
                    words.append(''.join(current_word))
                    current_word = []
                if not char.isspace():
                    words.append(char)
                else:
                    words.append(' ')
        if current_word:
            words.append(''.join(current_word))

        # 5. Process word sequences
        result = []
        i = 0
        while i < len(words):
            word = words[i]
            
            # Special case handling
            if word.lower() == 'i' and i + 1 < len(words):
                next_word = words[i + 1].lower()
                if next_word == "m" or next_word == "'m":
                    result.append("I'm ")
                    i += 2
                    continue
                elif next_word == "am":
                    result.append("I am ")
                    i += 2
                    continue
                else:
                    result.append("I ")
                    i += 1
                    continue
            
            # Handle punctuation
            if word in '.,!?':
                if result and result[-1].endswith(' '):
                    result[-1] = result[-1].rstrip()
                result.append(word + ' ')
            # Handle contractions
            elif word.endswith("'") and i + 1 < len(words):
                if not word.lower() == "n'":  # Don't handle n't contractions here
                    result.append(word + words[i + 1] + ' ')
                    i += 1
                else:
                    result.append(word + words[i + 1])  # n't stays together
                    i += 1
            # Handle special phrases
            elif word.lower() == 'ai':
                result.append('AI ')
            elif word.lower() == 'your' and i + 1 < len(words) and words[i + 1].lower() == 'friendly':
                result.append('your friendly ')
                i += 1
            else:
                if word != ' ':  # Don't add extra space for space tokens
                    result.append(word + ' ')
            i += 1

        # 6. Join and clean up
        text = ''.join(result).strip()
        
        # 7. Final cleanup
        text = re.sub(r'\s+', ' ', text)  # Normalize spaces
        text = re.sub(r'\s+([.,!?])', r'\1', text)  # Remove space before punctuation
        text = re.sub(r'([.,!?])(?!\s)', r'\1 ', text)  # Add space after punctuation
        text = re.sub(r'\s+', ' ', text)  # Final space normalization

        # 8. Special fixes
        text = re.sub(r'(?<=\w)n\s*t\b', "n't", text)  # Fix n't contractions
        text = text.replace(" i ", " I ")  # Fix standalone i
        text = text.replace("Im ", "I'm ")  # Additional I'm fix
        text = text.replace("AI assistant", "AI assistant")  # Fix AI assistant
        
        return text.strip()

    def process_query(self, query: str, user_id: Optional[int] = None, lang: str = 'auto') -> Dict[str, Any]:
        """Process a user query using NLP and language model with web search capabilities."""
        try:
            # Basic input validation
            if not query or not isinstance(query, str):
                return {
                    'response': 'Please provide a valid message.',
                    'type': 'error',
                    'lang': 'en'
                }
            
            # Ensure we have actual text content
            query = query.strip()
            if not query:
                return {
                    'response': 'Please type a message.',
                    'type': 'error',
                    'lang': 'en'
                }
                
            # Preprocess and validate the query
            query = self.preprocess_text(query)
            if not query.strip():
                return {
                    'response': 'Your message appears to be empty. Please try again.',
                    'type': 'error',
                    'lang': 'en'
                }

            # Clean the query
            query = query.strip()
            
            # Keep track of original language
            original_lang = 'en'
            
            # Handle non-English input if needed
            if lang == 'auto' or lang != 'en':
                try:
                    detected_lang = self.language_detector.detect_language(query)
                    if detected_lang != 'en':
                        original_lang = detected_lang
                        query = GoogleTranslator(source=detected_lang, target='en').translate(query)
                except Exception as e:
                    logger.warning(f"Language detection/translation error: {str(e)}")
                    pass

            # Quick responses for common queries
            query_lower = query.lower().strip()
            
            # Helper function for text formatting
            def fix_text_spaces(text):
                # First pass: Handle contractions and common phrases
                contractions = {
                    r"I'?m": "I'm",
                    r"i'?m": "I'm",
                    r"Im\b": "I'm",
                    r"im\b": "I'm",
                    r"youre": "you're",
                    r"dont": "don't",
                    r"cant": "can't",
                    r"wont": "won't",
                }
                
                # Apply contraction fixes
                for pattern, replacement in contractions.items():
                    text = re.sub(pattern, replacement, text)
                
                # Split common concatenated phrases
                common_phrases = {
                    r"functioningwell": "functioning well",
                    r"thankyou": "thank you",
                    r"HowcanI": "How can I",
                    r"helpyou": "help you",
                    r"today\?": " today?",
                }
                
                # Apply phrase fixes
                for pattern, replacement in common_phrases.items():
                    text = re.sub(pattern, replacement, text)
                
                # Second pass: Split remaining concatenated words
                def split_words(s):
                    # Split between lowercase and uppercase
                    s = re.sub(r'([a-z])([A-Z])', r'\1 \2', s)
                    # Split between uppercase letters when second is part of new word
                    s = re.sub(r'([A-Z])([A-Z][a-z])', r'\1 \2', s)
                    # Split after punctuation
                    s = re.sub(r'([.!?,])([A-Za-z])', r'\1 \2', s)
                    # Split before punctuation if not a contraction
                    s = re.sub(r'([a-zA-Z])([.!?,])', r'\1\2 ', s)
                    return s
                
                # Apply word splitting
                text = split_words(text)
                
                # Third pass: Handle punctuation and cleanup
                # Fix spacing around commas
                text = re.sub(r'\s*,\s*', ', ', text)
                # Remove multiple punctuation
                text = re.sub(r'([.!?])\1{2,}', r'\1\1', text)
                # Ensure space after final punctuation
                text = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', text)
                # Fix I'm spacing
                text = re.sub(r'I\s+\'m', "I'm", text)
                # Join multiple punctuation properly
                text = re.sub(r'([.!?])\s+([.!?])', r'\1\2', text)
                
                # Final cleanup
                text = re.sub(r'\s+', ' ', text.strip())
                
                # Special case fixes
                text = text.replace("functioning well,thank", "functioning well, thank")
                text = text.replace("well, thank you!How", "well, thank you! How")
                
                return text

            def format_text(text):
                # First split the text into sentences
                sentences = re.split(r'([.!?])', text)
                # Process each sentence separately
                formatted_sentences = []
                for i in range(0, len(sentences), 2):
                    if i < len(sentences):
                        sentence = sentences[i]
                        # Add the punctuation back if it exists
                        if i + 1 < len(sentences):
                            sentence += sentences[i + 1]
                        if sentence.strip():
                            formatted_sentences.append(fix_text_spaces(sentence.strip()))
                
                # Join sentences with proper spacing
                result = ' '.join(formatted_sentences)
                
                # Final cleanup for any remaining issues
                result = re.sub(r'\s+', ' ', result.strip())
                result = re.sub(r'\s+([.,!?:])', r'\1', result)
                result = re.sub(r'([.,!?:])\s*([.,!?:])', r'\1 \2', result)
                
                return result

            if query_lower in ['hello', 'hi', 'hey', 'greet', 'hello!', 'hi!', 'hey!']:
                # Create greeting with enforced spacing
                greeting_parts = [
                    "Hello!", 
                    " I'm ", 
                    "ChitBot,", 
                    " your", 
                    " friendly", 
                    " AI", 
                    " assistant.", 
                    " How", 
                    " can", 
                    " I", 
                    " help", 
                    " you", 
                    " today?"
                ]
                # Join with explicit spaces and process
                greeting = ''.join(greeting_parts)
                # Apply both word spacing and preprocessing
                greeting = self.ensure_word_spacing(greeting)
                greeting = self.preprocess_text(greeting)
                
                # Verify the spacing one more time
                greeting = re.sub(r'([,.!?])\s*([A-Za-z])', r'\1 \2', greeting)
                greeting = re.sub(r'\s+', ' ', greeting)
                
                return {
                    'response': greeting,
                    'type': 'chat',
                    'lang': original_lang
                }
            elif query_lower in ['bye', 'goodbye', 'cya', 'bye!', 'goodbye!']:
                return {
                    'response': format_text("Goodbye! Feel free to come back if you have more questions."),
                    'type': 'chat',
                    'lang': original_lang
                }
            elif "how are you" in query_lower:
                # Build response with explicit spacing
                parts = [
                    "I'm ", 
                    "functioning well, ",
                    "thank you! ",
                    "How can I help you today?"
                ]
                response = ''.join(parts)
                # Apply formatting just to be safe
                response = fix_text_spaces(response)
                return {
                    'response': response,
                    'type': 'chat',
                    'lang': original_lang
                }

            # Handle web search related queries
            search_keywords = [
                'search', 'find', 'look up', 'tell me about', 'what is', 'who is',
                'where is', 'when', 'why', 'how to', 'can you search'
            ]
            
            is_search_query = any(keyword in query_lower for keyword in search_keywords)

            if is_search_query:
                # Clean up search query
                search_query = query_lower
                for keyword in search_keywords:
                    search_query = search_query.replace(keyword, '').strip()
                
                try:
                    search_results = self.search_engine.search(search_query)
                    if search_results and isinstance(search_results, str) and len(search_results.strip()) > 0:
                        # Process search results to ensure proper spacing
                        formatted_results = self.preprocess_text(search_results)
                        return {
                            'response': formatted_results,
                            'type': 'search',
                            'lang': original_lang
                        }
                except Exception as e:
                    logger.warning(f"Search error: {str(e)}")

            # Format the input for better context
            formatted_prompt = f"Human: {query}\nAssistant:"
            response = ""
            
            try:
                # Generate response with proper context
                input_ids = self.tokenizer.encode(
                    formatted_prompt,
                    return_tensors='pt',
                    truncation=True,
                    max_length=128  # Allow for context
                )
                
                attention_mask = torch.ones(input_ids.shape, dtype=torch.long)

                # Generate response with optimized parameters
                outputs = self.model.generate(
                    input_ids,
                    attention_mask=attention_mask,
                    max_length=100,    # Slightly longer for better responses
                    min_length=20,     # Ensure somewhat detailed responses
                    do_sample=True,
                    top_p=0.92,
                    temperature=0.8,
                    num_beams=1,       # No beam search for faster response
                    pad_token_id=self.tokenizer.eos_token_id,
                    no_repeat_ngram_size=2,
                    num_return_sequences=1
                )

                # Decode and clean up response
                response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
                response = response.replace(formatted_prompt, "").strip()
                response = response.replace("Human:", "").replace("Assistant:", "").strip()

                # Fix common spacing issues
                response = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', response)  # Add space after punctuation
                response = re.sub(r'([a-zA-Z])([.!?])', r'\1\2 ', response)  # Add space after ending punctuation
                response = re.sub(r'\s+', ' ', response)  # Remove multiple spaces
                response = re.sub(r'([a-z])([A-Z])', r'\1 \2', response)  # Add space between words
                response = re.sub(r"'([a-zA-Z])", r"' \1", response)  # Add space after contractions
                
                # Clean up any remaining spacing issues
                words = response.split()
                response = ' '.join(words)

            except Exception as e:
                logger.error(f"Error generating response: {str(e)}")
                response = "I apologize, but I had trouble processing that. Could you rephrase your question?"
            
            # Ensure response quality
            if not response or len(response.split()) < 3:
                response = "I understand your question. How can I help you with that?"

            # Translate response back if needed
            if original_lang != 'en':
                try:
                    response = GoogleTranslator(source='en', target=original_lang).translate(response)
                except Exception as e:
                    logger.warning(f"Translation back error: {str(e)}")

            return {
                'response': response,
                'type': 'chat',
                'lang': original_lang
            }

        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            error_msg = " ".join([
                "I apologize,",
                "but I encountered an error.",
                "Could you try again?"
            ])
            return {
                'response': self.preprocess_text(error_msg),
                'type': 'error',
                'lang': 'en'
            }
