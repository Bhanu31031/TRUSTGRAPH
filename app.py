"""
Flask API for Fraud Detection System
RESTful endpoints for transaction scoring, appeals, and administration
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid
from datetime import datetime, timedelta
import json

from config import config
from anomaly_detection import TrustGraph
from transaction_scoring import TransactionScoringEngine, RemediationLevel
from models import Base, User, Seller, Transaction, FraudCase, Appeal, Device, AuditLog


def create_app(config_name='development'):
    """Application factory"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Enable CORS
    CORS(app)
    
    # Database setup
    engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'])
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    
    # Global instances
    app.trust_graph = TrustGraph()
    app.scoring_engine = TransactionScoringEngine(app.trust_graph, app.config)
    
    # Middleware to get DB session
    def get_db():
        return SessionLocal()
    
    app.get_db = get_db
    
    # ==================== HEALTH CHECK ====================
    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()}), 200
    
    # ==================== TRANSACTION ENDPOINTS ====================
    
    @app.route('/api/v1/transactions/score', methods=['POST'])
    def score_transaction():
        """Score a transaction for fraud risk"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required = ['buyer_id', 'seller_id', 'amount']
            if not all(k in data for k in required):
                return jsonify({'error': 'Missing required fields'}), 400
            
            # Add transaction to graph
            transaction_id = str(uuid.uuid4())[:12]
            app.trust_graph.add_transaction(
                buyer_id=data['buyer_id'],
                seller_id=data['seller_id'],
                amount=data['amount'],
                device_id=data.get('device_id', 'unknown'),
                delivery_partner_id=data.get('delivery_partner_id'),
                transaction_data=data.get('metadata', {})
            )
            
            # Score the transaction
            transaction_data = {
                'transaction_id': transaction_id,
                **data
            }
            score = app.scoring_engine.score_transaction(transaction_data)
            
            # Save to database
            db = get_db()
            txn = Transaction(
                id=transaction_id,
                buyer_id=score.buyer_id,
                seller_id=score.seller_id,
                amount=score.amount,
                device_id=data.get('device_id'),
                risk_score=score.risk_score,
                fraud_decision=score.remediation_level.name.lower(),
                evidence=score.evidence,
                transaction_date=datetime.utcnow(),
                order_details=data.get('metadata', {}),
                payment_method=data.get('payment_method', 'unknown')
            )
            db.add(txn)
            db.commit()
            db.close()
            
            return jsonify({
                'transaction_id': transaction_id,
                'risk_score': score.risk_score,
                'remediation_level': score.remediation_level.name,
                'recommended_action': score.recommended_action,
                'evidence': score.evidence,
                'appeal_available': score.appeal_available
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/v1/transactions/<transaction_id>', methods=['GET'])
    def get_transaction(transaction_id):
        """Get transaction details"""
        try:
            db = get_db()
            txn = db.query(Transaction).filter_by(id=transaction_id).first()
            db.close()
            
            if not txn:
                return jsonify({'error': 'Transaction not found'}), 404
            
            return jsonify({
                'id': txn.id,
                'buyer_id': txn.buyer_id,
                'seller_id': txn.seller_id,
                'amount': txn.amount,
                'risk_score': txn.risk_score,
                'fraud_decision': txn.fraud_decision,
                'evidence': txn.evidence,
                'transaction_date': txn.transaction_date.isoformat(),
                'status': txn.transaction_status
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # ==================== ACTOR ENDPOINTS ====================
    
    @app.route('/api/v1/users', methods=['POST'])
    def create_user():
        """Register a new user"""
        try:
            data = request.get_json()
            
            user_id = str(uuid.uuid4())[:12]
            app.trust_graph.add_actor(user_id, 'user', data.get('metadata', {}))
            
            db = get_db()
            user = User(
                id=user_id,
                email=data.get('email'),
                name=data.get('name'),
                phone=data.get('phone')
            )
            db.add(user)
            db.commit()
            db.close()
            
            return jsonify({
                'user_id': user_id,
                'status': 'created',
                'message': 'User registered successfully'
            }), 201
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/v1/users/<user_id>/profile', methods=['GET'])
    def get_user_profile(user_id):
        """Get user profile and risk assessment"""
        try:
            profile = app.trust_graph.get_actor_profile(user_id)
            
            return jsonify({
                'user_id': user_id,
                'trust_score': profile['trust_score'],
                'fraud_risk': profile['fraud_risk'],
                'transaction_count': profile['transaction_count'],
                'anomalies': profile['anomalies'],
                'centrality': profile['centrality'],
                'is_verified': profile['is_verified']
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/v1/sellers', methods=['POST'])
    def create_seller():
        """Register a new seller"""
        try:
            data = request.get_json()
            
            seller_id = str(uuid.uuid4())[:12]
            app.trust_graph.add_actor(seller_id, 'seller', data.get('metadata', {}))
            
            db = get_db()
            seller = Seller(
                id=seller_id,
                email=data.get('email'),
                business_name=data.get('business_name'),
                phone=data.get('phone'),
                gst_number=data.get('gst_number')
            )
            db.add(seller)
            db.commit()
            db.close()
            
            return jsonify({
                'seller_id': seller_id,
                'status': 'created',
                'message': 'Seller registered successfully'
            }), 201
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/v1/sellers/<seller_id>/profile', methods=['GET'])
    def get_seller_profile(seller_id):
        """Get seller profile and risk assessment"""
        try:
            profile = app.trust_graph.get_actor_profile(seller_id)
            
            return jsonify({
                'seller_id': seller_id,
                'trust_score': profile['trust_score'],
                'fraud_risk': profile['fraud_risk'],
                'transaction_count': profile['transaction_count'],
                'anomalies': profile['anomalies'],
                'centrality': profile['centrality'],
                'is_verified': profile['is_verified']
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # ==================== VERIFICATION ENDPOINTS ====================
    
    @app.route('/api/v1/users/<user_id>/verify', methods=['POST'])
    def verify_user(user_id):
        """Mark user as verified"""
        try:
            db = get_db()
            user = db.query(User).filter_by(id=user_id).first()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            user.is_verified = True
            user.verification_date = datetime.utcnow()
            
            # Update trust graph
            if user_id in app.trust_graph.node_features:
                app.trust_graph.node_features[user_id]['is_verified'] = True
            
            db.commit()
            db.close()
            
            return jsonify({
                'user_id': user_id,
                'is_verified': True,
                'message': 'User verified successfully'
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # ==================== APPEAL ENDPOINTS ====================
    
    @app.route('/api/v1/appeals', methods=['POST'])
    def create_appeal():
        """File an appeal for a transaction"""
        try:
            data = request.get_json()
            
            appeal_id = str(uuid.uuid4())[:12]
            
            db = get_db()
            appeal = Appeal(
                id=appeal_id,
                transaction_id=data.get('transaction_id'),
                appellant_id=data.get('appellant_id'),
                appeal_reason=data.get('reason'),
                supporting_documents=data.get('documents', [])
            )
            db.add(appeal)
            db.commit()
            db.close()
            
            return jsonify({
                'appeal_id': appeal_id,
                'status': 'created',
                'message': 'Appeal received. Review within 48 hours.'
            }), 201
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/v1/appeals/<appeal_id>', methods=['GET'])
    def get_appeal_status(appeal_id):
        """Get appeal status"""
        try:
            db = get_db()
            appeal = db.query(Appeal).filter_by(id=appeal_id).first()
            db.close()
            
            if not appeal:
                return jsonify({'error': 'Appeal not found'}), 404
            
            return jsonify({
                'appeal_id': appeal_id,
                'status': appeal.status,
                'reason': appeal.appeal_reason,
                'appeal_date': appeal.appeal_date.isoformat(),
                'resolved_at': appeal.resolved_at.isoformat() if appeal.resolved_at else None
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # ==================== ANALYTICS ENDPOINTS ====================
    
    @app.route('/api/v1/analytics/summary', methods=['GET'])
    def get_analytics_summary():
        """Get fraud detection summary statistics"""
        try:
            db = get_db()
            
            total_txns = db.query(Transaction).count()
            flagged_txns = db.query(Transaction).filter(
                Transaction.fraud_decision != 'allow'
            ).count()
            total_cases = db.query(FraudCase).count()
            
            db.close()
            
            return jsonify({
                'total_transactions': total_txns,
                'flagged_transactions': flagged_txns,
                'fraud_rate': (flagged_txns / total_txns * 100) if total_txns > 0 else 0,
                'total_fraud_cases': total_cases,
                'system_status': 'operational'
            }), 200
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # ==================== ERROR HANDLERS ====================
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Endpoint not found'}), 404
    
    @app.errorhandler(500)
    def server_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    return app


if __name__ == '__main__':
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=5000)
