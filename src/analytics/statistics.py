"""
Statistical Analysis Module for Marketplace Data

This module provides statistical analysis functions for product price data
including mean, median, outliers detection, and other statistical measures.
"""

import pandas as pd
import numpy as np
import json
from typing import List, Dict, Tuple, Optional
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def clean_for_json(obj):
    """
    Clean data for JSON serialization by replacing NaN and inf values.
    """
    if isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(item) for item in obj]
    elif isinstance(obj, (int, str, bool)) or obj is None:
        return obj
    elif isinstance(obj, float):
        if pd.isna(obj) or np.isinf(obj):
            return None
        return obj
    else:
        return str(obj)


class PriceAnalyzer:
    """
    A class for analyzing product price data and calculating statistical measures.
    """
    
    def __init__(self, data: List[Dict]):
        """
        Initialize the analyzer with product data.
        
        Args:
            data: List of product dictionaries containing price information
        """
        self.data = data
        self.df = pd.DataFrame(data)
        
        if 'price' not in self.df.columns:
            raise ValueError("Data must contain 'price' column")
        
        # Convert price to numeric, handling any non-numeric values
        self.df['price'] = pd.to_numeric(self.df['price'], errors='coerce')
        
        # Remove any rows with invalid prices
        self.df = self.df.dropna(subset=['price'])
        
        logger.info(f"Analyzing {len(self.df)} products")
    
    def calculate_basic_statistics(self) -> Dict:
        """
        Calculate basic statistical measures for prices.
        
        Returns:
            Dictionary containing statistical measures
        """
        prices = self.df['price']
        
        stats = {
            'count': len(prices),
            'mean': float(prices.mean()),
            'median': float(prices.median()),
            'mode': float(prices.mode().iloc[0]) if not prices.mode().empty else None,
            'std_dev': float(prices.std()),
            'variance': float(prices.var()),
            'min': float(prices.min()),
            'max': float(prices.max()),
            'range': float(prices.max() - prices.min()),
            'q1': float(prices.quantile(0.25)),
            'q3': float(prices.quantile(0.75)),
            'iqr': float(prices.quantile(0.75) - prices.quantile(0.25))
        }
        
        return stats
    
    def detect_outliers(self, method: str = 'iqr', threshold: float = 1.5) -> Dict:
        """
        Detect outliers in the price data using different methods.
        
        Args:
            method: Method to use for outlier detection ('iqr', 'zscore', 'modified_zscore')
            threshold: Threshold for outlier detection (for IQR method)
            
        Returns:
            Dictionary containing outlier information
        """
        prices = self.df['price']
        outliers = {}
        
        if method == 'iqr':
            # Interquartile Range method
            q1 = prices.quantile(0.25)
            q3 = prices.quantile(0.75)
            iqr = q3 - q1
            
            lower_bound = q1 - threshold * iqr
            upper_bound = q3 + threshold * iqr
            
            outlier_mask = (prices < lower_bound) | (prices > upper_bound)
            outlier_products = self.df[outlier_mask]
            
            outliers = {
                'method': 'iqr',
                'threshold': threshold,
                'lower_bound': float(lower_bound),
                'upper_bound': float(upper_bound),
                'count': int(outlier_mask.sum()),
                'percentage': float(outlier_mask.mean() * 100),
                'products': outlier_products.to_dict('records')
            }
            
        elif method == 'zscore':
            # Z-score method
            z_scores = np.abs((prices - prices.mean()) / prices.std())
            outlier_mask = z_scores > threshold
            
            outlier_products = self.df[outlier_mask]
            
            outliers = {
                'method': 'zscore',
                'threshold': threshold,
                'count': int(outlier_mask.sum()),
                'percentage': float(outlier_mask.mean() * 100),
                'products': outlier_products.to_dict('records')
            }
            
        elif method == 'modified_zscore':
            # Modified Z-score using median absolute deviation
            median = prices.median()
            mad = np.median(np.abs(prices - median))
            modified_z_scores = 0.6745 * (prices - median) / mad
            outlier_mask = np.abs(modified_z_scores) > threshold
            
            outlier_products = self.df[outlier_mask]
            
            outliers = {
                'method': 'modified_zscore',
                'threshold': threshold,
                'count': int(outlier_mask.sum()),
                'percentage': float(outlier_mask.mean() * 100),
                'products': outlier_products.to_dict('records')
            }
        
        return outliers
    
    def detect_outliers_advanced(self) -> Dict:
        """
        Advanced outlier detection using multiple methods optimized for e-commerce data.
        
        Returns:
            Dictionary containing outlier information from multiple methods
        """
        prices = self.df['price']
        all_outliers = {}
        
        # Method 1: Percentile-based (more aggressive for e-commerce)
        p5 = prices.quantile(0.05)
        p95 = prices.quantile(0.95)
        percentile_outliers = self.df[(prices < p5) | (prices > p95)]
        
        all_outliers['percentile_5_95'] = {
            'method': 'percentile_5_95',
            'lower_bound': float(p5),
            'upper_bound': float(p95),
            'count': len(percentile_outliers),
            'percentage': float(len(percentile_outliers) / len(self.df) * 100),
            'products': percentile_outliers.to_dict('records')
        }
        
        # Method 2: Log-transformed Z-score (better for skewed price data)
        log_prices = np.log1p(prices)  # log(1+x) to handle zeros
        log_mean = log_prices.mean()
        log_std = log_prices.std()
        log_z_scores = np.abs((log_prices - log_mean) / log_std)
        log_outlier_mask = log_z_scores > 2.0
        log_outliers = self.df[log_outlier_mask]
        
        all_outliers['log_zscore'] = {
            'method': 'log_zscore',
            'threshold': 2.0,
            'count': int(log_outlier_mask.sum()),
            'percentage': float(log_outlier_mask.mean() * 100),
            'products': log_outliers.to_dict('records')
        }
        
        # Method 3: Median Absolute Deviation (robust to extreme values)
        median = prices.median()
        mad = np.median(np.abs(prices - median))
        mad_threshold = 3.0  # More sensitive than default
        mad_outlier_mask = np.abs(prices - median) > (mad_threshold * mad)
        mad_outliers = self.df[mad_outlier_mask]
        
        all_outliers['mad'] = {
            'method': 'mad',
            'threshold': mad_threshold,
            'median': float(median),
            'mad': float(mad),
            'count': int(mad_outlier_mask.sum()),
            'percentage': float(mad_outlier_mask.mean() * 100),
            'products': mad_outliers.to_dict('records')
        }
        
        # Method 4: Price ratio method (e-commerce specific)
        # Products that are unusually cheap or expensive compared to median
        price_ratios = prices / median
        ratio_outlier_mask = (price_ratios < 0.3) | (price_ratios > 3.0)  # 70% cheaper or 200% more expensive
        ratio_outliers = self.df[ratio_outlier_mask]
        
        all_outliers['price_ratio'] = {
            'method': 'price_ratio',
            'low_threshold': 0.3,
            'high_threshold': 3.0,
            'median_price': float(median),
            'count': int(ratio_outlier_mask.sum()),
            'percentage': float(ratio_outlier_mask.mean() * 100),
            'products': ratio_outliers.to_dict('records')
        }
        
        # Method 5: Isolation Forest (machine learning approach)
        try:
            from sklearn.ensemble import IsolationForest
            
            # Reshape for sklearn
            X = prices.values.reshape(-1, 1)
            
            # Fit isolation forest
            iso_forest = IsolationForest(contamination=0.1, random_state=42)  # Expect 10% outliers
            outlier_labels = iso_forest.fit_predict(X)
            
            # Get outliers (labeled as -1)
            isolation_outlier_mask = outlier_labels == -1
            isolation_outliers = self.df[isolation_outlier_mask]
            
            all_outliers['isolation_forest'] = {
                'method': 'isolation_forest',
                'contamination': 0.1,
                'count': int(isolation_outlier_mask.sum()),
                'percentage': float(isolation_outlier_mask.mean() * 100),
                'products': isolation_outliers.to_dict('records')
            }
        except ImportError:
            logger.warning("sklearn not available, skipping Isolation Forest method")
            all_outliers['isolation_forest'] = {
                'method': 'isolation_forest',
                'error': 'sklearn not available',
                'count': 0,
                'percentage': 0.0,
                'products': []
            }
        
        return all_outliers
    
    def analyze_by_brand(self) -> Dict:
        """
        Analyze price statistics grouped by brand.
        
        Returns:
            Dictionary containing brand-wise statistics
        """
        if 'brand' not in self.df.columns:
            logger.warning("No 'brand' column found, skipping brand analysis")
            return {}
        
        brand_stats = {}
        
        for brand in self.df['brand'].unique():
            brand_data = self.df[self.df['brand'] == brand]
            brand_prices = brand_data['price']
            
            brand_stats[brand] = {
                'count': len(brand_data),
                'mean_price': float(brand_prices.mean()),
                'median_price': float(brand_prices.median()),
                'min_price': float(brand_prices.min()),
                'max_price': float(brand_prices.max()),
                'std_dev': float(brand_prices.std()),
                'products': brand_data.to_dict('records')
            }
        
        return brand_stats
    
    def analyze_by_rating(self) -> Dict:
        """
        Analyze price statistics grouped by rating ranges.
        
        Returns:
            Dictionary containing rating-wise statistics
        """
        if 'rating' not in self.df.columns:
            logger.warning("No 'rating' column found, skipping rating analysis")
            return {}
        
        # Convert rating to numeric
        self.df['rating'] = pd.to_numeric(self.df['rating'], errors='coerce')
        
        # Create rating ranges
        self.df['rating_range'] = pd.cut(
            self.df['rating'], 
            bins=[0, 3, 4, 4.5, 5], 
            labels=['Low (0-3)', 'Medium (3-4)', 'Good (4-4.5)', 'Excellent (4.5-5)']
        )
        
        rating_stats = {}
        
        for rating_range in self.df['rating_range'].cat.categories:
            if pd.isna(rating_range):
                continue
                
            rating_data = self.df[self.df['rating_range'] == rating_range]
            if len(rating_data) == 0:
                continue
                
            rating_prices = rating_data['price']
            
            rating_stats[str(rating_range)] = {
                'count': len(rating_data),
                'mean_price': float(rating_prices.mean()) if not pd.isna(rating_prices.mean()) else 0.0,
                'median_price': float(rating_prices.median()) if not pd.isna(rating_prices.median()) else 0.0,
                'min_price': float(rating_prices.min()) if not pd.isna(rating_prices.min()) else 0.0,
                'max_price': float(rating_prices.max()) if not pd.isna(rating_prices.max()) else 0.0,
                'std_dev': float(rating_prices.std()) if not pd.isna(rating_prices.std()) else 0.0,
                'products': rating_data.to_dict('records')
            }
        
        return rating_stats
    
    def get_price_distribution(self, bins: int = 10) -> Dict:
        """
        Get price distribution information.
        
        Args:
            bins: Number of bins for histogram
            
        Returns:
            Dictionary containing distribution information
        """
        prices = self.df['price']
        
        # Calculate histogram
        hist, bin_edges = np.histogram(prices, bins=bins)
        
        # Create bin labels
        bin_labels = [f"{bin_edges[i]:.0f}-{bin_edges[i+1]:.0f}" for i in range(len(bin_edges)-1)]
        
        distribution = {
            'bins': bin_labels,
            'counts': hist.tolist(),
            'bin_edges': bin_edges.tolist(),
            'total_products': len(prices)
        }
        
        return distribution
    
    def generate_summary_report(self) -> Dict:
        """
        Generate a comprehensive summary report of all analyses.
        
        Returns:
            Dictionary containing complete analysis results
        """
        logger.info("Generating comprehensive analysis report...")
        
        report = {
            'basic_statistics': self.calculate_basic_statistics(),
            'brand_analysis': self.analyze_by_brand(),
            'rating_analysis': self.analyze_by_rating(),
            'price_distribution': self.get_price_distribution(),
            'data_summary': {
                'total_products': len(self.df),
                'columns': list(self.df.columns),
                'data_types': {str(k): str(v) for k, v in self.df.dtypes.to_dict().items()}
            },
            'note': 'Outlier detection replaced with manual categorization system'
        }
        
        # Clean the report for JSON serialization
        cleaned_report = clean_for_json(report)
        return cleaned_report
    
    def generate_manual_category_report(self, categorized_products: Dict[str, List[Dict]]) -> Dict:
        """
        Generate analysis report based on manual categorization.
        
        Args:
            categorized_products: Dictionary with keys 'low', 'mid', 'high', 'outliers'
                                 containing lists of product dictionaries
        
        Returns:
            Analysis report dictionary
        """
        report = {
            'analysis_type': 'manual_categorization',
            'timestamp': datetime.now().isoformat(),
            'categories': {}
        }
        
        # Analyze each category
        for category_name, products in categorized_products.items():
            if not products:
                report['categories'][category_name] = {
                    'count': 0,
                    'statistics': None
                }
                continue
            
            prices = [float(product.get('price', 0)) for product in products]
            
            if not prices:
                report['categories'][category_name] = {
                    'count': 0,
                    'statistics': None
                }
                continue
            
            # Calculate basic statistics for this category
            stats = {
                'count': len(prices),
                'mean': np.mean(prices),
                'median': np.median(prices),
                'std_dev': np.std(prices),
                'min': np.min(prices),
                'max': np.max(prices),
                'range': np.max(prices) - np.min(prices),
                'q1': np.percentile(prices, 25),
                'q3': np.percentile(prices, 75),
                'iqr': np.percentile(prices, 75) - np.percentile(prices, 25)
            }
            
            # Add price distribution
            if len(prices) > 1:
                stats['coefficient_of_variation'] = stats['std_dev'] / stats['mean'] if stats['mean'] > 0 else 0
            else:
                stats['coefficient_of_variation'] = 0
            
            # Add range info to each product and remove brand property
            clean_products = []
            for product in products:
                clean_product = {k: v for k, v in product.items() if k != 'brand'}
                clean_product['range'] = category_name  # Add range information to each product
                clean_products.append(clean_product)
            
            report['categories'][category_name] = {
                'count': len(products),
                'statistics': stats,
                'products': clean_products  # Include product details with range info
            }
        
        # Overall summary
        all_active_products = []
        for category in ['low', 'mid', 'high']:  # Exclude outliers from overall stats
            all_active_products.extend(categorized_products.get(category, []))
        
        if all_active_products:
            all_prices = [float(product.get('price', 0)) for product in all_active_products]
            # Get total from original data
            total_products = sum(len(products) for products in categorized_products.values())
            
            report['overall_statistics'] = {
                'total_products': total_products,
                'active_products': len(all_active_products),
                'outliers': len(categorized_products.get('outliers', [])),
                'mean_price': np.mean(all_prices),
                'median_price': np.median(all_prices),
                'price_range': np.max(all_prices) - np.min(all_prices),
                'std_dev': np.std(all_prices)
            }
        else:
            total_products = sum(len(products) for products in categorized_products.values())
            report['overall_statistics'] = {
                'total_products': total_products,
                'active_products': 0,
                'outliers': len(categorized_products.get('outliers', [])),
                'mean_price': 0,
                'median_price': 0,
                'price_range': 0,
                'std_dev': 0
            }
        
        # Category comparison
        report['category_comparison'] = {}
        categories_with_data = [cat for cat in ['low', 'mid', 'high'] 
                               if categorized_products.get(cat) and len(categorized_products[cat]) > 0]
        
        if len(categories_with_data) > 1:
            for i, cat1 in enumerate(categories_with_data):
                for cat2 in categories_with_data[i+1:]:
                    prices1 = [float(p.get('price', 0)) for p in categorized_products[cat1]]
                    prices2 = [float(p.get('price', 0)) for p in categorized_products[cat2]]
                    
                    if prices1 and prices2:
                        mean_diff = np.mean(prices2) - np.mean(prices1)
                        ratio = np.mean(prices2) / np.mean(prices1) if np.mean(prices1) > 0 else 0
                        
                        report['category_comparison'][f'{cat1}_vs_{cat2}'] = {
                            'mean_difference': mean_diff,
                            'price_ratio': ratio,
                            'higher_category': cat2 if mean_diff > 0 else cat1
                        }
        
        return clean_for_json(report)


