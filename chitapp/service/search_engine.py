# app/services/search_engine.py
import re
import requests
import logging
from flask import current_app

logger = logging.getLogger(__name__)

class SearchEngine:
    # Class-level response cache with TTL
    _response_cache = {}
    _cache_size_limit = 1000  # Limit cache size to prevent memory issues
    _cache_ttl = 3600  # Cache TTL in seconds (1 hour)
    _last_access = {}  # Track last access time for each query

    def _find_similar_cached_query(self, query):
        """Find similar queries in cache using basic text similarity."""
        from difflib import SequenceMatcher
        
        def similarity(a, b):
            return SequenceMatcher(None, a.lower(), b.lower()).ratio()
        
        best_match = None
        best_similarity = 0
        
        # Look for similar queries in cache
        for cached_query in self._response_cache.keys():
            sim = similarity(query, cached_query)
            if sim > 0.8 and sim > best_similarity:  # 80% similarity threshold
                best_similarity = sim
                best_match = cached_query
        
        if best_match:
            logger.info(f"Found similar cached query: {best_match}")
            return self._response_cache[best_match]
        return None
    
    def __init__(self):
        self.session = requests.Session()  # Use session for connection pooling
        
    def search(self, query):
        """Perform a Google Custom Search and return formatted results with intelligent caching."""
        import time
        current_time = time.time()
        
        # Clean expired cache entries
        expired_keys = [k for k, v in self._last_access.items() if current_time - v > self._cache_ttl]
        for k in expired_keys:
            self._response_cache.pop(k, None)
            self._last_access.pop(k, None)
        
        # Check cache first
        if query in self._response_cache:
            logger.info(f"Cache hit for query: {query}")
            self._last_access[query] = current_time  # Update last access time
            return self._response_cache[query]
            
        # Trim cache if it gets too large
        if len(self._response_cache) >= self._cache_size_limit:
            # Remove oldest 10% of entries
            remove_count = self._cache_size_limit // 10
            for _ in range(remove_count):
                self._response_cache.pop(next(iter(self._response_cache)))
        try:
            # Log the search request
            logger.info(f"Processing search request for: {query}")
            
            # Check if Google Search API is configured
            api_key = current_app.config.get('GOOGLE_SEARCH_API_KEY')
            search_engine_id = current_app.config.get('GOOGLE_SEARCH_ENGINE_ID')
            
            # If API is not configured, use a fallback response
            if not api_key or not search_engine_id:
                logger.warning("Google Search API not configured, using fallback response")
                return "I can help you search for information. Please let me know what specifically you'd like to know about, and I'll assist you using my knowledge base."
            
            # Make request to Google Custom Search API
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                'key': api_key,
                'cx': search_engine_id,
                'q': query,
                'num': 3,  # Get top 3 results for better context
                'fields': 'items(title,snippet,link)',  # Only get fields we need
                'safe': 'active'  # Safe search
            }
            
            # Log the API request (without the API key)
            safe_params = params.copy()
            safe_params['key'] = '[MASKED]'
            logger.info(f"Making request to Google Search API with params: {safe_params}")
            
            try:
                # Use session for better performance
                response = self.session.get(url, params=params, timeout=5)  # Reduced timeout for faster response
            except requests.exceptions.Timeout:
                logger.error("Google Search API request timed out")
                # Try to return cached similar queries if available
                similar_results = self._find_similar_cached_query(query)
                if similar_results:
                    return similar_results
            except requests.exceptions.RequestException as e:
                logger.error(f"Request error: {str(e)}")
                return f"I encountered an error while searching for '{query}'. Please try again later."
            
            if response.status_code != 200:
                error_msg = response.text[:200] + "..." if len(response.text) > 200 else response.text
                logger.error(f"Google Search API error: {response.status_code} - {error_msg}")
                return f"Sorry, I encountered an error while searching for information about '{query}'. Please try again later."
                
            try:
                data = response.json()
                logger.info("Successfully received and parsed response from Google Search API")
                
                # Extract and format search results
                if 'items' in data and len(data['items']) > 0:
                    results = []
                    for item in data['items']:
                        title = item.get('title', '').replace('\n', ' ')
                        snippet = item.get('snippet', '').replace('\n', ' ')
                        link = item.get('link', '')
                        results.append({
                            'title': title,
                            'snippet': snippet,
                            'link': link
                        })
                    
                    # Combine results into a concise response
                    response = f"Here's what I found about {query}:\n\n"
                    for i, result in enumerate(results, 1):
                        # Clean up the snippet text
                        snippet = result['snippet'].strip()
                        # Fix spacing with consistent rules
                        snippet = re.sub(r'([.,!?])([^\s])', r'\1 \2', snippet)  # Space after punctuation
                        snippet = re.sub(r'([a-z])([A-Z])', r'\1 \2', snippet)  # Space between lowercase-uppercase
                        snippet = re.sub(r'([A-Za-z])([0-9])', r'\1 \2', snippet)  # Space between letters and numbers
                        snippet = re.sub(r'([0-9])([A-Za-z])', r'\1 \2', snippet)  # Space between numbers and letters
                        # Remove any remaining unnecessary spaces
                        snippet = re.sub(r'\s+', ' ', snippet)
                        
                        response += f"{snippet}\n\n"
                    
                    # Add sources at the end
                    response += "Sources:\n"
                    for r in results:
                        response += f"- {r['link']}\n"
                    
                    # Cache the response with timestamp
                    self._response_cache[query] = response
                    self._last_access[query] = time.time()
                    logger.info(f"Cached response for query: {query}")
                    
                    return response
                else:
                    logger.info("No search results found")
                    response = f"I couldn't find specific information about '{query}'. Please try rephrasing your question."
                    self._response_cache[query] = response  # Cache negative results too
                    return response
                    
            except ValueError as e:
                logger.error(f"Failed to parse JSON response: {str(e)}")
                return f"I encountered an error processing the search results for '{query}'. Please try again."
                
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return f"I encountered an unexpected error while searching for '{query}'. Please try again later."