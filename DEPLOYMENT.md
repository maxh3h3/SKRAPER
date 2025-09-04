# Railway Deployment Guide

## 🚀 Deploying to Railway

### Prerequisites
- Railway account (https://railway.app)
- GitHub repository with your code
- Supabase database already set up

### Step-by-Step Deployment

#### 1. Prepare Your Repository
```bash
# Make sure all files are committed
git add .
git commit -m "Prepare for Railway deployment"
git push origin main
```

#### 2. Create Railway Project
1. Go to https://railway.app
2. Click "New Project"
3. Select "Deploy from GitHub repo"
4. Choose your repository
5. Railway will auto-detect it's a Python project

#### 3. Configure Environment Variables
In Railway dashboard, go to Variables tab and add:

```
SUPABASE_URL=https://yqfjyskkxcjvcyuopnpl.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InlxZmp5c2treGNqdmN5dW9wbnBsIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTY5MDYwNjIsImV4cCI6MjA3MjQ4MjA2Mn0.34lb8zU9FV1TX5CREuqcpmKTvwy05zC_G2VRoiPlGAQ
RAILWAY_ENVIRONMENT_NAME=production
```

#### 4. Deploy
Railway will automatically:
- Detect Python runtime from `runtime.txt`
- Install dependencies from `requirements.txt`
- Start the app using gunicorn via `Procfile`

#### 5. Access Your App
- Railway will provide a public URL (e.g., `https://your-app.up.railway.app`)
- Your app will be accessible at this URL

## 📁 Deployment Files Created

### `requirements.txt`
- Lists all Python dependencies
- Similar to `package.json` in Node.js
- Railway runs `pip install -r requirements.txt`

### `Procfile`
- Tells Railway how to start your app
- Uses gunicorn (production WSGI server)
- Similar to `"start"` script in `package.json`

### `runtime.txt`
- Specifies Python version
- Ensures consistent runtime environment

### `railway.json`
- Railway-specific configuration
- Health checks and restart policies

## 🔧 Production Optimizations

### Gunicorn Configuration
- Production WSGI server (replaces Flask dev server)
- Better performance and stability
- Handles multiple requests concurrently

### Environment Detection
- Automatically detects Railway environment
- Disables debug mode in production
- Uses environment PORT variable

### Database Connection
- Already configured for Supabase
- Environment variables for security
- No changes needed

## 🚨 Important Notes

### Virtual Environment
- Railway handles this automatically
- No need to activate/deactivate venv
- Dependencies installed in isolated container

### Static Files
- Flask serves static files automatically
- No separate build step needed
- Templates and CSS included in deployment

### Logs and Monitoring
- View logs in Railway dashboard
- Monitor performance and errors
- Set up alerts if needed

## 🛠️ Troubleshooting

### Common Issues:

1. **Import Errors**: Make sure all dependencies are in `requirements.txt`
2. **Port Binding**: App must bind to `$PORT` environment variable
3. **Environment Variables**: Double-check Supabase credentials
4. **File Paths**: Use relative paths, not absolute ones

### Local Testing:
```bash
# Test with gunicorn locally
pip install gunicorn
gunicorn --bind 0.0.0.0:5001 src.dashboard.app:app
```

## 🎯 Next Steps After Deployment

1. Test all functionality on production URL
2. Set up custom domain (optional)
3. Configure monitoring and alerts
4. Set up automated deployments from GitHub
