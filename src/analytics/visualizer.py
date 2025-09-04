"""
Data Visualization Module for Marketplace Analysis

This module provides visualization functions for product price data
including histograms, box plots, scatter plots, and other charts.
"""

import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend for web applications
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Set style for better-looking plots
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")


class DataVisualizer:
    """
    A class for creating visualizations of product price data.
    """
    
    def __init__(self, data: List[Dict], output_dir: str = "/tmp/visualizations"):
        """
        Initialize the visualizer with product data.
        
        Args:
            data: List of product dictionaries containing price information
            output_dir: Directory to save visualization files
        """
        self.data = data
        self.df = pd.DataFrame(data)
        self.output_dir = output_dir
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Convert price to numeric, handling any non-numeric values
        self.df['price'] = pd.to_numeric(self.df['price'], errors='coerce')
        self.df = self.df.dropna(subset=['price'])
        
        # Convert rating to numeric if available
        if 'rating' in self.df.columns:
            self.df['rating'] = pd.to_numeric(self.df['rating'], errors='coerce')
        
        logger.info(f"Initialized visualizer with {len(self.df)} products")
    
    def create_price_histogram(self, bins: int = 15, figsize: Tuple[int, int] = (10, 6)) -> str:
        """
        Create a histogram of product prices.
        
        Args:
            bins: Number of bins for the histogram
            figsize: Figure size (width, height)
            
        Returns:
            Path to saved plot file
        """
        plt.figure(figsize=figsize)
        
        plt.hist(self.df['price'], bins=bins, alpha=0.7, color='skyblue', edgecolor='black')
        plt.title('Distribution of Product Prices', fontsize=16, fontweight='bold')
        plt.xlabel('Price (₸)', fontsize=12)
        plt.ylabel('Frequency', fontsize=12)
        plt.grid(True, alpha=0.3)
        
        # Add statistics text
        mean_price = self.df['price'].mean()
        median_price = self.df['price'].median()
        plt.axvline(mean_price, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_price:.0f} ₸')
        plt.axvline(median_price, color='green', linestyle='--', linewidth=2, label=f'Median: {median_price:.0f} ₸')
        plt.legend()
        
        plt.tight_layout()
        
        filename = os.path.join(self.output_dir, 'price_histogram.png')
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Price histogram saved to {filename}")
        return filename
    
    def create_price_boxplot(self, figsize: Tuple[int, int] = (8, 6)) -> str:
        """
        Create a box plot of product prices.
        
        Args:
            figsize: Figure size (width, height)
            
        Returns:
            Path to saved plot file
        """
        plt.figure(figsize=figsize)
        
        box_plot = plt.boxplot(self.df['price'], patch_artist=True)
        box_plot['boxes'][0].set_facecolor('lightblue')
        
        plt.title('Price Distribution Box Plot', fontsize=16, fontweight='bold')
        plt.ylabel('Price (₸)', fontsize=12)
        plt.grid(True, alpha=0.3)
        
        # Add statistics annotations
        stats = self.df['price'].describe()
        plt.text(1.1, stats['75%'], f'Q3: {stats["75%"]:.0f} ₸', 
                verticalalignment='center', fontsize=10)
        plt.text(1.1, stats['25%'], f'Q1: {stats["25%"]:.0f} ₸', 
                verticalalignment='center', fontsize=10)
        plt.text(1.1, stats['50%'], f'Median: {stats["50%"]:.0f} ₸', 
                verticalalignment='center', fontsize=10)
        
        plt.tight_layout()
        
        filename = os.path.join(self.output_dir, 'price_boxplot.png')
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Price box plot saved to {filename}")
        return filename
    
    def create_brand_comparison(self, figsize: Tuple[int, int] = (12, 8)) -> str:
        """
        Create a comparison chart of prices by brand.
        
        Args:
            figsize: Figure size (width, height)
            
        Returns:
            Path to saved plot file
        """
        if 'brand' not in self.df.columns:
            logger.warning("No 'brand' column found, skipping brand comparison")
            return None
        
        plt.figure(figsize=figsize)
        
        # Create box plot by brand
        brands = self.df['brand'].unique()
        brand_data = [self.df[self.df['brand'] == brand]['price'].values for brand in brands]
        
        box_plot = plt.boxplot(brand_data, labels=brands, patch_artist=True)
        
        # Color the boxes
        colors = plt.cm.Set3(np.linspace(0, 1, len(brands)))
        for patch, color in zip(box_plot['boxes'], colors):
            patch.set_facecolor(color)
        
        plt.title('Price Distribution by Brand', fontsize=16, fontweight='bold')
        plt.xlabel('Brand', fontsize=12)
        plt.ylabel('Price (₸)', fontsize=12)
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        filename = os.path.join(self.output_dir, 'brand_comparison.png')
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Brand comparison plot saved to {filename}")
        return filename
    
    def create_rating_vs_price_scatter(self, figsize: Tuple[int, int] = (10, 8)) -> str:
        """
        Create a scatter plot of rating vs price.
        
        Args:
            figsize: Figure size (width, height)
            
        Returns:
            Path to saved plot file
        """
        if 'rating' not in self.df.columns:
            logger.warning("No 'rating' column found, skipping rating vs price plot")
            return None
        
        # Remove rows with missing ratings
        plot_data = self.df.dropna(subset=['rating'])
        
        if len(plot_data) == 0:
            logger.warning("No valid rating data found")
            return None
        
        plt.figure(figsize=figsize)
        
        # Create scatter plot
        scatter = plt.scatter(plot_data['rating'], plot_data['price'], 
                            alpha=0.7, s=100, c=plot_data['price'], 
                            cmap='viridis', edgecolors='black', linewidth=0.5)
        
        plt.title('Product Rating vs Price', fontsize=16, fontweight='bold')
        plt.xlabel('Rating', fontsize=12)
        plt.ylabel('Price (₸)', fontsize=12)
        plt.colorbar(scatter, label='Price (₸)')
        plt.grid(True, alpha=0.3)
        
        # Add trend line
        z = np.polyfit(plot_data['rating'], plot_data['price'], 1)
        p = np.poly1d(z)
        plt.plot(plot_data['rating'], p(plot_data['rating']), "r--", alpha=0.8, linewidth=2)
        
        plt.tight_layout()
        
        filename = os.path.join(self.output_dir, 'rating_vs_price.png')
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Rating vs price scatter plot saved to {filename}")
        return filename
    
    def create_price_statistics_chart(self, figsize: Tuple[int, int] = (12, 8)) -> str:
        """
        Create a comprehensive statistics chart.
        
        Args:
            figsize: Figure size (width, height)
            
        Returns:
            Path to saved plot file
        """
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=figsize)
        
        # 1. Price distribution (histogram)
        ax1.hist(self.df['price'], bins=15, alpha=0.7, color='skyblue', edgecolor='black')
        ax1.set_title('Price Distribution', fontweight='bold')
        ax1.set_xlabel('Price (₸)')
        ax1.set_ylabel('Frequency')
        ax1.grid(True, alpha=0.3)
        
        # 2. Box plot
        box_plot = ax2.boxplot(self.df['price'], patch_artist=True)
        box_plot['boxes'][0].set_facecolor('lightgreen')
        ax2.set_title('Price Box Plot', fontweight='bold')
        ax2.set_ylabel('Price (₸)')
        ax2.grid(True, alpha=0.3)
        
        # 3. Brand comparison (if available)
        if 'brand' in self.df.columns:
            brand_means = self.df.groupby('brand')['price'].mean().sort_values(ascending=False)
            bars = ax3.bar(range(len(brand_means)), brand_means.values, 
                          color=plt.cm.Set3(np.linspace(0, 1, len(brand_means))))
            ax3.set_title('Average Price by Brand', fontweight='bold')
            ax3.set_xlabel('Brand')
            ax3.set_ylabel('Average Price (₸)')
            ax3.set_xticks(range(len(brand_means)))
            ax3.set_xticklabels(brand_means.index, rotation=45)
            ax3.grid(True, alpha=0.3)
        else:
            ax3.text(0.5, 0.5, 'No brand data available', 
                    ha='center', va='center', transform=ax3.transAxes)
            ax3.set_title('Brand Analysis', fontweight='bold')
        
        # 4. Statistics summary
        stats = self.df['price'].describe()
        stats_text = f"""
        Count: {stats['count']:.0f}
        Mean: {stats['mean']:.2f} ₸
        Median: {stats['50%']:.2f} ₸
        Std Dev: {stats['std']:.2f} ₸
        Min: {stats['min']:.2f} ₸
        Max: {stats['max']:.2f} ₸
        """
        ax4.text(0.1, 0.5, stats_text, transform=ax4.transAxes, 
                fontsize=12, verticalalignment='center',
                bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.7))
        ax4.set_title('Price Statistics', fontweight='bold')
        ax4.axis('off')
        
        plt.suptitle('Comprehensive Price Analysis', fontsize=16, fontweight='bold')
        plt.tight_layout()
        
        filename = os.path.join(self.output_dir, 'comprehensive_analysis.png')
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Comprehensive analysis chart saved to {filename}")
        return filename
    
    def create_all_visualizations(self) -> Dict[str, str]:
        """
        Create all available visualizations.
        
        Returns:
            Dictionary mapping visualization names to file paths
        """
        logger.info("Creating all visualizations...")
        
        visualizations = {}
        
        try:
            visualizations['histogram'] = self.create_price_histogram()
            visualizations['boxplot'] = self.create_price_boxplot()
            visualizations['brand_comparison'] = self.create_brand_comparison()
            visualizations['rating_vs_price'] = self.create_rating_vs_price_scatter()
            visualizations['comprehensive'] = self.create_price_statistics_chart()
            
            logger.info(f"Created {len(visualizations)} visualizations in {self.output_dir}")
            
        except Exception as e:
            logger.error(f"Error creating visualizations: {e}")
        
        return visualizations


def create_visualizations(data: List[Dict], output_dir: str = "/tmp/visualizations") -> Dict[str, str]:
    """
    Convenience function to create visualizations for product data.
    
    Args:
        data: List of product dictionaries
        output_dir: Directory to save visualization files
        
    Returns:
        Dictionary mapping visualization names to file paths
    """
    visualizer = DataVisualizer(data, output_dir)
    return visualizer.create_all_visualizations()


def main():
    """
    Test the visualization module with sample data.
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
    
    visualizer = DataVisualizer(sample_data)
    visualizations = visualizer.create_all_visualizations()
    
    print("Created visualizations:")
    for name, path in visualizations.items():
        print(f"  {name}: {path}")


if __name__ == "__main__":
    main()