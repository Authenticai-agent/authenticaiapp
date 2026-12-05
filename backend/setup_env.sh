#!/bin/bash

# Backend Configuration
echo 'BACKEND_PORT=8000' > .env
echo 'BACKEND_HOST=0.0.0.0' >> .env
echo 'BACKEND_ENVIRONMENT=development' >> .env
echo 'BACKEND_LOG_LEVEL=debug' >> .env

# Supabase Configuration
echo 'SUPABASE_URL=https://mvzedizusolvyzqddevm.supabase.co' >> .env
echo "SUPABASE_KEY=${SUPABASE_ANON_KEY:?set SUPABASE_ANON_KEY}" >> .env
echo "SUPABASE_SERVICE_KEY=${SUPABASE_SERVICE_KEY:?set SUPABASE_SERVICE_KEY}" >> .env

# Database Configuration
echo 'DATABASE_URL=postgresql://postgres:postgres@localhost:5432/authenticai' >> .env
echo 'REDIS_URL=redis://localhost:6379' >> .env

# API Keys
echo "OPENWEATHER_API_KEY=${OPENWEATHER_API_KEY:?set OPENWEATHER_API_KEY}" >> .env
echo "AIRNOW_API_KEY=${AIRNOW_API_KEY:?set AIRNOW_API_KEY}" >> .env
echo "PURPLEAIR_API_KEY=${PURPLEAIR_API_KEY:?set PURPLEAIR_API_KEY}" >> .env

# JWT Configuration
echo "JWT_SECRET=${JWT_SECRET:?set JWT_SECRET}" >> .env
echo 'JWT_ALGORITHM=HS256' >> .env
echo 'JWT_EXPIRE_MINUTES=30' >> .env

# Frontend Configuration
echo 'FRONTEND_URL=http://localhost:3000' >> .env
echo 'ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000' >> .env

# Stripe Configuration (for payments)
echo 'STRIPE_SECRET_KEY=your_stripe_secret_key_here' >> .env
echo 'STRIPE_WEBHOOK_SECRET=your_stripe_webhook_secret_here' >> .env
echo 'STRIPE_PUBLISHABLE_KEY=your_stripe_publishable_key_here' >> .env

# Email Configuration (if needed)
echo 'SMTP_SERVER=smtp.example.com' >> .env
echo 'SMTP_PORT=587' >> .env
echo 'SMTP_USERNAME=your_smtp_username' >> .env
echo 'SMTP_PASSWORD=your_smtp_password' >> .env
echo 'EMAIL_FROM=noreply@authenticai.com' >> .env

# OpenAI Configuration
echo 'OPENAI_API_KEY=your_openai_api_key_here' >> .env

# Google Gemini Configuration
echo 'GOOGLE_API_KEY=your_google_gemini_api_key_here' >> .env

echo 'Environment variables have been set in .env file.'
