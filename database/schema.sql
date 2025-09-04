-- Simplified PostgreSQL Schema for Kaspi Marketplace Scraper
-- Designed for Supabase integration

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Categories table - stores product categories with analysis data
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) UNIQUE NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    url TEXT,
    
    -- Analysis data stored directly in category
    total_products INTEGER DEFAULT 0,
    mean_price DECIMAL(12,2),
    median_price DECIMAL(12,2),
    min_price DECIMAL(12,2),
    max_price DECIMAL(12,2),
    std_dev DECIMAL(12,2),
    analysis_type VARCHAR(50), -- manual_categorization, automatic, null
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Products table - stores individual product data with range
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    category_id UUID REFERENCES categories(id) ON DELETE CASCADE,
    
    -- Product data
    name TEXT NOT NULL,
    brand VARCHAR(255),
    price DECIMAL(12,2),
    rating DECIMAL(3,2),
    reviews_count INTEGER DEFAULT 0,
    url TEXT,
    
    -- Range assignment (low, mid, high, outliers, null)
    range_type VARCHAR(20),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for better performance
CREATE INDEX idx_products_category_id ON products(category_id);
CREATE INDEX idx_products_price ON products(price);
CREATE INDEX idx_products_rating ON products(rating);
CREATE INDEX idx_products_range_type ON products(range_type);
CREATE INDEX idx_products_brand ON products(brand);

-- Updated timestamp triggers
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_categories_updated_at BEFORE UPDATE ON categories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_products_updated_at BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function to recalculate category statistics
CREATE OR REPLACE FUNCTION recalculate_category_stats(cat_id UUID)
RETURNS VOID AS $$
DECLARE
    stats RECORD;
BEGIN
    SELECT 
        COUNT(*) as total,
        AVG(price) as mean,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) as median,
        MIN(price) as min_price,
        MAX(price) as max_price,
        STDDEV(price) as std_dev
    INTO stats
    FROM products 
    WHERE category_id = cat_id AND price IS NOT NULL;
    
    UPDATE categories SET
        total_products = stats.total,
        mean_price = stats.mean,
        median_price = stats.median,
        min_price = stats.min_price,
        max_price = stats.max_price,
        std_dev = stats.std_dev,
        updated_at = NOW()
    WHERE id = cat_id;
END;
$$ LANGUAGE plpgsql;

-- Row Level Security (RLS) - for future auth implementation
ALTER TABLE categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;

-- For now, allow all operations (no auth)
CREATE POLICY "Allow all operations" ON categories FOR ALL USING (true);
CREATE POLICY "Allow all operations" ON products FOR ALL USING (true);

-- Insert some sample categories
INSERT INTO categories (name, display_name, url) VALUES
('bedroom_sets', 'Bedroom Sets', 'https://kaspi.kz/shop/c/bedroom%20sets/'),
('smartphones', 'Smartphones', 'https://kaspi.kz/shop/c/smartphones/'),
('headphones', 'Headphones', 'https://kaspi.kz/shop/c/headphones/'),
('monitors', 'Monitors', 'https://kaspi.kz/shop/c/monitors/'),
('power_banks', 'Power Banks', 'https://kaspi.kz/shop/c/power%20banks/');
