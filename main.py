"""
Main script for Kaspi.kz Marketplace Scraper and Analysis System

This script provides a command-line interface to:
1. Scrape product data from Kaspi.kz categories
2. Perform statistical analysis
3. Generate visualizations
4. Launch the web dashboard
"""

import argparse
import json
import os
import sys
from typing import List, Dict

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.scraper.kaspi_scraper import KaspiScraper
from src.analytics.statistics import PriceAnalyzer
from src.analytics.visualizer import DataVisualizer


def scrape_category(category_url: str, output_file: str = None, delay: float = 2.0) -> List[Dict]:
    """
    Scrape products from a Kaspi.kz category with standardized limits.
    
    Args:
        category_url: URL of the category to scrape
        output_file: Optional output file path
        delay: Delay between requests in seconds
        
    Returns:
        List of product dictionaries (up to 24 products from 2 pages)
    """
    print(f"🔍 Scraping category: {category_url}")
    print(f"📄 Standardized limits: 24 products from 2 pages")
    
    scraper = KaspiScraper(delay=delay)
    products = scraper.scrape_category(category_url)
    
    if products:
        print(f"✅ Successfully scraped {len(products)} products")
        
        if output_file:
            scraper.save_data(products, output_file)
            print(f"💾 Data saved to: {output_file}")
        
        return products
    else:
        print("❌ No products were scraped")
        return []


def analyze_data(data_file: str, output_file: str = None) -> Dict:
    """
    Analyze product data and generate statistics.
    
    Args:
        data_file: Path to JSON data file
        output_file: Optional output file for analysis results
        
    Returns:
        Analysis results dictionary
    """
    print(f"📊 Analyzing data from: {data_file}")
    
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        analyzer = PriceAnalyzer(data)
        analysis = analyzer.generate_summary_report()
        
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(analysis, f, ensure_ascii=False, indent=2)
            print(f"💾 Analysis saved to: {output_file}")
        
        # Print summary
        stats = analysis['basic_statistics']
        print(f"✅ Analysis complete:")
        print(f"   📦 Total products: {stats['count']}")
        print(f"   💰 Mean price: {stats['mean']:.2f} ₸")
        print(f"   📊 Median price: {stats['median']:.2f} ₸")
        print(f"   ⚠️  Outliers: {analysis['outliers_iqr']['count']} ({analysis['outliers_iqr']['percentage']:.1f}%)")
        
        return analysis
        
    except FileNotFoundError:
        print(f"❌ Error: Data file not found: {data_file}")
        return {}
    except Exception as e:
        print(f"❌ Error analyzing data: {e}")
        return {}


def create_visualizations(data_file: str, output_dir: str = None) -> Dict[str, str]:
    """
    Create visualizations for product data.
    
    Args:
        data_file: Path to JSON data file
        output_dir: Output directory for visualizations
        
    Returns:
        Dictionary of visualization file paths
    """
    print(f"📈 Creating visualizations for: {data_file}")
    
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if output_dir is None:
            output_dir = "data/visualizations"
        
        visualizer = DataVisualizer(data, output_dir)
        visualizations = visualizer.create_all_visualizations()
        
        print(f"✅ Created {len(visualizations)} visualizations:")
        for name, path in visualizations.items():
            if path:
                print(f"   📊 {name}: {path}")
        
        return visualizations
        
    except FileNotFoundError:
        print(f"❌ Error: Data file not found: {data_file}")
        return {}
    except Exception as e:
        print(f"❌ Error creating visualizations: {e}")
        return {}


def launch_dashboard():
    """Launch the Flask web dashboard."""
    print("🚀 Launching web dashboard...")
    print("📱 Dashboard will be available at: http://localhost:5001")
    print("⏹️  Press Ctrl+C to stop the server")
    
    try:
        from src.dashboard.app import app
        app.run(debug=False, host='0.0.0.0', port=5001)
    except ImportError:
        print("❌ Error: Flask dashboard not available. Make sure Flask is installed.")
    except Exception as e:
        print(f"❌ Error launching dashboard: {e}")


def main():
    """Main function with command-line interface."""
    parser = argparse.ArgumentParser(
        description="Kaspi.kz Marketplace Scraper and Analysis System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape portable speakers category
  python main.py scrape "https://kaspi.kz/shop/c/portable%20speakers/"
  
  # Analyze existing data
  python main.py analyze data/raw/portable_speakers.json
  
  # Create visualizations
  python main.py visualize data/raw/portable_speakers.json
  
  # Launch web dashboard
  python main.py dashboard
  
  # Full pipeline: scrape, analyze, and visualize
  python main.py pipeline "https://kaspi.kz/shop/c/portable%20speakers/" --name portable_speakers
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Scrape command
    scrape_parser = subparsers.add_parser('scrape', help='Scrape product data from a category (24 products, 2 pages)')
    scrape_parser.add_argument('url', help='Category URL to scrape')
    scrape_parser.add_argument('--output', '-o', help='Output file path')
    scrape_parser.add_argument('--delay', '-d', type=float, default=2.0, help='Delay between requests (seconds)')
    # Standardized to 24 products from 2 pages for consistency
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze product data')
    analyze_parser.add_argument('data_file', help='Path to JSON data file')
    analyze_parser.add_argument('--output', '-o', help='Output file for analysis results')
    
    # Visualize command
    visualize_parser = subparsers.add_parser('visualize', help='Create visualizations')
    visualize_parser.add_argument('data_file', help='Path to JSON data file')
    visualize_parser.add_argument('--output-dir', help='Output directory for visualizations')
    
    # Dashboard command
    dashboard_parser = subparsers.add_parser('dashboard', help='Launch web dashboard')
    
    # Pipeline command
    pipeline_parser = subparsers.add_parser('pipeline', help='Run full pipeline: scrape, analyze, visualize')
    pipeline_parser.add_argument('url', help='Category URL to scrape')
    pipeline_parser.add_argument('--name', '-n', required=True, help='Name for output files')
    pipeline_parser.add_argument('--delay', '-d', type=float, default=2.0, help='Delay between requests (seconds)')
    # Standardized to 24 products from 2 pages for all pipeline runs
    pipeline_parser.add_argument('--no-dashboard', action='store_true', help='Skip launching dashboard')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Note: Using Supabase PostgreSQL database - no local data directories needed
    
    if args.command == 'scrape':
        print("⚠️  CLI scraping is deprecated. Please use the web dashboard:")
        print("🌐 python main.py dashboard")
        print("💡 Then visit http://localhost:5001 to scrape categories")
        
    elif args.command == 'analyze':
        print("⚠️  CLI analysis is deprecated. Please use the web dashboard:")
        print("🌐 python main.py dashboard")
        print("💡 Analysis is now done through manual categorization in the web interface")
        
    elif args.command == 'visualize':
        print("⚠️  CLI visualization is deprecated. Please use the web dashboard:")
        print("🌐 python main.py dashboard")
        print("💡 Visualizations are now integrated in the web dashboard")
        
    elif args.command == 'dashboard':
        launch_dashboard()
        
    elif args.command == 'pipeline':
        print("⚠️  CLI pipeline is deprecated. Please use the web dashboard:")
        print("🌐 python main.py dashboard")
        print("💡 The full pipeline is now available through the web interface:")
        print("   1. Scrape → Add new category")
        print("   2. Analyze → Manual categorization") 
        print("   3. Visualize → Integrated charts")



if __name__ == "__main__":
    main()