def analyze_product_data(data: List[Dict]) -> Dict:
    """
    Convenience function to analyze product data.
    
    Args:
        data: List of product dictionaries
        
    Returns:
        Dictionary containing analysis results
    """
    analyzer = PriceAnalyzer(data)
    return analyzer.generate_summary_report()


def main():
    """
    Test the statistics module with sample data.
    """
    # Sample data for testing
    sample_data = [
        {'name': 'Product 1', 'brand': 'Brand A', 'price': 100, 'rating': 4.5},
        {'name': 'Product 2', 'brand': 'Brand A', 'price': 150, 'rating': 4.2},
        {'name': 'Product 3', 'brand': 'Brand B', 'price': 200, 'rating': 4.8},
        {'name': 'Product 4', 'brand': 'Brand B', 'price': 80, 'rating': 3.9},
        {'name': 'Product 5', 'brand': 'Brand C', 'price': 300, 'rating': 4.6},
        {'name': 'Product 6', 'brand': 'Brand C', 'price': 120, 'rating': 4.1},
        {'name': 'Product 7', 'brand': 'Brand A', 'price': 180, 'rating': 4.3},
        {'name': 'Product 8', 'brand': 'Brand B', 'price': 90, 'rating': 3.8},
        {'name': 'Product 9', 'brand': 'Brand C', 'price': 250, 'rating': 4.7},
        {'name': 'Product 10', 'brand': 'Brand A', 'price': 110, 'rating': 4.4},
    ]
    
    analyzer = PriceAnalyzer(sample_data)
    report = analyzer.generate_summary_report()
    
    print("=== PRICE ANALYSIS REPORT ===")
    print(f"Total products analyzed: {report['basic_statistics']['count']}")
    print(f"Mean price: {report['basic_statistics']['mean']:.2f}")
    print(f"Median price: {report['basic_statistics']['median']:.2f}")
    print(f"Price range: {report['basic_statistics']['min']:.2f} - {report['basic_statistics']['max']:.2f}")
    print(f"Standard deviation: {report['basic_statistics']['std_dev']:.2f}")
    
    print(f"\nOutliers (IQR method): {report['outliers_iqr']['count']} products")
    print(f"Outliers (Z-score method): {report['outliers_zscore']['count']} products")
    
    print("\nBrand Analysis:")
    for brand, stats in report['brand_analysis'].items():
        print(f"  {brand}: {stats['count']} products, avg price: {stats['mean_price']:.2f}")


if __name__ == "__main__":
    main()