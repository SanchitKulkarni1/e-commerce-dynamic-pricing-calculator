"""
Database layer for storing pricing history and decisions.
Uses SQLite for simplicity (can be swapped for PostgreSQL).
"""
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

DATABASE_FILE = "pricing_history.db"


class PricingDatabase:
    """SQLite database for pricing history and audit trails"""
    
    def __init__(self, db_file: str = DATABASE_FILE):
        self.db_file = db_file
        self.init_tables()
    
    def init_tables(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Pricing decisions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS pricing_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                cost_price REAL NOT NULL,
                suggested_price REAL NOT NULL,
                final_price REAL NOT NULL,
                status TEXT NOT NULL,
                auditor_decision TEXT NOT NULL,
                risk_score REAL NOT NULL,
                price_confidence REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Competitor prices table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS competitor_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                decision_id INTEGER NOT NULL,
                competitor_price REAL NOT NULL,
                platform TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(decision_id) REFERENCES pricing_decisions(id)
            )
        ''')
        
        # Audit log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                decision_id INTEGER,
                agent_phase TEXT NOT NULL,
                message TEXT NOT NULL,
                log_level TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(decision_id) REFERENCES pricing_decisions(id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized: {self.db_file}")
    
    def save_pricing_decision(self, state: Dict[str, Any]) -> int:
        """Save a complete pricing decision to database"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO pricing_decisions 
            (product_id, product_name, cost_price, suggested_price, final_price, 
             status, auditor_decision, risk_score, price_confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            state.get('product_id'),
            state.get('product_name', 'Unknown'),
            state.get('cost_price', 0),
            state.get('suggested_price', 0),
            state.get('final_price', 0),
            state.get('status', 'UNKNOWN'),
            state.get('auditor_decision', 'UNKNOWN'),
            state.get('risk_score', 0),
            state.get('price_confidence', 0),
        ))
        
        decision_id = cursor.lastrowid
        
        # Save competitor prices
        for price in state.get('competitor_prices', []):
            cursor.execute('''
                INSERT INTO competitor_prices (decision_id, competitor_price, platform)
                VALUES (?, ?, ?)
            ''', (decision_id, price, 'unknown'))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Saved pricing decision {decision_id} for {state.get('product_name')}")
        return decision_id
    
    def get_latest_decision(self, product_id: int) -> Optional[Dict[str, Any]]:
        """Get the latest pricing decision for a product"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM pricing_decisions 
            WHERE product_id = ? 
            ORDER BY created_at DESC 
            LIMIT 1
        ''', (product_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return {
            'id': row[0],
            'product_id': row[1],
            'product_name': row[2],
            'cost_price': row[3],
            'suggested_price': row[4],
            'final_price': row[5],
            'status': row[6],
            'auditor_decision': row[7],
            'risk_score': row[8],
            'price_confidence': row[9],
            'created_at': row[10],
        }
    
    def get_all_decisions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent pricing decisions"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM pricing_decisions 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                'id': row[0],
                'product_id': row[1],
                'product_name': row[2],
                'cost_price': row[3],
                'suggested_price': row[4],
                'final_price': row[5],
                'status': row[6],
                'auditor_decision': row[7],
                'risk_score': row[8],
                'price_confidence': row[9],
                'created_at': row[10],
            }
            for row in rows
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get overall statistics"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Total decisions
        cursor.execute('SELECT COUNT(*) FROM pricing_decisions')
        total = cursor.fetchone()[0]
        
        # Approved/Rejected/Escalated
        cursor.execute('SELECT auditor_decision, COUNT(*) FROM pricing_decisions GROUP BY auditor_decision')
        decisions = dict(cursor.fetchall())
        
        # Avg risk score
        cursor.execute('SELECT AVG(risk_score) FROM pricing_decisions')
        avg_risk = cursor.fetchone()[0] or 0
        
        # Avg confidence
        cursor.execute('SELECT AVG(price_confidence) FROM pricing_decisions')
        avg_confidence = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            'total_decisions': total,
            'decisions_by_type': decisions,
            'avg_risk_score': avg_risk,
            'avg_price_confidence': avg_confidence,
        }
