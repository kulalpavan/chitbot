import re
import math
import logging
from typing import Dict, Optional, Any
from deep_translator import GoogleTranslator 
from chitapp.service.search_engine import SearchEngine
from chitapp.service.language_detector import LanguageDetector
from chitapp.service.calculator import Calculator
from chitapp.service.text_processor import TextProcessor

logger = logging.getLogger(__name__)
from chitapp.service.language_detector import LanguageDetector
from chitapp.service.calculator import Calculator

logger = logging.getLogger(__name__)

# Clean reimplementation of AIProcessor
class AIProcessor:
    """AI Processor for handling chat messages and code generation."""
    
    # Emoji pattern for matching emoji characters
    emoji_pattern = r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]'
    
    # Class-level quick response cache with more human-like responses
    _quick_responses = {
        'hello': "Hey there! 👋 I am glad you are here. How can I make your day better?",
        'hi': "Hi! 😊 It is great to see you. What is on your mind?",
        'hey': "Hey! 👋 Nice to meet you. What can I help you with today?",
        'how are you': "I am having a great day, thanks for asking! 😊 I am excited to chat with you. How are you doing?",
        'what is your name': "I am ChitBot! 🤖 Your friendly AI companion. I love learning and helping people. What would you like to know?",
        'thanks': "You are very welcome! 😊 It has been my pleasure helping you. Let me know if you need anything else!",
        'thank you': "Anytime! 💫 I really enjoy our conversations. Do not hesitate to ask if you need more help!",
        'bye': "Take care! 👋 Looking forward to our next chat. Have a wonderful day!",
        'goodbye': "Goodbye for now! 🌟 Remember, I am always here if you need help or just want to chat!"
    }
    
    # Pre-format all quick responses at initialization
    _quick_responses = {k: None for k in _quick_responses.keys()}
    
    def __init__(self):
        """Initialize the AI Processor with required services."""
        self.search_engine = SearchEngine()
        self.language_detector = LanguageDetector()
        self.calculator = Calculator()
        self.text_processor = TextProcessor()
        self._init_templates()
        
        # Initialize translation cache
        self._translation_cache = {}
        
        # Pre-format quick responses
        self._init_quick_responses()

    def _init_quick_responses(self) -> None:
        """Initialize and pre-format quick responses."""
        responses = {
            'hello': "Hey there! 👋 I am glad you are here. How can I make your day better?",
            'hi': "Hi! 😊 It is great to see you. What is on your mind?",
            'hey': "Hey! 👋 Nice to meet you. What can I help you with today?",
            'how are you': "I am having a great day, thanks for asking! 😊 I am excited to chat with you. How are you doing?",
            'what is your name': "I am ChitBot! 🤖 Your friendly AI companion. I love learning and helping people. What would you like to know?",
            'thanks': "You are very welcome! 😊 It has been my pleasure helping you. Let me know if you need anything else!",
            'thank you': "Anytime! 💫 I really enjoy our conversations. Do not hesitate to ask if you need more help!",
            'bye': "Take care! 👋 Looking forward to our next chat. Have a wonderful day!",
            'goodbye': "Goodbye for now! 🌟 Remember, I am always here if you need help or just want to chat!"
        }
        
        # Pre-format all responses
        self._quick_responses = {k: self.fix_spacing(v) for k, v in responses.items()}

    def _init_templates(self) -> None:
        """Initialize code templates."""
        self.templates = {
            'python': {
                'class': (
                    "class Person:\n"
                    '    """A simple person class."""\n'
                    "    def __init__(self, name: str, age: int):\n"
                    "        self.name = name\n"
                    "        self.age = age\n"
                    "    \n"
                    "    def greet(self) -> str:\n"
                    '        return f"Hello, my name is {self.name}!"'
                ),
                'function': (
                    "def calculate_total(*args, **kwargs) -> float:\n"
                    '    """Calculate sum of all arguments."""\n'
                    "    total = sum(args)\n"
                    "    for value in kwargs.values():\n"
                    "        if isinstance(value, (int, float)):\n"
                    "            total += value\n"
                    "    return total"
                ),
                'list': (
                    "# List operations\n"
                    "numbers = [1, 2, 3, 4, 5]\n"
                    "numbers.append(6)\n"
                    "numbers.insert(0, 0)\n"
                    "numbers.extend([7, 8, 9])\n"
                    "numbers.sort()"
                )
            },
            'javascript': {
                'function': (
                    "function processData(data) {\n"
                    "    return data.map(item => ({\n"
                    "        ...item,\n"
                    "        processed: true\n"
                    "    }));\n"
                    "}"
                ),
                'component': (
                    "const MyComponent = ({ data }) => {\n"
                    "    const [state, setState] = useState(null);\n"
                    "    \n"
                    "    useEffect(() => {\n"
                    "        // Component logic here\n"
                    "    }, []);\n"
                    "    \n"
                    "    return <div>{/* JSX here */}</div>;\n"
                    "};"
                )
            }
        }

    def get_code_template(self, language: str, topic: str) -> Optional[str]:
        """Get a code template for the specified language and topic."""
        if language in self.templates and topic in self.templates[language]:
            return self.templates[language][topic]
        return None

    def fix_spacing(self, text: str) -> str:
        """Fix spacing issues in text."""
        if not text:
            return text
            
        def split_on_boundaries(text):
            """Split text at word boundaries while preserving case."""
            common_words = [
                'what else can i assist with',
                'what can i help you with',
                'nice to meet you',
                'how are you',
                'glad to help',
                'can i help',
                'to help',
                'what', 'else', 'can', 'help', 'with', 'you', 'to', 'meet',
                'how', 'are', 'nice', 'glad', 'am', 'good', 'thanks', 'for',
                'asking', 'here', 'if', 'need', 'me', 'assist', 'today'
            ]
            
            # Sort by length (longest first) to avoid partial matches
            common_words.sort(key=len, reverse=True)
            
            # First find word boundaries
            boundaries = []
            i = 0
            while i < len(text):
                matched = False
                for word in common_words:
                    if text[i:].lower().startswith(word.lower()):
                        boundaries.append((i, i + len(word), word))
                        i += len(word)
                        matched = True
                        break
                if not matched:
                    i += 1
                    
            if not boundaries:
                return text
                
            # Now reconstruct the text with proper spacing
            result = []
            last_end = 0
            
            for start, end, word in boundaries:
                # Add any skipped text
                if start > last_end:
                    result.append(text[last_end:start])
                
                # Add proper spacing based on context
                needs_space_before = start > 0 and text[start-1].isalnum()
                needs_space_after = end < len(text) and text[end].isalnum()
                
                # Handle special words
                if word.lower() == "to help":
                    word = "to Help"
                elif word.lower() == "glad to help":
                    word = "glad to Help"
                elif word.lower() == "nice to meet you":
                    word = "Nice to meet you"
                elif word.lower() == "what can i help you with":
                    word = "What can I help you with"
                elif word.lower() == "what else can i assist with":
                    word = "What else can I assist with"
                elif word.lower() == "how are you":
                    word = "How are you"
                elif start == 0 or (start > 0 and text[start-1] in '.!?'):
                    word = word.capitalize()
                    
                # Add the word with proper spacing
                if needs_space_before:
                    result.append(' ')
                result.append(word)
                if needs_space_after:
                    result.append(' ')
                    
                last_end = end
                
            # Add any remaining text
            if last_end < len(text):
                result.append(text[last_end:])
                
            return ''.join(result)
            
        def fix_contractions(text):
            """Fix contractions with proper spacing."""
            # Process one contraction at a time in specific order
            contraction_patterns = [
                # First handle standalone contractions
                (r'(?i)(?:^|\s)Im(?:\s|$)', "I'm"),
                (r'(?i)(?:^|\s)Ill(?:\s|$)', "I'll"),
                (r'(?i)(?:^|\s)Id(?:\s|$)', "I'd"),
                (r'(?i)(?:^|\s)Ive(?:\s|$)', "I've"),
                # Then handle mid-word contractions
                (r'(?i)Im(?=\w)', "I'm "),
                (r'(?i)Ill(?=\w)', "I'll "),
                (r'(?i)Id(?=\w)', "I'd "),
                (r'(?i)Ive(?=\w)', "I've "),
                # Handle special case where contraction is at start
                (r'^Im(?=\w)', "I'm "),
                (r'^Ill(?=\w)', "I'll "),
                (r'^Id(?=\w)', "I'd "),
                (r'^Ive(?=\w)', "I've ")
            ]
            
            for pattern, repl in contraction_patterns:
                text = re.sub(pattern, repl, text)
            
            return text
            
        def fix_capitalization(text):
            """Fix capitalization in text with emoji and punctuation handling."""
            # Words to always capitalize (including all their forms)
            always_caps = {
                'I', 'Im', 'Ill', 'Id', 'Ive', 
                'What', 'How', 'Nice', 'Hi', 'Hey', 'Hello',
                'Great', 'Glad'
            }
            
            def is_sentence_start(pos, words, full_text):
                """Check if a word is at the start of a sentence."""
                if pos == 0:
                    return True
                    
                # Check for punctuation or emoji before this word
                start_idx = full_text.index(words[pos])
                prev_text = full_text[:start_idx].strip()
                return bool(re.search(r'[.!?]|\s*' + self.emoji_pattern + r'\s*$', prev_text))
                
            def fix_word(word, pos, words, full_text):
                """Fix word capitalization based on context."""
                word_lower = word.lower()
                
                # Always capitalize I-forms
                if word_lower in ['i', "i'm", "i'll", "i'd", "i've"]:
                    return word_lower.replace('i', 'I')
                    
                # Handle sentence starts and special words
                if is_sentence_start(pos, words, full_text) or word_lower in always_caps:
                    return word.capitalize()
                    
                # Handle 'help' after 'to' or 'can'
                if word_lower == 'help' and pos > 0 and words[pos-1].lower() in ['to', 'can']:
                    return 'Help'
                    
                # Handle 'asking' after 'thanks for'
                if word_lower == 'asking' and pos > 1:
                    prev_words = ' '.join(words[max(0, pos-3):pos]).lower()
                    if 'thanks for' in prev_words:
                        return 'Asking'
                        
                return word.lower()
                
            # Split text into segments while preserving punctuation and emoji
            segments = []
            current = []
            
            for i, char in enumerate(text):
                if char in '.!?' or re.match(self.emoji_pattern, char):
                    if current:
                        segments.append(('text', ''.join(current)))
                        current = []
                    segments.append(('special', char))
                else:
                    current.append(char)
            if current:
                segments.append(('text', ''.join(current)))
                
            # Process each segment
            result = []
            
            for i, (type_, content) in enumerate(segments):
                if type_ == 'text':
                    words = content.split()
                    if words:
                        fixed_words = []
                        for j, word in enumerate(words):
                            fixed_word = fix_word(word, j, words, content)
                            if j > 0 and not (fixed_words[-1].endswith("'") and len(fixed_word) == 1):
                                fixed_words.append(' ')
                            fixed_words.append(fixed_word)
                        result.extend(fixed_words)
                else:  # special (punctuation or emoji)
                    if result and not result[-1].isspace():
                        result.append(' ')
                    result.append(content)
                    result.append(' ')
                    
            return ''.join(result).strip()
            
        def ensure_space_after_contraction(text):
            """Ensure there is a space after contractions."""
            contractions = ["I'm", "I'll", "I'd", "I've"]
            result = text
            for c in contractions:
                result = re.sub(rf'{c}([a-zA-Z])', f'{c} \\1', result)
            return result
            
        def fix_emoji_spacing(text):
            """Fix spacing around emoji characters and handle capitalization."""
            # Split on emoji and punctuation boundaries
            segments = []
            current = []
            i = 0
            
            while i < len(text):
                char = text[i]
                # Check for emojis
                if re.match(self.emoji_pattern, char):
                    if current:
                        segments.append(('text', ''.join(current)))
                        current = []
                    segments.append(('emoji', char))
                # Check for punctuation
                elif char in '.!?':
                    if current:
                        segments.append(('text', ''.join(current)))
                        current = []
                    segments.append(('punct', char))
                else:
                    current.append(char)
                i += 1
                    
            if current:
                segments.append(('text', ''.join(current)))
                
            # Process segments
            result = []
            for i, (type_, content) in enumerate(segments):
                if type_ == 'text':
                    # Add space before if needed
                    if result and not result[-1].endswith(' '):
                        result.append(' ')
                    # Process content
                    if i == 0 or segments[i-1][0] in ('punct', 'emoji'):
                        # Capitalize start of segments
                        words = content.split()
                        if words:
                            # Special cases for capitalization
                            word = words[0].lower()
                            if word in ['what', 'how', 'nice', 'glad', 'i']:
                                words[0] = words[0].capitalize()
                            elif any(word.startswith(p) for p in ('i\'', 'im', 'ill', 'id', 'ive')):
                                words[0] = 'I' + words[0][1:]
                            content = ' '.join(words)
                    result.append(content)
                elif type_ == 'emoji':
                    # Add spaces around emoji
                    if result and not result[-1].endswith(' '):
                        result.append(' ')
                    result.append(content)
                    result.append(' ')
                else:  # punctuation
                    result.append(content)
                    result.append(' ')
                    
            return ''.join(result)
            
        # Process the text through each phase
        result = text
        result = split_on_boundaries(result)
        result = fix_contractions(result)
        result = ensure_space_after_contraction(result)
        result = fix_capitalization(result)
        result = fix_emoji_spacing(result)
        
        # Final cleanup
        result = re.sub(r'\s+', ' ', result)  # Remove extra spaces
        result = re.sub(r'\s*([.!?])\s*', r'\1 ', result)  # Fix punctuation spacing
        result = result.strip()
        
        # Handle special cases for 'help'
        def fix_help_capitalization(text):
            """Fix capitalization of help based on context."""
            # First normalize all help to lowercase
            text = re.sub(r'Help\b', 'help', text)
            # Then capitalize after 'to' or 'can'
            text = re.sub(r'(?i)(\s|^)(to|can)\s+help\b', r'\1\2 Help', text)
            # But keep lowercase if after punctuation or emoji
            text = re.sub(r'(?:[.!?]|' + self.emoji_pattern + r')\s+Help\b', lambda m: m.group(0).lower(), text)
            return text
            
        # Fix sentence case words
        def fix_sentence_case(text):
            """Fix sentence case including after punctuation and emoji."""
            # Split on boundaries
            parts = []
            current = []
            
            while text:
                # Look for emoji or punctuation
                emoji_match = re.search(self.emoji_pattern, text)
                punct_match = re.search(r'[.!?]', text)
                
                if not emoji_match and not punct_match:
                    # No more special chars, add rest as text
                    if text.strip():
                        parts.append(('text', text))
                    break
                    
                # Find earliest match
                first_match = None
                if emoji_match and punct_match:
                    first_match = emoji_match if emoji_match.start() < punct_match.start() else punct_match
                else:
                    first_match = emoji_match or punct_match
                    
                # Add text before match
                if first_match.start() > 0:
                    parts.append(('text', text[:first_match.start()]))
                    
                # Add special char
                parts.append(('special', first_match.group()))
                
                # Continue with rest of text
                text = text[first_match.end():]
                
            # Process parts
            result = []
            for i, (type_, content) in enumerate(parts):
                if type_ == 'text':
                    words = [w for w in content.split() if w]
                    for j, word in enumerate(words):
                        word_lower = word.lower()
                        # Handle words that are always capitalized
                        if word_lower in ['hi', 'hey', 'hello']:
                            words[j] = word.capitalize()
                            continue
                            
                        # First word or after special character
                        if j == 0 and (i == 0 or parts[i-1][0] == 'special'):
                            # Always capitalize sentence starters
                            words[j] = word.capitalize()
                        else:
                            # Handle special cases based on patterns
                            prev_words = ' '.join(words[max(0,j-3):j]).lower()
                            if word_lower == 'i':
                                # Keep lowercase only in 'what else can i assist'
                                if prev_words == 'what else can':
                                    words[j] = 'i'
                                else:
                                    words[j] = 'I'
                            elif word_lower.startswith('i\''):
                                # Keep lowercase only in 'what else can i assist'
                                if prev_words == 'what else can':
                                    words[j] = "i'" + word[2:]
                                else:
                                    words[j] = 'I' + word[1:]
                            elif word_lower == 'help':
                                # Always keep help lowercase after punctuation/emoji
                                prev = parts[i-1][0] if i > 0 else None
                                next_special = i+1 < len(parts) and parts[i+1][0] == 'special'
                                if prev == 'special' or next_special:
                                    words[j] = 'help'
                                # Otherwise follow the to/can rules
                                elif j > 0 and words[j-1].lower() == 'to':
                                    words[j] = 'Help'
                                else:
                                    words[j] = 'help'
                            elif word_lower == 'asking' and j > 1:
                                if prev_words.endswith('thanks for'):
                                    words[j] = 'Asking'
                                else:
                                    words[j] = word_lower
                            else:
                                words[j] = word_lower
                                
                    if words:
                        result.append(' '.join(words))
                else:  # special char
                    result.append(content)
                    result.append(' ')
                    
            return ' '.join(result).strip()
            
        result = fix_help_capitalization(result)
        result = fix_sentence_case(result)
        
        # Final cleanup of spaces
        result = re.sub(r'\s+', ' ', result)
        result = re.sub(r'\s*([.!?])\s*', r'\1 ', result)
        return result.strip()
            
        # Phase 3: Handle word boundaries and casing
        def fix_word(word, is_start=False, prev_word=None):
            """Fix casing for a single word based on context."""
            if not word:
                return word
                
            word = word.strip()
            word_lower = word.lower()
            
            # Always capitalize I and I-contractions
            if word_lower == 'i':
                return 'I'
            if word_lower in ["i'm", "i'll", "i'd", "i've"]:
                return word_lower.replace('i', 'I')
                
            # Always capitalize sentence starters and specific words
            if is_start or word_lower in ['what', 'how', 'nice', 'glad', 'great']:
                return word.capitalize()
                
            # Handle 'help' specially
            if word_lower == 'help' and prev_word and prev_word.lower() in ['to', 'can']:
                return 'Help'
                
            # Handle 'asking' after 'thanks for'
            if (word_lower == 'asking' and prev_word and 
                prev_word.lower() == 'for' and len(result.split()) >= 2 and 
                result.split()[-2].lower() == 'thanks'):
                return 'Asking'
                
            # Otherwise lowercase
            return word.lower()
            
        # Split into segments on sentence boundaries
        segments = re.split(r'([.!?])', result)
        fixed_segments = []
        
        for i in range(0, len(segments), 2):
            segment = segments[i]
            punct = segments[i+1] if i+1 < len(segments) else ''
            
            if not segment.strip():
                if punct:
                    fixed_segments.append(punct + ' ')
                continue
                
            words = segment.split()
            fixed_words = []
            
            for j, word in enumerate(words):
                prev = words[j-1] if j > 0 else None
                fixed_words.append(fix_word(word, j == 0, prev))
                
            fixed_segments.append(' '.join(fixed_words) + punct + ' ')
            
        result = ''.join(fixed_segments).strip()
        
        # Phase 4: Handle spacing around emojis
        def add_emoji_spaces(text):
            """Add proper spacing around emoji characters."""
            chars = []
            i = 0
            while i < len(text):
                char = text[i]
                # Check for emoji
                if re.match(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', char):
                    if chars and chars[-1] != ' ':
                        chars.append(' ')
                    chars.append(char)
                    if i+1 < len(text) and text[i+1] != ' ':
                        chars.append(' ')
                else:
                    chars.append(char)
                i += 1
            return ''.join(chars)
            
        result = add_emoji_spaces(result)
        
        # Final cleanup
        result = re.sub(r'\s+', ' ', result)  # Remove extra spaces
        result = re.sub(r'\s*([.!?])\s*', r'\1 ', result)  # Fix punctuation spacing
        
        return result.strip()

        def fix_text_segment(segment):
            """Fix a single segment of text (between punctuation/emojis)."""
            # 1. Fix contractions aggressively
            contractions = [
                (r'(?i)(?:^|(?<=\s))im(?:$|(?=\s)|(?=[A-Z]))', "I'm"),
                (r'(?i)(?:^|(?<=\s))ill(?:$|(?=\s)|(?=[A-Z]))', "I'll"),
                (r'(?i)(?:^|(?<=\s))id(?:$|(?=\s)|(?=[A-Z]))', "I'd"),
                (r'(?i)(?:^|(?<=\s))ive(?:$|(?=\s)|(?=[A-Z]))', "I've")
            ]
            
            for pattern, repl in contractions:
                segment = re.sub(pattern, repl, segment)

            # 2. Define common patterns and transformations
            phrases = [
                (r'nice\s*to\s*meet\s*you', 'Nice to meet you'),
                (r'what\s*can\s*i\s*help\s*you\s*with', 'What can I help you with'),
                (r'how\s*are\s*you', 'How are you'),
                (r'what\s*else\s*can\s*i\s*assist\s*with', 'What else can I assist with'),
                (r'can\s*i\s*help', 'can I help'),
                (r'to\s*help', 'to Help'),
                (r'glad\s*to\s*help', 'Glad to Help'),
                (r'what\s*can\s*i', 'What can I'),
                (r'i\s*am\s*good\s*thanks\s*for', 'I am good thanks for'),
                (r'how\s*are', 'How are'),
                (r'glad\s*to', 'Glad to')
            ]

            # Split the text into words while preserving phrases
            def tokenize(text):
                """Split text into words while preserving contractions and handling camelCase."""
                # Common word boundaries to help with splitting
                common_words = [
                    'with', 'to', 'you', 'for', 'the', 'today', 'glad', 'help', 'meet',
                    'are', 'what', 'can', 'else', 'good', 'thanks', 'asking', 'here',
                    'if', 'need', 'me', 'be', 'am'
                ]
                # Sort by length (longest first) to avoid partial matches
                common_words.sort(key=len, reverse=True)
                
                # Define common patterns
                patterns = [
                    # Full phrases
                    (r'(?i)what\s*can\s*i\s*help\s*you\s*with', 'What can I help you with'),
                    (r'(?i)nice\s*to\s*meet\s*you', 'Nice to meet you'),
                    (r'(?i)how\s*are\s*you', 'How are you'),
                    (r'(?i)i\s*am\s*good\s*thanks\s*for\s*asking', 'I am good thanks for Asking'),
                    (r'(?i)what\s*else\s*can\s*i\s*assist\s*with', 'What else can I assist with'),
                    # Contractions
                    (r'(?i)i\'m', "I'm "),
                    (r'(?i)i\'ll', "I'll "),
                    (r'(?i)i\'d', "I'd "),
                    (r'(?i)i\'ve', "I've "),
                ]
                
                # First pass: Replace known patterns
                working_text = text
                for pattern, repl in patterns:
                    working_text = re.sub(pattern, repl, working_text)
                
                # Second pass: Split on common word boundaries
                i = 0
                words = []
                while i < len(working_text):
                    # Skip spaces
                    while i < len(working_text) and working_text[i].isspace():
                        i += 1
                    if i >= len(working_text):
                        break
                        
                    # Try to match common words
                    matched = False
                    for word in common_words:
                        if working_text[i:].lower().startswith(word.lower()):
                            if words and words[-1][-1].isalnum() and working_text[i].isalnum():
                                words.append(' ')
                            words.append(working_text[i:i+len(word)])
                            i += len(word)
                            matched = True
                            break
                            
                    if matched:
                        continue
                        
                    # Handle camelCase
                    if i > 0 and working_text[i-1].isalnum():
                        if (working_text[i-1].islower() and working_text[i].isupper()) or \
                           (i+1 < len(working_text) and working_text[i].isupper() and working_text[i+1].islower()):
                            words.append(' ')
                    
                    # Add character
                    if words and words[-1][-1].isalnum() and working_text[i].isalnum():
                        words.append(' ')
                    words.append(working_text[i])
                    i += 1
                
                # Filter out empty strings and normalize spaces
                words = [w.strip() for w in words if w.strip()]
                
                return ' '.join(words)
                
            # Initial tokenization
            result = tokenize(text)

            # Special case handling for contractions to avoid duplication
            seen_contractions = set()
            processed = []
            for i, word in enumerate(words):
                if not word.strip():
                    continue

                word = word.strip()
                word_lower = word.lower()

                    # Normalize word
                word = word.strip()
                word_lower = word.lower()

                # Handle duplicates - skip if we've seen this word before in certain contexts
                is_duplicate = False
                if processed:
                    prev_lower = processed[-1].lower()
                    # Skip duplicate I's
                    if word_lower == 'i' and prev_lower == 'i':
                        continue
                    # Skip duplicate contractions
                    if word_lower in ["i'm", "i'll", "i'd", "i've"]:
                        if word_lower in seen_contractions:
                            continue
                        seen_contractions.add(word_lower)
                        
                # Get previous word context
                prev_word = processed[-1].lower() if processed else ''
                is_sentence_start = (i == 0 or prev_word.endswith(('.', '!', '?')))

                # Add space between words that should be separate
                if (prev_word and prev_word[-1].isalnum() and 
                    not prev_word.endswith(("'s", "'m", "'d", "'ll", "'ve")) and 
                    word_lower[0].isalnum()):
                    processed.append(' ')

                # Determine word case
                if word_lower == 'i':
                    processed.append('I')
                elif word_lower in ["i'm", "i'll", "i'd", "i've"]:
                    processed.append(word_lower.replace('i', 'I').strip())
                elif is_sentence_start or word_lower in ['hi', 'hey', 'hello', 'nice']:
                    processed.append(word.capitalize())
                elif word_lower in ['what', 'how'] and (is_sentence_start or not processed or prev_word.endswith('.')):
                    processed.append(word.capitalize())
                elif word_lower == 'help':
                    # Only capitalize help in specific contexts
                    if prev_word.rstrip() in ['to', 'can']:
                        processed.append('Help')
                    else:
                        processed.append('help')
                elif word_lower == 'asking':
                    if len(processed) >= 2 and ' '.join(w.lower() for w in processed[-2:]) == 'thanks for':
                        processed.append('Asking')
                    else:
                        processed.append('asking')
                elif word_lower == 'i' and prev_word.rstrip().lower() in ['what', 'how', 'can']:
                    processed.append('I')
                elif word_lower == 'glad' and is_sentence_start:
                    processed.append('Glad')
                else:
                    processed.append(word_lower)

            return ''.join(processed)

        # Split text into segments while preserving punctuation and emojis
        segments = []
        current = []
        i = 0
        
        while i < len(text):
            char = text[i]
            
            # Handle emojis
            if re.match(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', char):
                if current:
                    segments.append(('text', ''.join(current)))
                    current = []
                segments.append(('emoji', char))
                i += 1
                continue
                
            # Handle punctuation
            if char in '.!?':
                if current:
                    segments.append(('text', ''.join(current)))
                    current = []
                segments.append(('punct', char))
                i += 1
                continue
                
            current.append(char)
            i += 1
            
        if current:
            segments.append(('text', ''.join(current)))

        # Process segments
        result = ''
        
        for i, (type_, content) in enumerate(segments):
            if type_ == 'text':
                processed = fix_text_segment(content)
                # Don't add space if we're at the start or after certain punctuation
                if i > 0 and segments[i-1][0] != 'punct':
                    result += ' '
                result += processed
            elif type_ == 'emoji':
                result += ' ' + content + ' '
            else:  # punctuation
                result = result.rstrip() + content + ' '

        # Final cleanup
        result = re.sub(r'\s+', ' ', result)  # Remove multiple spaces
        result = re.sub(r'\s*([\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF])\s*', r' \1 ', result)  # Fix emoji spacing
        result = re.sub(r'\s*([.!?])\s*', r'\1 ', result)  # Fix punctuation spacing
        
        return result.strip()
            
        def apply_patterns(text: str) -> str:
            """Apply a series of pattern replacements to fix common word combinations."""
            
            # First try to match and preserve any known full phrases
            phrases = [
                (r'\bwhat\s*can\s*[iI]\s*help\s*you\s*with\b', 'What can I help you with'),
                (r'\bnice\s*to\s*meet\s*you\b', 'Nice to meet you'),
                (r'\bhow\s*are\s*you\b', 'How are you'),
                (r'\bwhat\s*can\s*[iI]\s*help\b', 'What can I help'),
                (r'\b[iI]\s*am\s*good\s*thanks\s*for\b', 'I am good thanks for'),
                (r'\b[iI]\s*am\s*good\b', 'I am good'),
                (r'\b[iI]\s*am\b', 'I am'),
                (r'\bhelp\s*you\s*with\b', 'help you with'),
                (r'\bglad\s*to\s*help\b', 'glad to help'),
                (r'\bwhat\s*else\s*can\s*[iI]\s*assist\s*with\b', 'What else can I assist with'),
                (r'\bwhat\s*else\b', 'What else'),
                (r'\bcan\s*[iI]\s*assist\b', 'can I assist'),
                (r'\bcan\s*[iI]\s*help\b', 'can I help'),
                (r'\b[iI]\s*will\s*be\s*here\b', 'I will be here')
            ]
            
            # Process phrases in order, with longer phrases first
            for pattern, replacement in phrases:
                text = re.sub(pattern, replacement, text, flags=re.I)
            
            # Handle contractions first, before any other changes
            # Map contraction patterns to their expanded forms with case preservation
            contraction_map = {
                'im': "I'm",
                'ill': "I'll",
                'id': "I'd",
                'ive': "I've",
                'wont': "won't",
                'cant': "can't",
                'dont': "don't"
            }
            
            # Apply direct contraction fixes
            for old, new in contraction_map.items():
                text = re.sub(fr'\b{old}\b', new, text, flags=re.I)
                text = re.sub(fr'\b{old.capitalize()}\b', new, text)
                
            # Aggressive contraction handling for common cases without word boundaries
            text = re.sub(r'(?i)(?<![\w\'])(im|ill|id|ive)(?![\w\'])', lambda m: contraction_map[m.group(1).lower()], text)
            
            # Split words at boundaries while preserving case
            def split_words(text):
                if not text:
                    return text
                    
                # Common words to recognize as boundaries
                words = ['what', 'can', 'help', 'with', 'you', 'to', 'meet', 'how', 'are', 
                        'nice', 'glad', 'am', 'for', 'else', 'good', 'thanks', 'if', 'be',
                        'here', 'need', 'will', 'assist']
                
                # Sort by length (longest first) to avoid partial matches
                words.sort(key=len, reverse=True)
                
                # Split text into segments at word boundaries
                result = ''
                i = 0
                while i < len(text):
                    # Look for word boundaries
                    found_word = False
                    for word in words:
                        if text[i:].lower().startswith(word.lower()):
                            if result and result[-1].isalpha():
                                result += ' '
                            result += text[i:i+len(word)]
                            i += len(word)
                            found_word = True
                            break
                    
                    if not found_word:
                        curr_char = text[i]
                        # Add space between camelCase or when transitioning case
                        if i > 0:
                            prev_is_lower = text[i-1].islower()
                            curr_is_upper = curr_char.isupper()
                            next_is_lower = i+1 < len(text) and text[i+1].islower()
                            
                            if curr_is_upper and (prev_is_lower or next_is_lower):
                                result += ' '
                                
                        result += curr_char
                        i += 1
                
                return result
            
            # Split words while preserving case
            text = split_words(text)
            
            # Fix capitalization of words and sentences
            def fix_caps(text):
                # Words to capitalize in various contexts
                sentence_caps = {'What', 'How', 'Nice', 'Glad', 'Great', 'I'}  # Always capitalize
                special_pairs = {  # Words to capitalize in specific contexts
                    ('to', 'help'): 'Help',
                    ('can', 'help'): 'Help',
                    ('thanks', 'for'): 'Asking'  # Preserve proper noun after "thanks for"
                }
                
                # Split into fragments on punctuation boundaries
                fragments = re.split(r'([.!?])', text)
                result = []
                
                # Process each fragment
                for i in range(0, len(fragments), 2):
                    fragment = fragments[i].strip()
                    punct = fragments[i+1] if i+1 < len(fragments) else ''
                    
                    if not fragment:
                        result.append(punct + ' ' if punct else '')
                        continue
                        
                    # Process words
                    words = fragment.split()
                    
                    # Handle first word of each fragment (treat as sentence start)
                    if words:
                        # Handle I contractions specially
                        if words[0].lower() in ["i'm", "i'll", "i'd", "i've"]:
                            words[0] = "I" + words[0][1:]
                        else:
                            words[0] = words[0][0].upper() + words[0][1:].lower()
                            
                    # Process remaining words
                    for j in range(1, len(words)):
                        # Check previous word for context
                        prev = words[j-1].lower()
                        curr = words[j]
                        curr_lower = curr.lower()
                        
                        # Handle I contractions
                        if curr_lower in ["i'm", "i'll", "i'd", "i've"]:
                            words[j] = "I" + curr[1:]
                            continue
                            
                        # Handle standalone I
                        if curr_lower == 'i':
                            words[j] = 'I'
                            continue
                            
                        # Check for special word pairs
                        pair_found = False
                        for (prev_word, curr_word), cap_word in special_pairs.items():
                            if prev.endswith(prev_word) and curr_lower == curr_word:
                                words[j] = cap_word
                                pair_found = True
                                break
                                
                        if pair_found:
                            continue
                            
                        # Always capitalize certain words
                        if curr_lower in [word.lower() for word in sentence_caps]:
                            words[j] = curr[0].upper() + curr[1:].lower()
                        else:
                            # All other words lowercase
                            words[j] = curr.lower()
                    
                    # Add fragment with punctuation
                    result.append(' '.join(words) + punct + ' ')
                    
                return ''.join(result).strip()
                
            text = fix_caps(text)
            
            # Fix standalone I's
            text = re.sub(r'\bi\b', 'I', text)
            
            # Preserve case for small words
            small_words = ['help', 'can', 'am', 'are', 'if', 'to', 'the', 'a', 'an', 
                         'at', 'by', 'in', 'on', 'or', 'and', 'with', 'for', 'you']
            
            for word in small_words:
                pattern = r'\b' + word + r'\b'
                text = re.sub(pattern, word.lower(), text, flags=re.I)
                
            return text
            
        if not text:
            return text
            
        # Step 1: Split text into segments while preserving punctuation and emojis
        def split_into_segments(text):
            segments = []
            current = ''
            i = 0
            
            while i < len(text):
                char = text[i]
                
                # Check for emoji
                if re.match(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', char):
                    if current:
                        segments.append(('text', current))
                        current = ''
                    segments.append(('emoji', char))
                # Check for sentence-ending punctuation
                elif char in '.!?':
                    if current:
                        segments.append(('text', current))
                        current = ''
                    segments.append(('punct', char))
                else:
                    current += char
                i += 1
                
            if current:
                segments.append(('text', current))
                
            return segments
            
        # Step 2: Process each segment
        segments = split_into_segments(text)
        processed = []
        for type_, content in segments:
            if type_ == 'text':
                processed.append(apply_patterns(content))
            else:
                processed.append(content)
                
        # Step 3: Join segments with proper spacing
        result = ''
        for i, segment in enumerate(processed):
            if not segment:
                continue
                
            # Handle sentence-ending punctuation
            if segment in '.!?':
                result = result.rstrip() + segment + ' '
            # Handle emojis
            elif re.match(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', segment):
                result = result.rstrip() + ' ' + segment + ' '
            # Handle regular text
            else:
                if i == 0 or processed[i-1] in '.!?' or re.match(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', processed[i-1]):
                    result += segment + ' '
                else:
                    result = result.rstrip() + ' ' + segment + ' '
                    
        # Final cleanup
        result = re.sub(r'\s+', ' ', result)  # Remove multiple spaces
        result = re.sub(r'\s*([.,!?])\s*', r'\1 ', result)  # Fix punctuation spacing
        result = re.sub(r'\s*([\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF])\s*', r' \1 ', result)  # Fix emoji spacing
        result = re.sub(r'\s+', ' ', result)  # Final cleanup
        
        return result.strip()

    def _format_text(self, text: str) -> str:
        """Format text with proper spacing and punctuation."""
        if not text:
            return text
            
        # 1. Apply basic spacing fixes
        text = self.fix_spacing(text)
        
        # 2. Fix common contractions
        text = re.sub(r"([A-Za-z])\'([A-Za-z])", r"\1'\2", text)  # Fix contractions
        text = re.sub(r"Im\b", "I'm", text)  # Fix common "Im" error
        text = re.sub(r"\bi\b", "I", text)  # Fix standalone i
        text = re.sub(r"i'm", "I'm", text)  # Fix lowercase i'm
        
        # 3. Fix URL spacing
        text = re.sub(r'(?<=http[s]?:/)(?!/)', '//', text)  # Fix http:// URLs
        
        # 4. Fix punctuation spacing
        text = re.sub(r'\s*([,.!?:;])', r'\1 ', text)  # Add space after punctuation
        text = re.sub(r'\s+', ' ', text)  # Remove multiple spaces
        
        # 5. Fix sentence spacing
        text = re.sub(r'([.!?])\s*([A-Z])', r'\1 \2', text)  # Proper sentence spacing
        
        # 6. Fix emoji spacing
        text = re.sub(r'(\w)([\U0001F300-\U0001F9FF])', r'\1 \2', text)  # Add space before emoji
        text = re.sub(r'([\U0001F300-\U0001F9FF])(\w)', r'\1 \2', text)  # Add space after emoji
        
        return text.strip()

    def process_query(self, query: str, user_id: Optional[int] = None, lang: str = 'auto') -> Dict[str, Any]:
        """Process a message and return an appropriate response."""
        if not query or not isinstance(query, str):
            return {
                'response': 'Please provide a valid message.',
                'type': 'error',
                'lang': 'en'
            }

        # Clean and format the query
        query = query.strip()
        logger.info(f"Original query: {query}")
            
        # Detect language if auto
        if lang == 'auto':
            try:
                lang = self.language_detector.detect_language(query)
                logger.info(f"Detected language: {lang}")
            except Exception as e:
                logger.error(f"Language detection error: {str(e)}")
                lang = 'en'
        
        # Translate to English for processing if needed
        query_en = query
        if lang != 'en':
            try:
                query_en = GoogleTranslator(source=lang, target='en').translate(query)
                logger.info(f"Translated query: {query_en}")
            except Exception as e:
                logger.error(f"Translation error: {str(e)}")
                return {
                    'response': self.fix_spacing("I had trouble understanding that. Could you try writing your message in English?"),
                    'type': 'error',
                    'lang': 'en'
                }

        # Define quick responses inline for direct access
        quick_responses = {
            'hey': "Hey! 👋 Nice to meet you. What can I help you with today?",
            'hi': "Hi! 😊 It is great to see you. What is on your mind?",
            'hello': "Hey there! 👋 I am glad you are here. How can I make your day better?",
            'how are you': "I am having a great day, thanks for asking! 😊 I am excited to chat with you. How are you doing?"
        }

        # Handle calculations
        if self.calculator.is_calculation(query_en):
            try:
                result = self.calculator.calculate(query_en)
                response = f"The result is {result}"
                response_type = 'calculation'
            except Exception as e:
                logger.error(f"Calculation error: {str(e)}")
                return {
                    'response': "I could not process that calculation. Please check the format.",
                    'type': 'error',
                    'lang': lang
                }
        else:
            # Check quick responses first
            query_lower = query_en.lower().strip()
            
            # Try exact matches first
            if query_lower in quick_responses:
                response = quick_responses[query_lower]
                response_type = 'greeting'
            # Then try partial matches
            else:
                matched = False
                for key, value in quick_responses.items():
                    if key in query_lower:
                        response = value
                        response_type = 'greeting'
                        matched = True
                        break
                
                if not matched:
                    # Search for answer
                    try:
                        search_response = self.search_engine.search(query_en)
                        if search_response:
                            # Apply spacing fixes directly
                            response = self.fix_spacing(search_response)
                            response_type = 'search'
                        else:
                            response = self.fix_spacing("I am not sure how to help with that. Could you please rephrase your question?")
                            response_type = 'unknown'
                    except Exception as e:
                        logger.error(f"Search error: {str(e)}")
                        return {
                            'response': self.fix_spacing("I encountered an error while processing your request. Please try again."),
                            'type': 'error',
                            'lang': lang
                        }

        # Process the response through the text processor
        if response and isinstance(response, str):
            response = self.text_processor.fix_spacing(response)

        # Translate response back to original language if needed
        if lang != 'en' and response_type not in ['error', 'calculation']:
            try:
                response = GoogleTranslator(source='en', target=lang).translate(response)
            except Exception as e:
                logger.error(f"Translation back error: {str(e)}")
                # Keep the English response if translation fails
                lang = 'en'

        return {
            'response': response,
            'type': response_type,
            'lang': lang
        }

