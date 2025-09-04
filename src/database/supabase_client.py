"""
Supabase REST API Client for Marketplace Data

This module provides a simple interface to interact with Supabase PostgreSQL
database using REST API calls instead of the official Python client.
"""

import os
import json
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SupabaseClient:
    """Simple Supabase REST API client for database operations."""
    
    def __init__(self, url: str = None, key: str = None):
        """
        Initialize Supabase client.
        
        Args:
            url: Supabase project URL (or from SUPABASE_URL env var)
            key: Supabase anon key (or from SUPABASE_KEY env var)
        """
        self.url = url or os.getenv('SUPABASE_URL')
        self.key = key or os.getenv('SUPABASE_KEY')
        
        if not self.url or not self.key:
            raise ValueError("Supabase URL and KEY are required. Set SUPABASE_URL and SUPABASE_KEY environment variables.")
        
        # Remove trailing slash from URL
        self.url = self.url.rstrip('/')
        self.rest_url = f"{self.url}/rest/v1"
        
        # Default headers for all requests
        self.headers = {
            'apikey': self.key,
            'Authorization': f'Bearer {self.key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        }
    
    def _request(self, method: str, endpoint: str, data: Dict = None, params: Dict = None) -> Dict:
        """
        Make HTTP request to Supabase REST API.
        
        Args:
            method: HTTP method (GET, POST, PATCH, DELETE)
            endpoint: API endpoint (e.g., '/categories')
            data: Request body data
            params: Query parameters
            
        Returns:
            Response data as dictionary
        """
        url = f"{self.rest_url}{endpoint}"
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=data,
                params=params,
                timeout=30
            )
            
            response.raise_for_status()
            
            # Handle empty responses
            if response.status_code == 204 or not response.text:
                return {}
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Supabase request failed: {method} {url} - {e}")
            raise Exception(f"Database request failed: {e}")
    
    # Categories operations
    def get_categories(self) -> List[Dict]:
        """Get all categories."""
        return self._request('GET', '/categories')
    
    def get_category(self, category_id: str = None, name: str = None) -> Optional[Dict]:
        """Get category by ID or name."""
        if category_id:
            params = {'id': f'eq.{category_id}'}
        elif name:
            params = {'name': f'eq.{name}'}
        else:
            raise ValueError("Either category_id or name must be provided")
        
        result = self._request('GET', '/categories', params=params)
        return result[0] if result else None
    
    def create_category(self, name: str, display_name: str, url: str = None) -> Dict:
        """Create a new category."""
        data = {
            'name': name,
            'display_name': display_name,
            'url': url
        }
        result = self._request('POST', '/categories', data=data)
        return result[0] if isinstance(result, list) else result
    
    def update_category_stats(self, category_id: str, stats: Dict) -> Dict:
        """Update category statistics."""
        data = {
            'total_products': stats.get('total_products'),
            'mean_price': stats.get('mean_price'),
            'median_price': stats.get('median_price'),
            'min_price': stats.get('min_price'),
            'max_price': stats.get('max_price'),
            'std_dev': stats.get('std_dev'),
            'analysis_type': stats.get('analysis_type')
        }
        
        # Remove None values
        data = {k: v for k, v in data.items() if v is not None}
        
        params = {'id': f'eq.{category_id}'}
        result = self._request('PATCH', '/categories', data=data, params=params)
        return result[0] if isinstance(result, list) else result
    
    # Products operations
    def get_products(self, category_id: str = None, range_type: str = None) -> List[Dict]:
        """Get products, optionally filtered by category or range."""
        params = {}
        if category_id:
            params['category_id'] = f'eq.{category_id}'
        if range_type:
            params['range_type'] = f'eq.{range_type}'
        
        return self._request('GET', '/products', params=params)
    
    def create_product(self, category_id: str, product_data: Dict) -> Dict:
        """Create a new product."""
        data = {
            'category_id': category_id,
            'name': product_data.get('name'),
            'brand': product_data.get('brand'),
            'price': product_data.get('price'),
            'rating': product_data.get('rating'),
            'reviews_count': product_data.get('reviews_count', 0),
            'url': product_data.get('url'),
            'range_type': product_data.get('range_type')
        }
        
        # Remove None values
        data = {k: v for k, v in data.items() if v is not None}
        
        result = self._request('POST', '/products', data=data)
        return result[0] if isinstance(result, list) else result
    
    def update_product_range(self, product_id: str, range_type: str) -> Dict:
        """Update product range assignment."""
        data = {'range_type': range_type}
        params = {'id': f'eq.{product_id}'}
        result = self._request('PATCH', '/products', data=data, params=params)
        return result[0] if isinstance(result, list) else result
    
    def bulk_create_products(self, products: List[Dict]) -> List[Dict]:
        """Create multiple products at once."""
        result = self._request('POST', '/products', data=products)
        return result if isinstance(result, list) else [result]
    
    def bulk_update_product_ranges(self, updates: List[Dict]) -> List[Dict]:
        """
        Bulk update product ranges.
        
        Args:
            updates: List of {'id': product_id, 'range_type': range}
        """
        # Supabase doesn't support bulk PATCH directly, so we'll use upsert
        # Convert to upsert format
        upsert_data = []
        for update in updates:
            upsert_data.append({
                'id': update['id'],
                'range_type': update['range_type']
            })
        
        # Use upsert with on_conflict parameter
        headers = {**self.headers, 'Prefer': 'resolution=merge-duplicates'}
        
        try:
            response = requests.post(
                f"{self.rest_url}/products",
                headers=headers,
                json=upsert_data,
                timeout=30
            )
            response.raise_for_status()
            return response.json() if response.text else []
        except requests.exceptions.RequestException as e:
            logger.error(f"Bulk update failed: {e}")
            raise Exception(f"Bulk update failed: {e}")
    
    def delete_products_by_category(self, category_id: str) -> bool:
        """Delete all products in a category."""
        params = {'category_id': f'eq.{category_id}'}
        try:
            self._request('DELETE', '/products', params=params)
            return True
        except Exception as e:
            logger.error(f"Failed to delete products: {e}")
            return False
    
    def delete_category(self, category_id: str) -> bool:
        """Delete a category by ID."""
        params = {'id': f'eq.{category_id}'}
        try:
            self._request('DELETE', '/categories', params=params)
            return True
        except Exception as e:
            logger.error(f"Failed to delete category: {e}")
            return False
    
    # Utility methods
    def execute_function(self, function_name: str, params: Dict = None) -> Any:
        """Execute a PostgreSQL function via RPC."""
        endpoint = f"/rpc/{function_name}"
        return self._request('POST', endpoint, data=params or {})
    
    def recalculate_category_stats(self, category_id: str) -> bool:
        """Recalculate category statistics using database function."""
        try:
            self.execute_function('recalculate_category_stats', {'cat_id': category_id})
            return True
        except Exception as e:
            logger.error(f"Failed to recalculate stats: {e}")
            return False


# Global client instance (will be initialized with environment variables)
db = None

def init_db(url: str = None, key: str = None) -> SupabaseClient:
    """Initialize global database client."""
    global db
    db = SupabaseClient(url, key)
    return db

def get_db() -> SupabaseClient:
    """Get global database client instance."""
    global db
    if db is None:
        db = SupabaseClient()
    return db
