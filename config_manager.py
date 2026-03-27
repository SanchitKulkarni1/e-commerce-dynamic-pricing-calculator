"""
Configuration for monitored products and pricing settings.
Edit this file to add/remove products for automatic monitoring.
"""

import json
import os
from typing import List, Dict, Any

CONFIG_FILE = "config.json"


class PricingConfig:
    """Manage monitored products and pricing configuration"""
    
    def __init__(self, config_file: str = CONFIG_FILE):
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        
        # Default config
        return {
            "scheduler": {
                "enabled": True,
                "interval_days": 2,
                "run_on_startup": True,
                "startup_delay_seconds": 10
            },
            "pricing_rules": {
                "min_margin_percent": 5,
                "max_margin_percent": 100,
                "competitor_undercut_percent": 5,
                "risk_threshold_approve": 0.6,
                "risk_threshold_escalate": 0.8
            },
            "monitored_products": [
                {
                    "product_id": 1,
                    "product_name": "Premium Wireless Headphones",
                    "cost_price": 5000.0,
                    "competitor_urls": [
                        "https://amazon.in/product/headphones-1",
                        "https://flipkart.com/product/headphones-2",
                        "https://myntra.com/product/headphones-3"
                    ],
                    "enabled": True
                },
                {
                    "product_id": 2,
                    "product_name": "Smartphone Case",
                    "cost_price": 200.0,
                    "competitor_urls": [
                        "https://amazon.in/product/case-1",
                        "https://flipkart.com/product/case-2"
                    ],
                    "enabled": False
                }
            ],
            "api": {
                "host": "0.0.0.0",
                "port": 8000,
                "log_level": "INFO"
            },
            "database": {
                "file": "pricing_history.db",
                "backup_enabled": True,
                "backup_days": 7
            }
        }
    
    def save_config(self):
        """Save configuration to JSON file"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get_monitored_products(self) -> List[Dict[str, Any]]:
        """Get all enabled monitored products"""
        products = self.config.get("monitored_products", [])
        return [p for p in products if p.get("enabled", True)]
    
    def add_product(self, product: Dict[str, Any]) -> bool:
        """Add a new product to monitoring"""
        if "product_id" not in product:
            return False
        
        self.config["monitored_products"].append(product)
        self.save_config()
        return True
    
    def remove_product(self, product_id: int) -> bool:
        """Remove a product from monitoring"""
        products = self.config.get("monitored_products", [])
        self.config["monitored_products"] = [
            p for p in products if p.get("product_id") != product_id
        ]
        self.save_config()
        return True
    
    def update_product(self, product_id: int, updates: Dict[str, Any]) -> bool:
        """Update product configuration"""
        products = self.config.get("monitored_products", [])
        for i, p in enumerate(products):
            if p.get("product_id") == product_id:
                products[i].update(updates)
                self.config["monitored_products"] = products
                self.save_config()
                return True
        return False
    
    def get_pricing_rules(self) -> Dict[str, Any]:
        """Get pricing configuration"""
        return self.config.get("pricing_rules", {})
    
    def get_scheduler_config(self) -> Dict[str, Any]:
        """Get scheduler configuration"""
        return self.config.get("scheduler", {})


# Create default config on first run
if __name__ == "__main__":
    config = PricingConfig()
    
    # Save default config
    config.save_config()
    
    print("✅ Configuration file created: config.json")
    print("\nMonitored Products:")
    for product in config.get_monitored_products():
        print(f"  - {product['product_name']} (ID: {product['product_id']})")
    
    print("\nPricing Rules:")
    for rule, value in config.get_pricing_rules().items():
        print(f"  - {rule}: {value}")
    
    print("\n🎯 Edit config.json to add/modify products and rules")
