# KeyStroke Auth Platform - Deployment Guide

This guide provides step-by-step instructions for deploying the KeyStroke Dynamics Authentication Platform to various cloud providers.

---

## Table of Contents

1. [Local Development](#local-development)
2. [Render Deployment (Recommended)](#render-deployment)
3. [AWS Deployment](#aws-deployment)
4. [Docker Deployment](#docker-deployment)
5. [Production Checklist](#production-checklist)

---

## Local Development

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- Git

### Quick Start

```bash
# Clone repository
git clone <repository-url>
cd keystroke-auth-platform

# Run setup script
chmod +x setup.sh
./setup.sh
```

### Access URLs

- Dashboard: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/api/docs

---

## Render Deployment

Render offers free tier hosting perfect for demos and small deployments.

### Step 1: Create Render Account

1. Go to https://render.com
2. Sign up with GitHub
3. Connect your repository

### Step 2: Deploy Using Blueprint

1. In your Render dashboard, click "New +"
2. Select "Blueprint"
3. Connect your GitHub repository
4. Render will automatically detect `render.yaml`
5. Click "Apply"

### Step 3: Configure Environment Variables

Render will automatically create:
- PostgreSQL database
- Redis instance
- Web services for backend and frontend

Update these environment variables in Render dashboard:

**Backend Service:**
- `SECRET_KEY` - Generate a random string (e.g., `openssl rand -hex 32`)
- `DEBUG` - Set to `false`

### Step 4: Deploy

Click "Create Resources" and Render will deploy everything automatically.

### Access URLs

After deployment:
- Frontend: `https://keystroke-auth-dashboard.onrender.com`
- Backend: `https://keystroke-auth-api.onrender.com`

---

## AWS Deployment

### Prerequisites

- AWS Account
- AWS CLI configured
- Docker installed

### Step 1: Create ECR Repositories

```bash
# Create repositories
aws ecr create-repository --repository-name keystroke-auth-backend
aws ecr create-repository --repository-name keystroke-auth-frontend
```

### Step 2: Build and Push Images

```bash
# Login to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com

# Build backend
cd backend
docker build -t keystroke-auth-backend .
docker tag keystroke-auth-backend:latest <account-id>.dkr.ecr.<region>.amazonaws.com/keystroke-auth-backend:latest
docker push <account-id>.dkr.ecr.<region>.amazonaws.com/keystroke-auth-backend:latest

# Build frontend
cd ../frontend
docker build -t keystroke-auth-frontend .
docker tag keystroke-auth-frontend:latest <account-id>.dkr.ecr.<region>.amazonaws.com/keystroke-auth-frontend:latest
docker push <account-id>.dkr.ecr.<region>.amazonaws.com/keystroke-auth-frontend:latest
```

### Step 3: Create RDS Database

```bash
# Create PostgreSQL instance
aws rds create-db-instance \
  --db-instance-identifier keystroke-auth-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --master-username postgres \
  --master-user-password <password> \
  --allocated-storage 20
```

### Step 4: Create ECS Cluster

```bash
# Create cluster
aws ecs create-cluster --cluster-name keystroke-auth-cluster

# Create task definitions and services
# (See infrastructure/ecs-task-definition.json)
```

### Step 5: Deploy

Use AWS Console or CLI to deploy ECS services.

---

## Docker Deployment

### Single Server Deployment

```bash
# On your server
git clone <repository-url>
cd keystroke-auth-platform

# Create environment file
cp .env.example .env
# Edit .env with your production values

# Start services
docker-compose up -d
```

### With SSL (Let's Encrypt)

```bash
# Install certbot
sudo apt-get install certbot

# Get certificates
sudo certbot certonly --standalone -d yourdomain.com

# Update docker-compose to mount certificates
# (See docker-compose.prod.yml)
```

---

## Production Checklist

### Security

- [ ] Change all default passwords
- [ ] Generate new SECRET_KEY
- [ ] Enable HTTPS/SSL
- [ ] Configure firewall rules
- [ ] Set up DDoS protection
- [ ] Enable rate limiting
- [ ] Configure CORS properly
- [ ] Set up security headers

### Database

- [ ] Use strong database password
- [ ] Enable automated backups
- [ ] Set up read replicas (if needed)
- [ ] Configure connection pooling
- [ ] Enable query logging (optional)

### Monitoring

- [ ] Set up application monitoring (e.g., DataDog, New Relic)
- [ ] Configure log aggregation (e.g., ELK stack)
- [ ] Set up alerting (e.g., PagerDuty)
- [ ] Monitor database performance
- [ ] Track API response times

### Scaling

- [ ] Configure auto-scaling
- [ ] Set up load balancer
- [ ] Use CDN for static assets
- [ ] Optimize database queries
- [ ] Enable caching

### Compliance

- [ ] GDPR compliance review
- [ ] Privacy policy
- [ ] Terms of service
- [ ] Data retention policy
- [ ] Security audit

---

## Troubleshooting

### Common Issues

**Database Connection Failed**
```bash
# Check PostgreSQL is running
docker-compose ps

# Check logs
docker-compose logs postgres
```

**Backend Won't Start**
```bash
# Check backend logs
docker-compose logs backend

# Verify environment variables
cat .env
```

**Frontend Build Fails**
```bash
# Rebuild frontend
cd frontend
rm -rf node_modules
npm install
npm run build
```

---

## Support

For deployment support:
- Email: support@keystrokeauth.com
- Documentation: http://localhost:8000/api/docs (local)

---

**Last Updated:** February 2024
