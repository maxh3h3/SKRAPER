# Kaspi.kz Marketplace Scraper & Analysis System

A comprehensive web scraping and data analysis system for extracting product price statistics from Kaspi.kz marketplace. The system provides statistical analysis, data visualization, and a web dashboard for viewing results.

## 🚀 Features

- **Web Scraping**: Extract product data from Kaspi.kz category pages
- **Statistical Analysis**: Calculate mean, median, outliers, and other statistical measures
- **Data Visualization**: Generate charts, histograms, and graphs
- **Web Dashboard**: Interactive Flask-based dashboard for viewing results
- **Command Line Interface**: Easy-to-use CLI for all operations
- **Modular Architecture**: Well-organized, extensible codebase

## 📊 Analysis Capabilities

- **Basic Statistics**: Mean, median, mode, standard deviation, range
- **Outlier Detection**: IQR, Z-score, and Modified Z-score methods
- **Brand Analysis**: Price comparison across different brands
- **Rating Analysis**: Price correlation with product ratings
- **Price Distribution**: Histogram and distribution analysis
- **Visualizations**: Multiple chart types for data exploration

## 🛠️ Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

### Setup

1. **Clone or download the project**
   ```bash
   cd SCRAPER_MARKETPLACE
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## 🎯 Usage

### Command Line Interface

The system provides a comprehensive CLI with multiple commands:

#### 1. Scrape Product Data
```bash
python main.py scrape "https://kaspi.kz/shop/c/portable%20speakers/"
```

With custom output file:
```bash
python main.py scrape "https://kaspi.kz/shop/c/portable%20speakers/" --output data/raw/speakers.json
```

#### 2. Analyze Data
```bash
python main.py analyze data/raw/portable_speakers.json
```

#### 3. Create Visualizations
```bash
python main.py visualize data/raw/portable_speakers.json
```

#### 4. Launch Web Dashboard
```bash
python main.py dashboard
```
Then open http://localhost:5000 in your browser.

#### 5. Full Pipeline (Recommended)
```bash
python main.py pipeline "https://kaspi.kz/shop/c/portable%20speakers/" --name portable_speakers
```

This command will:
1. Scrape the category
2. Perform statistical analysis
3. Generate visualizations
4. Launch the web dashboard

### Programmatic Usage

You can also use the modules directly in Python:

```python
from src.scraper.kaspi_scraper import KaspiScraper
from src.analytics.statistics import PriceAnalyzer
from src.analytics.visualizer import DataVisualizer

# Scrape data
scraper = KaspiScraper(delay=2.0)
products = scraper.scrape_category("https://kaspi.kz/shop/c/portable%20speakers/")

# Analyze data
analyzer = PriceAnalyzer(products)
analysis = analyzer.generate_summary_report()

