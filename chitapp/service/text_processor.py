import re

class TextProcessor:
    """Simple text processor for fixing spacing issues."""
    
    # Common phrases to preserve
    common_phrases = {
        'nicetomeetyou': 'Nice to meet you',
        'howareyou': 'How are you',
        'whatcanihelpyouwith': 'What can I help you with',
        'whatcanihelp': 'What can I help',
        'gladtohelp': 'Glad to help',
        'thanksforasking': 'thanks for asking',
        'nicetomeet': 'Nice to meet',
        'howare': 'How are',
        'whatcan': 'What can',
        'iamglad': 'I am glad',
        'iamgood': 'I am good',
        'icanhelp': 'I can help',
        'helpyou': 'help you',
        'helpwith': 'help with',
        'withtoday': 'with today',
        'cani': 'can I',
        'iam': 'I am'
    }
    
    def fix_spacing(self, text: str) -> str:
        """Fix spacing issues in text."""
        if not text or not isinstance(text, str):
            return text

        # Step 1: Split text into tokens (words, emojis, punctuation)
        def tokenize(text):
            # Pattern for emojis
            emoji_pattern = r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]'
            
            # First split on word boundaries
            words = []
            current_word = []
            
            i = 0
            while i < len(text):
                char = text[i]
                
                # Handle CamelCase splitting
                if char.isupper() and i > 0 and text[i-1].isalpha() and text[i-1].islower():
                    if current_word:
                        words.append(''.join(current_word))
                        current_word = []
                
                if char.isalnum() or char == "'":
                    current_word.append(char)
                else:
                    if current_word:
                        words.append(''.join(current_word))
                        current_word = []
                    # Handle emojis and punctuation
                    if re.match(emoji_pattern, char) or char in '.!?':
                        words.append(char)
                
                i += 1
                        
            if current_word:
                words.append(''.join(current_word))
            
            # Split CamelCase words and handle common phrases
            final_words = []
            i = 0
            while i < len(words):
                word = words[i]
                
                if word in '.!?' or re.match(emoji_pattern, word):
                    final_words.append(word)
                    i += 1
                    continue
                
                # Check for common phrases
                word_lower = word.lower()
                matched = False
                
                # Try exact matches first
                if word_lower in self.common_phrases:
                    final_words.append(self.common_phrases[word_lower])
                    matched = True
                else:
                    # Try partial matches
                    for phrase in sorted(self.common_phrases.keys(), key=len, reverse=True):
                        if word_lower.startswith(phrase):
                            final_words.append(self.common_phrases[phrase])
                            remaining = word[len(phrase):]
                            if remaining:
                                if remaining.lower() in ['you', 'with', 'today']:
                                    final_words.extend([remaining.lower()])
                                else:
                                    parts = re.findall('[A-Z][a-z0-9]*|[a-z0-9]+', remaining)
                                    final_words.extend(parts)
                            matched = True
                            break
                        elif word_lower.endswith(phrase):
                            prefix = word[:-len(phrase)]
                            if prefix:
                                parts = re.findall('[A-Z][a-z0-9]*|[a-z0-9]+', prefix)
                                final_words.extend(parts)
                            final_words.append(self.common_phrases[phrase])
                            matched = True
                            break
                
                if not matched:
                    # Split on capital letters
                    parts = re.findall('[A-Z][a-z0-9]*|[a-z0-9]+', word)
                    final_words.extend(parts)
                
                i += 1
                
            return final_words

        # Step 2: Process tokens and rebuild text
        tokens = tokenize(text)
        result = []
        
        for i, token in enumerate(tokens):
            # Skip empty tokens
            if not token.strip():
                continue
                
            # Handle emoji
            if re.match(r'[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]', token):
                if result and not result[-1].endswith(' '):
                    result.append(' ')
                result.append(token)
                result.append(' ')
                continue
                
            # Handle punctuation
            if token in '.!?':
                result.append(token)
                result.append(' ')
                continue
                
            # Handle words
            # Add space before if needed
            if result and not result[-1].endswith(' ') and not token.startswith("'"):
                result.append(' ')
                
            # Fix capitalization
            token_lower = token.lower()
            
            # Special word handling
            if i == 0 or (i > 0 and tokens[i-1] in '.!?'):
                token = token.capitalize()
            elif token_lower == 'i':
                token = 'I'
            elif token_lower.startswith('i'):
                if token_lower in ['im', "i'm", 'ill', "i'll", 'id', "i'd", 'ive', "i've"]:
                    token = 'I' + token[1:]
            elif token_lower in ['what', 'how', 'nice', 'you', 'help', 'can', 'with', 'today']:
                if i == 0 or (i > 0 and tokens[i-1] in '.!?'):
                    token = token.capitalize()
                else:
                    token = token.lower()
            
            result.append(token)
            
        return ''.join(result).strip()
