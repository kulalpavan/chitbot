# app/service/calculator.py
import re
import math
import logging

logger = logging.getLogger(__name__)

class Calculator:
    def is_calculation(self, text):
        return self.is_math_expression(text)
        
    def is_math_expression(self, text):
        """Determine if text is a mathematical expression to calculate."""
        try:
            # First check if it's a simple greeting (to avoid false positives)
            clean_text = text.lower().strip('!., ')
            
            # Skip if there's no digits
            if not re.search(r'\d', clean_text):
                return False
                
            # Log what we're checking
            logger.info(f"Checking if '{clean_text}' is a math expression")
            
            # First check if it looks like a search query 
            search_words = ['what', 'tell', 'explain', 'mean', 'define', 'search', 'find', 'who', 'where', 'when']
            if any(word in clean_text.split() for word in search_words) and not any(op in clean_text for op in ['+', '-', '*', '/', '%', '=']):
                logger.info("Text looks more like a search query than a math expression")
                return False
                
            # Now check for actual math patterns
            math_patterns = [
                (r'\d+\s*[\+\-\*\/\^]\s*\d+', 'basic arithmetic'),  # 2 + 2, 5*3 
                (r'\d+\s*\%\s+of\s+\d+', 'percentage calculation'),  # 20% of 80
                (r'=\s*\d+', 'equation'),  # = 42
                (r'(calculate|compute|solve)\s+\d+[\+\-\*\/\^]\d+', 'math command'),  # calculate 2+2
                (r'how\s+much\s+is\s+\d+[\+\-\*\/\^]\d+', 'how much calculation'),  # how much is 2+2
                (r'add\s+\d+[\+\-\*\/\^]\d+', 'add numbers'),  # add 2+2
                (r'\d+\s*plus\s*\d+', 'plus operator'),  # 2 plus 2
                (r'what\s+is\s+\d+\s*[\+\-\*\/]\s*\d+', 'what is operator')  # what is 2+2
            ]
            
            for pattern, desc in math_patterns:
                if re.search(pattern, clean_text):
                    logger.info(f"Matched math pattern: {desc}")
                    return True
            
            logger.info("No math patterns matched")
            return False
            
        except Exception as e:
            logger.error(f"Error checking math expression: {str(e)}")
            return False

    def calculate(self, expression):
        """Calculate the result of a mathematical expression."""
        try:
            # Clean up the expression
            expression = expression.lower()
            for prefix in ['what is', 'calculate', 'how much is', 'add', 'solve']:
                if expression.startswith(prefix):
                    expression = expression.replace(prefix, '', 1).strip()
            
            # Replace word operators with symbols
            word_ops = {
                'plus': '+',
                'minus': '-',
                'times': '*',
                'multiplied by': '*',
                'divided by': '/',
                'over': '/',
                'mod': '%',
                'power': '**',
                'squared': '**2',
                'cubed': '**3'
            }
            
            for word, symbol in word_ops.items():
                expression = expression.replace(word, symbol)
            
            # Handle percentages
            if '%' in expression:
                return self._calculate_percentage(expression)
            
            # Clean up expression keeping only valid math chars
            expression = expression.replace('x', '*').replace('÷', '/').replace('^', '**')
            math_exp = re.sub(r'[^\d\.\+\-\*\/\(\)\^]', '', expression)
            
            # Evaluate safely with limited functions
            result = eval(math_exp, {'__builtins__': None}, {
                'sin': math.sin,
                'cos': math.cos,
                'tan': math.tan,
                'sqrt': math.sqrt,
                'log': math.log,
                'pi': math.pi,
                'e': math.e
            })
            
            return f"The result is {result}"
            
        except Exception as e:
            logger.error(f"Calculation error: {str(e)}")
            return "I couldn't calculate that. Please check your expression and try again."

    def _calculate_percentage(self, expression):
        """Calculate percentage expressions like '20% of 80'."""
        try:
            match = re.search(r'(\d+)\s*\%\s*(of|off)\s*(\d+)', expression)
            if match:
                percentage = float(match.group(1))
                operation = match.group(2)
                number = float(match.group(3))
                
                if operation == 'of':
                    result = (percentage / 100) * number
                else:  # off
                    result = number - ((percentage / 100) * number)
                
                return f"{percentage}% {operation} {number} is {result}"
            
            return "I can help with percentage calculations. Try something like 'What is 20% of 80?'"
        except:
            return "I couldn't calculate that percentage. Please check your expression."