"""Authentication routes for user login, logout, and token verification"""
from flask import request, jsonify, current_app
from datetime import datetime, timedelta
import jwt
from . import auth_bp
from ..models import db, User

def generate_token(user):
    """Generate JWT token for user"""
    payload = {
        'id': user.id,
        'username': user.username,
        'role': user.role,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    token = jwt.encode(
        payload,
        current_app.config['SECRET_KEY'],
        algorithm='HS256'
    )
    return token

def verify_token(token):
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(
            token,
            current_app.config['SECRET_KEY'],
            algorithms=['HS256']
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_token_from_request():
    """Extract token from request headers"""
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None
    
    try:
        # Format: "Bearer <token>"
        parts = auth_header.split()
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            return parts[1]
    except:
        pass
    
    return None


@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json() or {}

        demo_mode = current_app.config.get('DEMO_MODE', True)
        demo_username = current_app.config.get('DEMO_USERNAME', 'doctor')
        demo_password = current_app.config.get('DEMO_PASSWORD', 'doctor123')

        if data.get('demo'):
            # The demo button sends a flag, not a password.
            if not demo_mode:
                return jsonify({'error': 'The demo account is turned off.'}), 403
            username = demo_username
            password = demo_password
        else:
            username = data.get('username')
            password = data.get('password')

        if not username or not password:
            return jsonify({'error': 'Username and password required'}), 400

        # Block the demo account when demo mode is off
        if not demo_mode and username == demo_username:
            return jsonify({'error': 'The demo account is turned off.'}), 403

        # Find user
        user = User.query.filter_by(username=username).first()

        if not user or not user.check_password(password):
            return jsonify({'error': 'Incorrect username or password.'}), 401

        if not user.is_active:
            return jsonify({'error': 'User account is inactive'}), 403
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # Generate token
        token = generate_token(user)
        
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Login error: {e}')
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/verify', methods=['GET'])
def verify():
    """Verify current user token"""
    try:
        token = get_token_from_request()
        
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Get fresh user data
        user = User.query.get(payload['id'])
        if not user or not user.is_active:
            return jsonify({'error': 'User not found or inactive'}), 401
        
        return jsonify({
            'user': user.to_dict(),
            'token_valid': True
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'Token verify error: {e}')
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """User logout endpoint (token invalidation handled client-side)"""
    try:
        token = get_token_from_request()
        if not token:
            return jsonify({'message': 'Logout successful'}), 200
        
        payload = verify_token(token)
        if payload:
            user = User.query.get(payload['id'])
            if user:
                current_app.logger.info(f'User {user.username} logged out')
        
        return jsonify({'message': 'Logout successful'}), 200
    
    except Exception as e:
        current_app.logger.error(f'Logout error: {e}')
        return jsonify({'error': str(e)}), 500


# ==================== ADMIN-ONLY ENDPOINTS ====================

@auth_bp.route('/admin/users', methods=['GET'])
def list_users():
    """List all users (admin only)"""
    try:
        # Check authorization
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'admin':
            return jsonify({'error': 'Unauthorized: Admin access required'}), 403
        
        users = User.query.all()
        return jsonify({
            'users': [u.to_dict() for u in users]
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'List users error: {e}')
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/admin/users', methods=['POST'])
def create_user():
    """Create new clinical staff user (admin only)"""
    try:
        # Check authorization
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'admin':
            return jsonify({'error': 'Unauthorized: Admin access required'}), 403
        
        data = request.get_json()
        
        # Validate
        if not data.get('username') or not data.get('password') or not data.get('email'):
            return jsonify({'error': 'Username, password, and email required'}), 400
        
        # Check if exists
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already exists'}), 400
        
        # Create user
        user = User(
            username=data['username'],
            email=data['email'],
            full_name=data.get('full_name'),
            role=data.get('role', 'clinical'),  # admin or clinical
            is_active=True
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({
            'message': 'User created successfully',
            'user': user.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Create user error: {e}')
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/admin/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    """Update user (admin only)"""
    try:
        # Check authorization
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'admin':
            return jsonify({'error': 'Unauthorized: Admin access required'}), 403
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        
        # Update fields
        if 'full_name' in data:
            user.full_name = data['full_name']
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'role' in data:
            user.role = data['role']
        if 'password' in data:
            user.set_password(data['password'])
        
        db.session.commit()
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Update user error: {e}')
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/admin/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Delete user (admin only)"""
    try:
        # Check authorization
        token = get_token_from_request()
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        payload = verify_token(token)
        if not payload or payload.get('role') != 'admin':
            return jsonify({'error': 'Unauthorized: Admin access required'}), 403
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Prevent deleting last admin
        if user.role == 'admin':
            admin_count = User.query.filter_by(role='admin').count()
            if admin_count <= 1:
                return jsonify({'error': 'Cannot delete last admin user'}), 400
        
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({'message': 'User deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Delete user error: {e}')
        return jsonify({'error': str(e)}), 500
