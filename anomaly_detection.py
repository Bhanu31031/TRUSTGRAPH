"""
Graph-based Anomaly Detection Module
Implements fraud detection using network analysis and behavioral patterns
"""
import networkx as nx
import numpy as np
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Set

class TrustGraph:
    """
    Multi-actor trust graph for fraud detection
    Nodes: users, sellers, delivery partners, devices
    Edges: transactions, ratings, interactions
    """
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self.node_features = defaultdict(dict)
        self.transaction_history = []
        self.fraud_patterns = set()
        
    def add_actor(self, actor_id: str, actor_type: str, metadata: dict = None):
        """Add an actor (user, seller, delivery partner, device) to the graph"""
        self.graph.add_node(actor_id)
        self.node_features[actor_id] = {
            'type': actor_type,
            'created_at': datetime.now(),
            'metadata': metadata or {},
            'transaction_count': 0,
            'fraud_score': 0.0,
            'is_verified': False
        }
    
    def add_transaction(self, buyer_id: str, seller_id: str, amount: float, 
                       device_id: str, delivery_partner_id: str = None, 
                       transaction_data: dict = None):
        """Add a transaction edge with metadata"""
        edge_data = {
            'amount': amount,
            'device_id': device_id,
            'delivery_partner_id': delivery_partner_id,
            'timestamp': datetime.now(),
            'metadata': transaction_data or {},
            'is_flagged': False
        }
        
        self.graph.add_edge(buyer_id, seller_id, **edge_data)
        self.transaction_history.append({
            'buyer': buyer_id,
            'seller': seller_id,
            **edge_data
        })
        
        # Update transaction counts
        self.node_features[buyer_id]['transaction_count'] += 1
        self.node_features[seller_id]['transaction_count'] += 1
    
    def detect_collusion_rings(self, min_ring_size: int = 3) -> List[Set]:
        """Detect potential collusion rings (coordinated fraud patterns)"""
        collusion_rings = []
        
        for node in self.graph.nodes():
            # Look for cycles involving this node
            try:
                cycles = nx.simple_cycles(self.graph, length_bound=min_ring_size)
                for cycle in cycles:
                    if node in cycle and len(cycle) >= min_ring_size:
                        collusion_rings.append(set(cycle))
            except:
                pass
        
        return collusion_rings
    
    def detect_anomalies(self, actor_id: str, window_days: int = 30) -> Dict:
        """Detect behavioral anomalies for an actor"""
        anomalies = {
            'sudden_volume_spike': False,
            'unusual_amount': False,
            'geographic_anomaly': False,
            'device_mismatch': False,
            'rapid_transactions': False,
            'seller_concentration': False,
            'new_device_usage': False,
            'high_refund_rate': False
        }
        
        # Get recent transactions
        cutoff_time = datetime.now() - timedelta(days=window_days)
        recent_txns = [t for t in self.transaction_history 
                      if t['buyer'] == actor_id and t['timestamp'] > cutoff_time]
        
        if not recent_txns:
            return anomalies
        
        # Volume spike detection
        avg_daily_txns = len(recent_txns) / window_days
        if len(recent_txns) > avg_daily_txns * 5:
            anomalies['sudden_volume_spike'] = True
        
        # Unusual amount
        amounts = [t['amount'] for t in recent_txns]
        if amounts:
            mean_amount = np.mean(amounts)
            std_amount = np.std(amounts)
            if std_amount > 0:
                for amount in amounts[-5:]:  # Last 5 transactions
                    if abs(amount - mean_amount) > 3 * std_amount:
                        anomalies['unusual_amount'] = True
        
        # Seller concentration (many transactions to same seller)
        seller_counts = defaultdict(int)
        for t in recent_txns:
            seller_counts[t['seller']] += 1
        
        if seller_counts and max(seller_counts.values()) > len(recent_txns) * 0.7:
            anomalies['seller_concentration'] = True
        
        # Rapid consecutive transactions
        if len(recent_txns) >= 3:
            for i in range(len(recent_txns) - 2):
                time_diff = (recent_txns[i+1]['timestamp'] - 
                           recent_txns[i]['timestamp']).total_seconds() / 60
                if time_diff < 5:  # Less than 5 minutes
                    anomalies['rapid_transactions'] = True
        
        return anomalies
    
    def calculate_trust_score(self, actor_id: str) -> float:
        """Calculate trust score (0-1, higher is more trustworthy)"""
        features = self.node_features.get(actor_id, {})
        
        trust_score = 1.0
        
        # Account age factor
        if 'created_at' in features:
            age_days = (datetime.now() - features['created_at']).days
            account_age_factor = min(1.0, age_days / 365)  # Max 1 year
            trust_score *= (0.3 + 0.7 * account_age_factor)
        
        # Transaction history
        txn_count = features.get('transaction_count', 0)
        if txn_count < 5:
            trust_score *= 0.5
        elif txn_count < 20:
            trust_score *= 0.8
        
        # Verification status
        if features.get('is_verified', False):
            trust_score *= 1.1  # Slight boost
        
        return min(1.0, max(0.0, trust_score))
    
    def calculate_fraud_risk(self, actor_id: str) -> float:
        """Calculate fraud risk score (0-1, higher is more risky)"""
        anomalies = self.detect_anomalies(actor_id)
        anomaly_count = sum(1 for v in anomalies.values() if v)
        
        base_risk = anomaly_count / len(anomalies)
        trust_score = self.calculate_trust_score(actor_id)
        
        # Risk inversely related to trust
        fraud_risk = base_risk * (1 - trust_score * 0.5)
        
        return min(1.0, max(0.0, fraud_risk))
    
    def get_network_centrality(self, actor_id: str) -> Dict:
        """Calculate network centrality measures"""
        try:
            return {
                'degree_centrality': nx.degree_centrality(self.graph).get(actor_id, 0),
                'betweenness_centrality': nx.betweenness_centrality(self.graph).get(actor_id, 0),
                'closeness_centrality': nx.closeness_centrality(self.graph).get(actor_id, 0)
            }
        except:
            return {
                'degree_centrality': 0,
                'betweenness_centrality': 0,
                'closeness_centrality': 0
            }
    
    def get_actor_profile(self, actor_id: str) -> Dict:
        """Get complete profile for an actor"""
        features = self.node_features.get(actor_id, {})
        anomalies = self.detect_anomalies(actor_id)
        centrality = self.get_network_centrality(actor_id)
        
        return {
            'actor_id': actor_id,
            'type': features.get('type'),
            'created_at': features.get('created_at'),
            'transaction_count': features.get('transaction_count', 0),
            'trust_score': self.calculate_trust_score(actor_id),
            'fraud_risk': self.calculate_fraud_risk(actor_id),
            'anomalies': anomalies,
            'centrality': centrality,
            'is_verified': features.get('is_verified', False)
        }