# Create visualizations
visualizer = DataVisualizer(products)
charts = visualizer.create_all_visualizations()
```

## 📁 Project Structure

```
SCRAPER_MARKETPLACE/
├── src/
│   ├── scraper/
│   │   └── kaspi_scraper.py          # Main scraping module
│   ├── analytics/
│   │   ├── statistics.py             # Statistical analysis
│   │   └── visualizer.py             # Data visualization
│   └── dashboard/
│       ├── app.py                    # Flask web application
│       └── templates/                # HTML templates
│           ├── base.html
│           ├── index.html
│           └── dashboard.html
├── data/
│   ├── raw/                          # Raw scraped data (JSON)
│   ├── analysis/                     # Analysis results (JSON)
│   └── visualizations/               # Generated charts (PNG)
├── main.py                           # Main CLI script
├── requirements.txt                  # Python dependencies
└── README.md                         # This file
```

## 📈 Example Analysis Results

### Portable Speakers Analysis (12 products)

**Basic Statistics:**
- Total products: 12
- Mean price: 3,639.33 ₸
- Median price: 2,199.00 ₸
- Price range: 900.00 - 17,067.00 ₸
- Standard deviation: 4,444.65 ₸

**Outlier Detection:**
- 1 outlier detected (8.3%) using IQR method
- Outlier: SinG-e ZQS-8301 (17,067.00 ₸)

**Brand Analysis:**
- **KINYO**: 2 products, avg price: 1,448.50 ₸
- **BT SPEAKER**: 5 products, avg price: 3,456.60 ₸
- **T&G**: 3 products, avg price: 1,158.67 ₸
- **SinG-e**: 2 products, avg price: 10,008.00 ₸

**Rating Analysis:**
- **Good (4-4.5)**: 6 products, avg price: 1,212.17 ₸
- **Excellent (4.5-5)**: 6 products, avg price: 6,066.50 ₸

## 🔧 Configuration

### Scraping Settings

- **Delay**: Default 2 seconds between requests (configurable)
- **User Agent**: Configured to mimic a real browser
- **Timeout**: 10 seconds for HTTP requests
- **Product Limit**: 15 products per category (as requested)

### Analysis Settings

- **Outlier Methods**: IQR, Z-score, Modified Z-score
- **Rating Ranges**: Low (0-3), Medium (3-4), Good (4-4.5), Excellent (4.5-5)
- **Visualization**: High-resolution PNG images (300 DPI)

## 🌐 Web Dashboard

The Flask dashboard provides:

- **Home Page**: List of available data files
- **Analysis Dashboard**: Detailed statistics and visualizations
- **Interactive Charts**: Generated visualizations
- **Data Preview**: Quick data inspection
- **Responsive Design**: Works on desktop and mobile

### Dashboard Features

- Real-time data loading
- Interactive statistics cards
- Brand comparison tables
- Outlier analysis with detailed product information
- Visualization gallery
- Export capabilities

## ⚠️ Important Notes

### Ethical Scraping

- **Respectful Delays**: Built-in delays between requests
- **Rate Limiting**: Configurable request timing
- **User Agent**: Proper browser identification
- **Error Handling**: Graceful failure handling

### Data Quality

- **Validation**: Automatic data validation and cleaning
- **Error Handling**: Robust error handling for malformed data
- **Logging**: Comprehensive logging for debugging
- **Fallbacks**: Multiple extraction methods for reliability

### Legal Considerations

- **Terms of Service**: Ensure compliance with Kaspi.kz ToS
- **Rate Limits**: Respect server resources
- **Data Usage**: Use data responsibly and ethically
- **Attribution**: Proper attribution when using scraped data

## 🐛 Troubleshooting

### Common Issues

1. **No products found**
   - Check if the website structure has changed
   - Verify the URL is correct
   - Try increasing the delay between requests

2. **JSON parsing errors**
   - The scraper uses multiple extraction methods
   - Check the logs for specific error messages
   - Try running the scraper again

3. **Visualization errors**
   - Ensure matplotlib and seaborn are properly installed
   - Check if the data contains valid price information
   - Verify the output directory is writable

4. **Dashboard not loading**
   - Ensure Flask is installed: `pip install flask`
   - Check if port 5000 is available
   - Verify all dependencies are installed

### Debug Mode

Enable debug logging by modifying the logging level in the source files:

```python
logging.basicConfig(level=logging.DEBUG)
```

## 🔮 Future Enhancements

- **Multiple Marketplaces**: Support for other e-commerce sites
- **Real-time Monitoring**: Continuous price tracking
- **Price Alerts**: Notification system for price changes
- **Machine Learning**: Price prediction models
- **API Integration**: REST API for external access
- **Database Storage**: Persistent data storage
- **Advanced Analytics**: More sophisticated statistical methods

## 📝 License

This project is for educational and research purposes. Please ensure compliance with the terms of service of any websites you scrape.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## 📞 Support

For questions or issues, please check the troubleshooting section or create an issue in the project repository.

---

**Built with ❤️ using Python, Flask, Matplotlib, and BeautifulSoup**