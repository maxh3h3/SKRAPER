"""
Flask Dashboard for Marketplace Analysis

This module provides a web interface to display scraped data,
statistical analysis, and visualizations.
"""

from flask import Flask, render_template, jsonify, request, send_from_directory
import json
import os
import logging
import sys
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.analytics.statistics import PriceAnalyzer
from src.analytics.visualizer import DataVisualizer
# Removed categories scraper - using manual URL input instead
from src.scraper.kaspi_scraper import KaspiScraper
from src.database.supabase_client import get_db, init_db

app = Flask(__name__)

# Configuration
DATA_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
RAW_DATA_DIR = os.path.join(DATA_DIR, 'raw')
VISUALIZATIONS_DIR = os.path.join(DATA_DIR, 'visualizations')
ANALYSIS_DIR = os.path.join(DATA_DIR, 'analysis')

# Ensure directories exist (still needed for visualizations)
os.makedirs(RAW_DATA_DIR, exist_ok=True)
os.makedirs(VISUALIZATIONS_DIR, exist_ok=True)
os.makedirs(ANALYSIS_DIR, exist_ok=True)

# Initialize database connection
try:
    db = init_db()
    logging.info("Database connection initialized successfully")
except Exception as e:
    logging.warning(f"Database connection failed: {e}. Running in fallback mode.")
    db = None


# Legacy JSON file functions removed - using database only


@app.route('/')
def index():
    """Main dashboard page showing available categories."""
    try:
        categories = db.get_categories()
        # Convert to format expected by template
        data_files = []
        for category in categories:
            # Skip test categories
            if category['name'] == 'test_category':
                continue
                
            analysis_type = 'none'
            if category.get('analysis_type'):
                analysis_type = 'manual' if category['analysis_type'] == 'manual_categorization' else 'auto'
            
            data_files.append({
                'filename': category['name'],  # Remove .json extension
                'analysis_type': analysis_type,
                'display_name': category['display_name'],
                'total_products': category.get('total_products', 0)
            })
        return render_template('index.html', data_files=data_files)
        
    except Exception as e:
        logging.error(f"Database error: {e}")
        return jsonify({'error': 'Database connection failed'}), 500


# Legacy /api/data endpoint removed - use /api/products instead


