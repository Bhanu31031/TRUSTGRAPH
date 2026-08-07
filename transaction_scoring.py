"""
Transaction Risk Scoring Engine
Provides decision framework for fraud mitigation
"""
from typing import Dict, List, Tuple
from enum import Enum
from datetime import datetime
from dataclasses import dataclass

class RemediationLevel(Enum):
    """Graduated remediation levels"""
    ALLOW = 0
    STEP_UP_VERIFICATION = 1  # Soft intervention
    PAYOUT_HOLD = 2
    SUSPENSION = 3  # Hard intervention


@dataclass
class TransactionScore:
    """Transaction risk score with detailed reasoning"""
    transaction_id: str
    buyer_id: str
    seller_id: str
    amount: float
    risk_score: float  # 0-1
    remediation_level: RemediationLevel
    evidence: List[str]
    recommended_action: str
    appeal_available: bool
    appeal_deadline: datetime = None


class TransactionScoringEngine:
    """Scores transactions and recommends actions"""
    
    def __init__(self, trust_graph, config):
        self.trust_graph = trust_graph
        self.config = config
        self.transaction_log = []
    
    def score_transaction(self, transaction_data: Dict) -> TransactionScore:
        """
        Score a transaction for fraud risk
        
        Args:
            transaction_data: {
                'transaction_id': str,
                'buyer_id': str,
                'seller_id': str,
                'amount': float,
                'device_id': str,
                'delivery_partner_id': str,
                'metadata': dict
            }
        
        Returns:
            TransactionScore with risk assessment and recommendation
        """
        buyer_id = transaction_data['buyer_id']
        seller_id = transaction_data['seller_id']
        amount = transaction_data['amount']
        transaction_id = transaction_data.get('transaction_id', '')
        
        # Get actor profiles
        buyer_profile = self.trust_graph.get_actor_profile(buyer_id)
        seller_profile = self.trust_graph.get_actor_profile(seller_id)
        
        # Calculate component risk scores
        buyer_risk = buyer_profile['fraud_risk']
        seller_risk = seller_profile['fraud_risk']
        amount_risk = self._calculate_amount_risk(buyer_id, amount)
        anomaly_risk = self._calculate_anomaly_risk(buyer_profile, seller_profile)
        network_risk = self._calculate_network_risk(buyer_id, seller_id)
        
        # Weighted average risk score
        risk_weights = {
            'buyer_risk': 0.35,
            'seller_risk': 0.25,
            'amount_risk': 0.15,
            'anomaly_risk': 0.15,
            'network_risk': 0.10
        }
        
        overall_risk = (
            buyer_risk * risk_weights['buyer_risk'] +
            seller_risk * risk_weights['seller_risk'] +
            amount_risk * risk_weights['amount_risk'] +
            anomaly_risk * risk_weights['anomaly_risk'] +
            network_risk * risk_weights['network_risk']
        )
        
        # Determine remediation level
        remediation_level, recommended_action = self._get_remediation(
            overall_risk, 
            buyer_profile, 
            seller_profile
        )
        
        # Build evidence trail
        evidence = self._build_evidence_trail(
            transaction_data,
            buyer_profile,
            seller_profile,
            {
                'buyer_risk': buyer_risk,
                'seller_risk': seller_risk,
                'amount_risk': amount_risk,
                'anomaly_risk': anomaly_risk,
                'network_risk': network_risk
            }
        )
        
        # Appeals available for soft interventions
        appeal_available = remediation_level in [
            RemediationLevel.STEP_UP_VERIFICATION,
            RemediationLevel.PAYOUT_HOLD
        ]
        
        score = TransactionScore(
            transaction_id=transaction_id,
            buyer_id=buyer_id,
            seller_id=seller_id,
            amount=amount,
            risk_score=overall_risk,
            remediation_level=remediation_level,
            evidence=evidence,
            recommended_action=recommended_action,
            appeal_available=appeal_available
        )
        
        self.transaction_log.append(score)
        return score
    
    def _calculate_amount_risk(self, buyer_id: str, amount: float) -> float:
        """Calculate risk based on transaction amount"""
        profile = self.trust_graph.get_actor_profile(buyer_id)
        txn_count = profile['transaction_count']
        
        if txn_count == 0:
            return 0.3
        
        # Get average transaction amount
        buyer_txns = [t for t in self.trust_graph.transaction_history 
                     if t['buyer'] == buyer_id]
        
        if not buyer_txns:
            return 0.2
        
        avg_amount = sum(t['amount'] for t in buyer_txns) / len(buyer_txns)
        
        if avg_amount == 0:
            return 0.1
        
        # Risk increases if amount is significantly higher than average
        ratio = amount / avg_amount
        if ratio > 5:
            return 0.8
        elif ratio > 3:
            return 0.6
        elif ratio > 2:
            return 0.4
        else:
            return 0.1
    
    def _calculate_anomaly_risk(self, buyer_profile: Dict, seller_profile: Dict) -> float:
        """Calculate risk based on behavioral anomalies"""
        buyer_anomalies = buyer_profile['anomalies']
        anomaly_count = sum(1 for v in buyer_anomalies.values() if v)
        
        # More anomalies = higher risk
        return min(1.0, anomaly_count / len(buyer_anomalies))
    
    def _calculate_network_risk(self, buyer_id: str, seller_id: str) -> float:
        """Calculate risk based on network patterns (collusion, rings, etc.)"""
        buyer_centrality = self.trust_graph.get_network_centrality(buyer_id)
        seller_centrality = self.trust_graph.get_network_centrality(seller_id)
        
        # High centrality can indicate coordinated activity
        buyer_centrality_score = buyer_centrality.get('degree_centrality', 0)
        seller_centrality_score = seller_centrality.get('degree_centrality', 0)
        
        if buyer_centrality_score > 0.7 and seller_centrality_score > 0.7:
            return 0.6  # High-centrality connection
        elif buyer_centrality_score > 0.5 or seller_centrality_score > 0.5:
            return 0.3
        else:
            return 0.1
    
    def _get_remediation(self, risk_score: float, buyer_profile: Dict, 
                        seller_profile: Dict) -> Tuple[RemediationLevel, str]:
        """Determine remediation level based on risk"""
        threshold_soft = self.config.RISK_THRESHOLD_SOFT
        threshold_hard = self.config.RISK_THRESHOLD_HARD
        
        if risk_score >= threshold_hard:
            if buyer_profile['fraud_risk'] > 0.8 or seller_profile['fraud_risk'] > 0.8:
                return (
                    RemediationLevel.SUSPENSION,
                    "Account suspended due to high fraud risk. Appeal available within 48 hours."
                )
            else:
                return (
                    RemediationLevel.PAYOUT_HOLD,
                    "Payout held pending verification. Review expected within 24 hours."
                )
        elif risk_score >= threshold_soft:
            return (
                RemediationLevel.STEP_UP_VERIFICATION,
                "Additional verification required: OTP/email confirmation + device check."
            )
        else:
            return (
                RemediationLevel.ALLOW,
                "Transaction approved. Standard processing."
            )
    
    def _build_evidence_trail(self, transaction_data: Dict, buyer_profile: Dict,
                             seller_profile: Dict, risk_components: Dict) -> List[str]:
        """Build human-readable evidence trail for auditability"""
        evidence = []
        
        # Risk component evidence
        if risk_components['buyer_risk'] > 0.5:
            evidence.append(
                f"Buyer risk score: {risk_components['buyer_risk']:.2f} "
                f"({buyer_profile['transaction_count']} historical transactions)"
            )
        
        if risk_components['seller_risk'] > 0.5:
            evidence.append(
                f"Seller risk score: {risk_components['seller_risk']:.2f} "
                f"({seller_profile['transaction_count']} historical transactions)"
            )
        
        if risk_components['amount_risk'] > 0.5:
            evidence.append(
                f"Unusual amount: Transaction of ₹{transaction_data['amount']} "
                "deviates from historical pattern"
            )
        
        # Anomaly-based evidence
        for anomaly_type, is_present in buyer_profile['anomalies'].items():
            if is_present:
                evidence.append(f"Behavioral anomaly detected: {anomaly_type}")
        
        # Network evidence
        if risk_components['network_risk'] > 0.5:
            evidence.append(
                "High-centrality network connection detected. "
                "May indicate coordinated activity."
            )
        
        # Verification status
        if not buyer_profile['is_verified']:
            evidence.append("Buyer account not verified")
        
        if not seller_profile['is_verified']:
            evidence.append("Seller account not verified")
        
        return evidence if evidence else ["Transaction appears normal. Low fraud indicators."]
    
    def get_transaction_history(self, actor_id: str = None) -> List[TransactionScore]:
        """Get transaction scoring history"""
        if actor_id:
            return [t for t in self.transaction_log 
                   if t.buyer_id == actor_id or t.seller_id == actor_id]
        return self.transaction_log
    
    def get_appeal_request(self, transaction_id: str) -> Dict:
        """Handle appeal for a transaction"""
        transaction = None
        for t in self.transaction_log:
            if t.transaction_id == transaction_id:
                transaction = t
                break
        
        if not transaction:
            return {'error': 'Transaction not found'}
        
        if not transaction.appeal_available:
            return {'error': 'Appeals not available for this transaction'}
        
        return {
            'transaction_id': transaction_id,
            'status': 'appeal_received',
            'message': 'Your appeal has been received. Review will be completed within 24-48 hours.',
            'evidence': transaction.evidence,
            'contact': 'appeal@fraudsystem.com'
        }
