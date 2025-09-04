# Database Setup Guide

## 🚀 Quick Setup with Supabase

### 1. Create Supabase Project
1. Go to [supabase.com](https://supabase.com)
2. Sign up and create a new project
3. Wait for the project to be ready (~2 minutes)

### 2. Get Your Credentials
1. In your Supabase dashboard, go to **Settings** → **API**
2. Copy your **Project URL** and **anon public key**

### 3. Set Environment Variables
Create a `.env` file in the project root:

```bash
# .env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key-here
```

### 4. Run Database Schema
1. In your Supabase dashboard, go to **SQL Editor**
2. Copy and paste the contents of `database/schema.sql`
3. Click **Run** to create the tables

### 5. Test Connection
Run the test script to verify everything works:

```bash
python test_db_setup.py
```

## 🏗️ Database Schema

### Tables Created:
- **`categories`** - Product categories (bedroom_sets, smartphones, etc.)
- **`products`** - Individual products with range assignments

### Key Features:
- ✅ **Product-centric design** - Each product knows its range
- ✅ **Automatic statistics** - Category stats calculated automatically  
- ✅ **UUID primary keys** - Better for distributed systems
- ✅ **Timestamps** - Track when data was created/updated
- ✅ **Indexes** - Optimized for common queries

## 🔄 Migration Strategy

### Current State:
- ✅ **Dual mode**: App works with both database and JSON files
- ✅ **Fallback**: If database fails, falls back to JSON
- ✅ **Fresh start**: No need to migrate existing data

### Usage:
1. **With Database**: Full functionality, persistent data
2. **Without Database**: Falls back to JSON files (legacy mode)

## 🧪 Testing

Run the test script to verify:
- Database connection
- CRUD operations
- Schema validation

```bash
python test_db_setup.py
```

## 🚀 Ready to Go!

Once the test passes, your application will:
- Save scraped data to PostgreSQL
- Store product ranges in the database
- Calculate statistics automatically
- Provide better performance and reliability
