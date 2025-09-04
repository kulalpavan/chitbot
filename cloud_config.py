"""Cloud configuration settings for ChitBot"""

# Cloud platform settings (using Railway as it has a generous free tier)
CLOUD_SETTINGS = {
    'DATABASE_URL': '',  # Will be set by Railway
    'PORT': 5000,
    'HOST': '0.0.0.0',
    'STORAGE_TYPE': 'cloud',  # Options: 'local' or 'cloud'
    'MAX_LOG_SIZE': 10 * 1024 * 1024,  # 10MB max log size
    'MAX_LOG_FILES': 3,  # Keep only 3 log files
    'CLEAN_INTERVAL': 24 * 60 * 60,  # Clean old data every 24 hours
}

# Database cleanup settings
CLEANUP_SETTINGS = {
    'MAX_CONVERSATION_AGE': 7,  # Days to keep conversations
    'MAX_CONVERSATIONS_PER_USER': 100,  # Maximum conversations to keep per user
    'CLEANUP_BATCH_SIZE': 1000,  # Number of records to delete in one batch
}

# Memory optimization
MEMORY_SETTINGS = {
    'MAX_CACHE_SIZE': 100,  # Maximum number of responses to cache
    'CACHE_TTL': 3600,  # Cache time-to-live in seconds
}