@app.route('/api/analysis/<filename>')
def get_analysis(filename: str):
    """API endpoint to get analysis data from database."""
    try:
        # Extract category name from filename
        category_name = filename.replace('.json', '')
        
        # Get category from database
        category = db.get_category(name=category_name)
        if not category:
            return jsonify({'error': 'Category not found'}), 404
        
        # Get products for this category
        products = db.get_products(category_id=category['id'])
        
        if not products:
            return jsonify({'error': 'No products found for analysis'}), 404
        
        # Check if this category has manual categorization
        if category.get('analysis_type') == 'manual_categorization':
            # Group products by range first
            products_by_range = {}
            for product in products:
                range_type = product.get('range_type', 'none')
                if range_type not in products_by_range:
                    products_by_range[range_type] = []
                products_by_range[range_type].append(product)
            
            # Count outliers (products with range_type = 'outliers')
            outliers_count = len(products_by_range.get('outliers', []))
            
            # Calculate statistics for each range
            categories_with_stats = {}
            for range_type, range_products in products_by_range.items():
                if range_products:
                    prices = [p['price'] for p in range_products]
                    categories_with_stats[range_type] = {
                        'count': len(range_products),
                        'statistics': {
                            'min': min(prices),
                            'max': max(prices),
                            'mean': sum(prices) / len(prices),
                            'median': sorted(prices)[len(prices) // 2] if len(prices) % 2 == 1 else 
                                     (sorted(prices)[len(prices) // 2 - 1] + sorted(prices)[len(prices) // 2]) / 2
                        },
                        'products': range_products
                    }
            
            # Return manual categorization analysis in expected format
            analysis_data = {
                'analysis_type': 'manual_categorization',
                'overall_statistics': {
                    'total_products': len(products),
                    'active_products': len(products) - outliers_count,
                    'outliers': outliers_count,
                    'mean_price': category.get('mean_price'),
                    'median_price': category.get('median_price'),
                    'std_dev': category.get('std_dev')
                },
                'categories': categories_with_stats,
                'category_comparison': {}  # Could be populated if needed
            }
            
            return jsonify(analysis_data)
        else:
            # Return basic product data for categories without analysis
            return jsonify({
                'analysis_type': 'none',
                'basic_statistics': {
                    'count': len(products),
                    'mean': category.get('mean_price'),
                    'median': category.get('median_price'),
                    'std_dev': category.get('std_dev')
                },
                'products': products
            })
        
    except Exception as e:
        logging.error(f"Error getting analysis: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/visualizations/<filename>')
def get_visualizations(filename: str):
    """API endpoint to get visualization files."""
    try:
        # Check if visualizations exist
        visualization_files = []
        if os.path.exists(VISUALIZATIONS_DIR):
            for file in os.listdir(VISUALIZATIONS_DIR):
                if file.endswith('.png'):
                    visualization_files.append(file)
        
        return jsonify(visualization_files)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/visualizations/<filename>')
def serve_visualization(filename: str):
    """Serve visualization images."""
    return send_from_directory(VISUALIZATIONS_DIR, filename)


@app.route('/api/generate_visualizations/<filename>')
def generate_visualizations(filename: str):
    """API endpoint to generate visualizations for a data file."""
    try:
        file_path = os.path.join(RAW_DATA_DIR, filename)
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Create visualizations
            visualizer = DataVisualizer(data, VISUALIZATIONS_DIR)
            visualizations = visualizer.create_all_visualizations()
            
            return jsonify({
                'success': True,
                'visualizations': visualizations,
                'message': f'Generated {len(visualizations)} visualizations'
            })
        else:
            return jsonify({'error': 'Data file not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/products/<filename>')
def get_products(filename: str):
    """API endpoint to get detailed product information with range data."""
    try:
        # Extract category name from filename
        category_name = filename.replace('.json', '')
        
        # Get category from database
        category = db.get_category(name=category_name)
        if not category:
            return jsonify({'error': 'Category not found'}), 404
        
        # Get products for this category
        products = db.get_products(category_id=category['id'])
        
        # Add index to each product for easier reference and format range_type as range
        for i, product in enumerate(products):
            product['index'] = i + 1
            product['range'] = product.get('range_type')  # Frontend expects 'range' field
        
        return jsonify(products)
        
    except Exception as e:
        logging.error(f"Error getting products: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/validate_category', methods=['POST'])
def validate_category():
    """Validate a Kaspi.kz category URL"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'valid': False, 'error': 'URL is required'}), 400
        
        # Basic URL validation
        if not url.startswith('https://kaspi.kz/shop/c/'):
            return jsonify({
                'valid': False, 
                'error': 'URL must be a Kaspi.kz category URL (https://kaspi.kz/shop/c/...)'
            }), 400
        
        # Extract category name from URL
        try:
            import urllib.parse
            url_path = url.replace('https://kaspi.kz/shop/c/', '').rstrip('/')
            category_name = urllib.parse.unquote(url_path).replace('%20', ' ').title()
            
            # Test if the URL is accessible
            import requests
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                # Quick check if it's actually a category page
                if 'shop/c/' in response.url and ('товар' in response.text.lower() or 'product' in response.text.lower()):
                    return jsonify({
                        'valid': True,
                        'category_name': category_name,
                        'url': url
                    })
                else:
                    return jsonify({
                        'valid': False,
                        'error': 'URL does not appear to be a valid category page'
                    }), 400
            else:
                return jsonify({
                    'valid': False,
                    'error': f'Category page not accessible (HTTP {response.status_code})'
                }), 400
                
        except Exception as e:
            return jsonify({
                'valid': False,
                'error': f'Error validating URL: {str(e)}'
            }), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scrape_category', methods=['POST'])
def scrape_new_category():
    """API endpoint to scrape a new category."""
    try:
        data = request.get_json()
        category_url = data.get('url', '').strip()
        display_name = data.get('display_name', '').strip()
        # Standardized limits - ignore user input for consistency
        max_products = 24
        max_pages = 2
        
        if not category_url:
            return jsonify({'error': 'Category URL is required'}), 400
        
        # Validate URL format
        if not category_url.startswith('https://kaspi.kz/shop/c/'):
            return jsonify({'error': 'Invalid Kaspi.kz category URL format'}), 400
        
        # Extract category name from URL if display_name not provided
        if not display_name:
            import urllib.parse
            url_path = category_url.replace('https://kaspi.kz/shop/c/', '').rstrip('/')
            display_name = urllib.parse.unquote(url_path).replace('%20', ' ').title()
        
        # Initialize scraper with increased delay for better reliability
        scraper = KaspiScraper(delay=3.0)
        
        # Scrape the category
        products = scraper.scrape_category(category_url, max_products=max_products, max_pages=max_pages)
        
        if not products:
            return jsonify({'error': 'No products found for this category'}), 400
        
        # Create safe category name
        import re
        safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', display_name.lower())
        
        # Save to database
        # Create or get category
        category = db.get_category(name=safe_name)
        if not category:
            category = db.create_category(
                name=safe_name,
                display_name=display_name,
                url=category_url
            )
        
        # Delete existing products for this category (fresh scrape)
        db.delete_products_by_category(category['id'])
        
        # Save products to database
        products_data = []
        for product in products:
            products_data.append({
                'category_id': category['id'],
                'name': product.get('name'),
                'brand': product.get('brand'),
                'price': product.get('price'),
                'rating': product.get('rating'),
                'reviews_count': product.get('reviews_count', 0),
                'url': product.get('url')
            })
        
        db.bulk_create_products(products_data)
        
        # Update category statistics
        db.recalculate_category_stats(category['id'])
        
        logging.info(f"Saved {len(products)} products to database for category {display_name}")
        
        # Sort products by price for manual categorization
        products_sorted = sorted(products, key=lambda x: x.get('price', 0))
        
        return jsonify({
            'success': True,
            'filename': safe_name,  # Return clean name without .json
            'category_name': display_name,
            'products_count': len(products),
            'products': products_sorted,  # Send sorted products for manual categorization
            'requires_categorization': True  # Flag to show categorization modal
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/categorize_products', methods=['POST'])
def categorize_products():
    """API endpoint to process manual product categorization."""
    try:
        data = request.get_json()
        filename = data.get('filename', '').strip()
        category_name = data.get('category_name', '').strip()
        categorized_products = data.get('categorized_products', {})
        
        if not filename or not categorized_products:
            return jsonify({'error': 'Missing required data'}), 400
        
        # Validate categorized products structure
        required_categories = ['low', 'mid', 'high', 'outliers']
        for category in required_categories:
            if category not in categorized_products:
                return jsonify({'error': f'Missing category: {category}'}), 400
        
        # Extract category name from filename
        safe_name = filename.replace('.json', '')
        
        # Get category from database
        category = db.get_category(name=safe_name)
        if not category:
            return jsonify({'error': 'Category not found in database'}), 404
        
        # Get all products for this category once (performance optimization)
        logging.info(f"Fetching products for category {category['id']}")
        category_products = db.get_products(category_id=category['id'])
        logging.info(f"Found {len(category_products)} products in database")
        
        # Update product ranges in database
        range_updates = []
        total_updated = 0
        
        for range_type, products in categorized_products.items():
            logging.info(f"Processing {len(products)} products for range: {range_type}")
            
            for product in products:
                # Find product in database by name and price
                for db_product in category_products:
                    # Match by name and price (allowing small price differences)
                    if (db_product['name'] == product.get('name') and 
                        abs(float(db_product['price'] or 0) - float(product.get('price', 0))) < 0.01):
                        
                        # Update product range
                        logging.debug(f"Updating product {db_product['name']} to range {range_type}")
                        db.update_product_range(db_product['id'], range_type)
                        total_updated += 1
                        break
        
        # Recalculate category statistics
        logging.info(f"Recalculating statistics for category {category['id']}")
        db.recalculate_category_stats(category['id'])
        
        # Update category analysis type
        logging.info(f"Updating analysis type to manual_categorization")
        db.update_category_stats(category['id'], {
            'analysis_type': 'manual_categorization'
        })
        
        logging.info(f"Updated {total_updated} product ranges for category {category_name}")
        
        return jsonify({
            'success': True,
            'filename': safe_name,
            'products_updated': total_updated,
            'analysis_summary': {
                'low_range_count': len(categorized_products['low']),
                'mid_range_count': len(categorized_products['mid']),
                'high_range_count': len(categorized_products['high']),
                'outliers_count': len(categorized_products['outliers']),
                'total_categorized': sum(len(cat) for cat in categorized_products.values())
            }
        })
        
    except Exception as e:
        logging.error(f"Categorization error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/dashboard/<filename>')
def dashboard(filename: str):
    """Individual dashboard page for a specific category."""
    # Remove .json extension if present for backward compatibility
    category_name = filename.replace('.json', '')
    return render_template('dashboard.html', filename=category_name)


@app.route('/api/categories/<category_name>', methods=['DELETE'])
def delete_category(category_name: str):
    """API endpoint to delete a category and all its products."""
    try:
        logging.info(f"Attempting to delete category: {category_name}")
        
        # Get category from database
        category = db.get_category(name=category_name)
        if not category:
            return jsonify({'error': 'Category not found'}), 404
        
        category_id = category['id']
        
        # Get products count for logging
        products = db.get_products(category_id=category_id)
        products_count = len(products)
        
        logging.info(f"Deleting category '{category_name}' with {products_count} products")
        
        # Delete all products for this category first
        db.delete_products_by_category(category_id)
        logging.info(f"Deleted {products_count} products")
        
        # Delete the category
        success = db.delete_category(category_id)
        
        if success:
            logging.info(f"Successfully deleted category '{category_name}'")
            return jsonify({
                'success': True,
                'message': f'Category "{category_name}" and {products_count} products deleted successfully'
            })
        else:
            return jsonify({'error': 'Failed to delete category'}), 500
            
    except Exception as e:
        logging.error(f"Error deleting category {category_name}: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    import os
    
    # Production vs Development configuration
    is_production = os.getenv('RAILWAY_ENVIRONMENT_NAME') is not None
    port = int(os.getenv('PORT', 5001))
    
    print("Starting Marketplace Analysis Dashboard...")
    print(f"Environment: {'Production' if is_production else 'Development'}")
    print(f"Port: {port}")
    print(f"Data directory: {DATA_DIR}")
    print(f"Raw data directory: {RAW_DATA_DIR}")
    print(f"Visualizations directory: {VISUALIZATIONS_DIR}")
    
    if is_production:
        # Production configuration
        app.run(debug=False, host='0.0.0.0', port=port)
    else:
        # Development configuration
        app.run(debug=True, host='0.0.0.0', port=port)