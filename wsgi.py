"""
WSGI config for Python Anywhere deployment
"""
import os
import sys

# Add your project directory to the sys.path
path = '/home/kulalpavan/chitbot'
if path not in sys.path:
    sys.path.insert(0, path)

# Set environment variable for cloud deployment
os.environ['STORAGE_TYPE'] = 'cloud'

# Import your Flask app
from chitapp import create_app
application = create_app()
