# app/utils/helpers.py
from flask import jsonify

def create_response(message, data=None, status_code=200):
    """Create a standardized API response"""
    response = {'message': message}
    if data is not None:
        response['data'] = data
    return jsonify(response), status_code

def error_response(message, status_code=400):
    """Create a standardized error response"""
    return jsonify({'error': message}), status_code