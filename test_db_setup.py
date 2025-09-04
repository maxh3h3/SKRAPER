#!/usr/bin/env python3
"""
Test script to verify database setup and integration.
Run this to test the Supabase connection before full migration.
"""

import os
from dotenv import load_dotenv
from src.database.supabase_client import SupabaseClient

def test_database_connection():
    """Test basic database operations."""
    print("🔍 Testing Supabase Database Connection...")
    
    # Load environment variables
    load_dotenv()
    
    # Check environment variables
    url = os.getenv('SUPABASE_URL')
    key = os.getenv('SUPABASE_KEY')
    
    if not url or not key:
        print("❌ Missing environment variables!")
        print("Please set SUPABASE_URL and SUPABASE_KEY in your environment or .env file")
        print("Example:")
        print("SUPABASE_URL=https://your-project.supabase.co")
        print("SUPABASE_KEY=your-anon-key-here")
        return False
    
    try:
        # Initialize client
        db = SupabaseClient(url, key)
        print(f"✅ Client initialized with URL: {url[:30]}...")
        
        # Test connection by getting categories
        categories = db.get_categories()
        print(f"✅ Database connection successful!")
        print(f"📊 Found {len(categories)} categories:")
        
        for category in categories:
            print(f"   - {category['display_name']} ({category['name']}) - {category.get('total_products', 0)} products")
        
        # Test creating a test category
        print("\n🧪 Testing category creation...")
        test_category = db.create_category(
            name="test_category",
            display_name="Test Category",
            url="https://example.com/test"
        )
        print(f"✅ Test category created: {test_category['id']}")
        
        # Test creating a test product
        print("\n🧪 Testing product creation...")
        test_product = db.create_product(test_category['id'], {
            'name': 'Test Product',
            'brand': 'Test Brand',
            'price': 99.99,
            'rating': 4.5,
            'reviews_count': 100,
            'url': 'https://example.com/product',
            'range_type': 'mid'
        })
        print(f"✅ Test product created: {test_product['id']}")
        
        # Test getting products
        products = db.get_products(category_id=test_category['id'])
        print(f"✅ Found {len(products)} products in test category")
        
        # Clean up test data
        print("\n🧹 Cleaning up test data...")
        db.delete_products_by_category(test_category['id'])
        print("✅ Test data cleaned up")
        
        print("\n🎉 All database tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_database_connection()
    exit(0 if success else 1)
