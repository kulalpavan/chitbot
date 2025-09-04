# app/services/language_detector.py
import logging
import re
from langdetect import detect, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException

# Set seed for consistent results
DetectorFactory.seed = 0

logger = logging.getLogger(__name__)

class LanguageDetector:
    # Class-level caches
    _language_cache = {}
    _code_check_cache = {}
    _cache_size_limit = 1000
    
    def __init__(self):
        # Programming language patterns
        self.code_patterns = {
            'python': r'(import\s+\w+|def\s+\w+\s*\(|class\s+\w+:|print\s*\(|if\s+.*:|while\s+.*:|for\s+.*:)',
            'javascript': r'(function\s+\w+\s*\(|const\s+\w+\s*=|let\s+\w+\s*=|var\s+\w+\s*=|console\.log\s*\()',
            'java': r'(public\s+class|private\s+\w+|System\.out\.print|void\s+main)',
            'cpp': r'(#include\s*<\w+>|using\s+namespace|int\s+main\s*\(|cout\s*<<)',
            'sql': r'(SELECT\s+.*\s+FROM|INSERT\s+INTO|UPDATE\s+.*\s+SET|CREATE\s+TABLE)',
            'html': r'(<html|<div|<p>|<body|<head)',
            'css': r'(\.\w+\s*{|\#\w+\s*{|@media|margin:|padding:)',
        }

    def _trim_cache(self):
        """Trim cache if it gets too large."""
        if len(self._language_cache) >= self._cache_size_limit:
            # Remove oldest 10% of entries
            remove_count = self._cache_size_limit // 10
            for _ in range(remove_count):
                self._language_cache.pop(next(iter(self._language_cache)))
        
        if len(self._code_check_cache) >= self._cache_size_limit:
            remove_count = self._cache_size_limit // 10
            for _ in range(remove_count):
                self._code_check_cache.pop(next(iter(self._code_check_cache)))

    def is_code(self, text):
        """Check if the text appears to be code with caching."""
        # Check cache first
        if text in self._code_check_cache:
            logger.info("Code check cache hit")
            return self._code_check_cache[text]
            
        # Trim cache if needed
        self._trim_cache()
        
        # Perform the check
        for lang, pattern in self.code_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                logger.info(f"Detected programming language: {lang}")
                result = (True, lang)
                self._code_check_cache[text] = result
                return result
                
        result = (False, None)
        self._code_check_cache[text] = result
        return result

    def detect_language(self, text):
        """Detect the language of the input text with caching."""
        # Check cache first
        if text in self._language_cache:
            logger.info("Language detection cache hit")
            return self._language_cache[text]
            
        # Trim cache if needed
        self._trim_cache()
        try:
            if not text or len(text.strip()) == 0:
                return 'en'

            # First check if it's a programming language
            is_code, prog_lang = self.is_code(text)
            if is_code:
                logger.info(f"Text appears to be {prog_lang} code. Using English for response.")
                return 'en'

            # Check for common programming terms that should default to English
            programming_terms = r'(code|function|api|debug|error|null|undefined|console|program|variable|array|string|integer|float|boolean|class|method|object|compile|runtime|server|client|database|query|file|directory|path|git|github|docker|cloud|api|framework|library|package|module|import|export|build|deploy|test|unit test|integration test|bug|fix|feature|implementation|architecture|design pattern|algorithm|data structure)'
            if re.search(programming_terms, text.lower()):
                logger.info("Text contains programming terms. Using English for response.")
                return 'en'

            # Try to detect natural language
            try:
                # Only detect language for texts with sufficient length
                if len(text.strip()) > 5:
                    detected = detect(text)
                    if detected:
                        logger.info(f"Detected natural language: {detected}")
                        return detected
            except LangDetectException as lang_err:
                logger.warning(f"Language detection failed: {str(lang_err)}")
            except Exception as e:
                logger.warning(f"Language detection error: {str(e)}")

            # Default to English if detection fails
            result = 'en'
            self._language_cache[text] = result
            return result

        except Exception as e:
            logger.error(f"Error in detect_language: {str(e)}")
            result = 'en'
            self._language_cache[text] = result
            return result