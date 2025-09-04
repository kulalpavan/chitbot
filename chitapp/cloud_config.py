"""Cloud configuration settings"""

# Cloud platform settings
CLOUD_SETTINGS = {
    'STORAGE_TYPE': 'cloud',  # 'local' or 'cloud'
    'HOST': '0.0.0.0',  # Listen on all interfaces in cloud
    'PORT': 8080,  # Default port if not set by platform
    'CLEAN_INTERVAL': 3600,  # Run cleanup every hour
    'MAX_LOG_SIZE': 10 * 1024 * 1024,  # 10MB per log file
    'MAX_LOG_FILES': 5,  # Keep 5 rotated log files
}

# Database cleanup settings
CLEANUP_SETTINGS = {
    'MAX_CONVERSATION_AGE': 30,  # Delete conversations older than 30 days
    'MAX_CONVERSATIONS_PER_USER': 50,  # Keep only latest 50 conversations per user
}
