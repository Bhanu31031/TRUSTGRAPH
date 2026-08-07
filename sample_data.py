"""
Sample data loader for testing the fraud detection system
Loads realistic e-commerce transaction patterns
"""
import random
import uuid
from datetime import datetime, timedelta
from anomaly_detection import TrustGraph


def load_sample_data(trust_graph: TrustGraph):
    """Load sample e-commerce actors and transactions"""
    
    print("Loading sample data...")
    
    # Create legitimate users
    legitimate_users = [
        ('user_1001', 'john.doe@example.com', 'John Doe'),
        ('user_1002', 'alice.smith@example.com', 'Alice Smith'),
        ('user_1003', 'bob.johnson@example.com', 'Bob Johnson'),
        ('user_1004', 'diana.williams@example.com', 'Diana Williams'),
        ('user_1005', 'charlie.brown@example.com', 'Charlie Brown'),
    ]
    
    for user_id, email, name in legitimate_users:
        trust_graph.add_actor(user_id, 'user', {
            'email': email,
            'name': name,
            'account_age_days': random.randint(100, 1000)
        })
        trust_graph.node_features[user_id]['is_verified'] = True
    
    # Create legitimate sellers
    legitimate_sellers = [
        ('seller_2001', 'Electronics Hub', 'electronics.hub@example.com'),
        ('seller_2002', 'Fashion Forward', 'fashion.fwd@example.com'),
        ('seller_2003', 'Home Essentials', 'home.ess@example.com'),
        ('seller_2004', 'Tech Supplies', 'tech.supplies@example.com'),
    ]
    
    for seller_id, business_name, email in legitimate_sellers:
        trust_graph.add_actor(seller_id, 'seller', {
            'business_name': business_name,
            'email': email,
            'gst': f"GST{random.randint(10000, 99999)}"
        })
        trust_graph.node_features[seller_id]['is_verified'] = True
    
    # Create suspicious users (fraudsters)
    suspicious_users = [
        ('fraud_user_5001', 'fake.account1@example.com', 'Fraud User 1'),
        ('fraud_user_5002', 'fake.account2@example.com', 'Fraud User 2'),
    ]
    
    for user_id, email, name in suspicious_users:
        trust_graph.add_actor(user_id, 'user', {
            'email': email,
            'name': name,
            'account_age_days': random.randint(1, 30)
        })
    
    # Create suspicious sellers
    suspicious_sellers = [
        ('fraud_seller_6001', 'Counterfeit Goods Co', 'fake.seller1@example.com'),
        ('fraud_seller_6002', 'Non-delivery Inc', 'fake.seller2@example.com'),
    ]
    
    for seller_id, business_name, email in suspicious_sellers:
        trust_graph.add_actor(seller_id, 'seller', {
            'business_name': business_name,
            'email': email
        })
    
    # Create devices
    devices = ['device_mobile_' + str(i) for i in range(1, 11)]
    
    print("\nGenerating transactions...")
    
    # Generate legitimate transactions
    txn_count = 0
    for _ in range(150):  # 150 legitimate transactions
        buyer = random.choice(legitimate_users)[0]
        seller = random.choice(legitimate_sellers)[0]
        device = random.choice(devices)
        amount = random.uniform(500, 10000)
        
        trust_graph.add_transaction(
            buyer_id=buyer,
            seller_id=seller,
            amount=amount,
            device_id=device,
            transaction_data={
                'item': random.choice(['Electronics', 'Clothing', 'Home', 'Books']),
                'category': random.choice(['Electronics', 'Apparel', 'Home Goods']),
                'quantity': random.randint(1, 5)
            }
        )
        txn_count += 1
    
    print(f"Created {txn_count} legitimate transactions")
    
    # Generate fraudulent patterns
    
    # Pattern 1: Rapid high-value transactions (User to multiple sellers)
    print("\nGenerating fraud patterns...")
    fraud_user_1 = 'fraud_user_5001'
    for i in range(8):
        seller = random.choice([s[0] for s in legitimate_sellers])
        trust_graph.add_transaction(
            buyer_id=fraud_user_1,
            seller_id=seller,
            amount=random.uniform(50000, 100000),  # Unusual amounts
            device_id=devices[0],
            transaction_data={'rush_delivery': True}
        )
        txn_count += 1
    
    print("Pattern 1: Rapid high-value transactions - CREATED")
    
    # Pattern 2: Collusion ring (multiple accounts buying from same fraudulent seller)
    fraud_seller_1 = 'fraud_seller_6001'
    for user_id in [u[0] for u in legitimate_users[:3]]:
        for _ in range(3):
            trust_graph.add_transaction(
                buyer_id=user_id,
                seller_id=fraud_seller_1,
                amount=random.uniform(1000, 5000),
                device_id=random.choice(devices),
                transaction_data={'counterfeit_risk': True}
            )
            txn_count += 1
    
    print("Pattern 2: Collusion ring detected - CREATED")
    
    # Pattern 3: Device churning (multiple accounts from same device)
    suspicious_device = 'device_fraud_001'
    for user_id in suspicious_users:
        trust_graph.add_transaction(
            buyer_id=user_id[0],
            seller_id=random.choice([s[0] for s in legitimate_sellers]),
            amount=random.uniform(5000, 15000),
            device_id=suspicious_device,
            transaction_data={'device_anomaly': True}
        )
        txn_count += 1
    
    print("Pattern 3: Device churning - CREATED")
    
    # Pattern 4: Return/refund abuse
    abuse_user = 'fraud_user_5002'
    for _ in range(10):
        trust_graph.add_transaction(
            buyer_id=abuse_user,
            seller_id=random.choice([s[0] for s in legitimate_sellers]),
            amount=random.uniform(5000, 20000),
            device_id=random.choice(devices),
            transaction_data={'high_return_risk': True}
        )
        txn_count += 1
    
    print("Pattern 4: Return/refund abuse - CREATED")
    
    print(f"\n✓ Total transactions loaded: {txn_count}")
    print(f"✓ Total actors: {len(trust_graph.graph.nodes())}")
    print(f"✓ Suspicious users: {len(suspicious_users)}")
    print(f"✓ Fraudulent sellers: {len(suspicious_sellers)}")
    
    return trust_graph


if __name__ == '__main__':
    graph = TrustGraph()
    load_sample_data(graph)
