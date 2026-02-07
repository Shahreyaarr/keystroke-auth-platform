# KeyStroke Dynamics Authentication Platform

**Enterprise-Grade Biometric Authentication SaaS**

> Author: Kamran Alam (Enrollment: A217131255059)  
> Institution: Amity University Rajasthan, Jaipur, India

---

## Overview

KeyStroke Dynamics Authentication Platform is a production-ready, enterprise-grade biometric authentication SaaS solution that uses keystroke dynamics (typing patterns) to verify user identity. This platform is designed for B2B SaaS delivery, white-label licensing, and embedded SDK integration.

### Key Features

- **Multi-Tenant SaaS Architecture**: Complete tenant isolation with custom branding
- **Keystroke Dynamics Engine**: ML-powered biometric authentication with 95%+ accuracy
- **Three Delivery Models**: SaaS API, White-Label, Embedded SDK
- **Enterprise Admin Dashboard**: Real-time analytics, user management, security monitoring
- **Billing & Subscriptions**: Razorpay/Stripe integration with usage-based pricing
- **Developer Portal**: Interactive API docs, SDKs, sandbox environment
- **Security & Compliance**: GDPR-compliant, AES-256 encryption, audit logging

---

## Quick Start (One-Command Setup)

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- Git

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd keystroke-auth-platform

# Run the setup script
chmod +x setup.sh
./setup.sh
```

The setup script will:
1. Check prerequisites
2. Build Docker images
3. Start all services (PostgreSQL, Redis, Backend, Frontend)
4. Run database migrations
5. Seed initial data

### Access URLs

After setup completes, access the platform at:

| Service | URL |
|---------|-----|
| Admin Dashboard | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Documentation | http://localhost:8000/api/docs |
| Health Check | http://localhost:8000/health |

### Default Credentials

**Super Admin:**
- Email: `admin@keystrokeauth.com`
- Password: `Admin@123`

**Demo Tenant Admin:**
- Email: `demo@example.com`
- Password: `Demo@123`
- Tenant ID: `demo-tenant`

---

## Architecture

### System Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Frontend      │────▶│   Backend API   │────▶│   PostgreSQL    │
│   (React)       │     │   (FastAPI)     │     │   (Primary DB)  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │     Redis       │
                        │  (Cache/Queue)  │
                        └─────────────────┘
```

### Technology Stack

**Backend:**
- Python 3.11+
- FastAPI (High-performance async framework)
- PostgreSQL 15 (Primary database)
- Redis (Caching and session storage)
- SQLAlchemy 2.0 (ORM)
- Scikit-learn (ML for keystroke analysis)

**Frontend:**
- React 18+
- TypeScript
- Tailwind CSS
- shadcn/ui components
- React Router

**DevOps:**
- Docker & Docker Compose
- Nginx (Reverse proxy)
- GitHub Actions (CI/CD ready)

---

## API Documentation

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | User login |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/logout` | User logout |

### Keystroke Dynamics Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/keystroke/enroll` | Enroll keystroke pattern |
| POST | `/api/v1/keystroke/verify` | Verify keystroke pattern |
| GET | `/api/v1/keystroke/template` | Get user's template |
| DELETE | `/api/v1/keystroke/template/{id}` | Delete template |

### User Management Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users` | List users |
| GET | `/api/v1/users/{id}` | Get user details |
| PUT | `/api/v1/users/{id}` | Update user |
| DELETE | `/api/v1/users/{id}` | Delete user |

Full API documentation is available at `/api/docs` when running the backend.

---

## Keystroke Dynamics Technology

### How It Works

1. **Enrollment**: User types a phrase multiple times to create a biometric template
2. **Feature Extraction**: System extracts:
   - Dwell times (how long keys are held)
   - Flight times (time between key releases and presses)
   - Digraphs/Trigraphs (timing patterns for key sequences)
   - Overall typing speed and rhythm

3. **Verification**: New typing samples are compared against the stored template
4. **Matching**: Random Forest algorithm calculates similarity score

### Security Features

- Templates are encrypted at rest (AES-256)
- Raw keystroke data is never stored
- Adaptive learning improves accuracy over time
- Continuous authentication option available

---

## Subscription Plans

| Plan | Price (INR) | Features |
|------|-------------|----------|
| Starter | ₹2,999/mo | 100 users, 10K auth/month |
| Growth | ₹14,999/mo | 500 users, 50K auth/month, White-label |
| Business | ₹49,999/mo | Unlimited users, 200K auth/month, 24/7 support |
| Enterprise | Custom | On-premise, custom ML models, dedicated infra |

---

## Development

### Local Development

```bash
# Start only database services
docker-compose up -d postgres redis

# Run backend locally (with hot reload)
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Run frontend locally (in another terminal)
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

---

## Deployment

### Production Deployment

1. Update environment variables in `docker-compose.yml`
2. Change default passwords and `SECRET_KEY`
3. Configure SSL/TLS certificates
4. Set up monitoring and backups

```bash
# Production build
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Cloud Deployment

The platform can be deployed to:
- AWS (ECS, EKS, or EC2)
- Google Cloud Platform (GKE or Cloud Run)
- Azure (AKS or App Service)
- Render/Railway (for quick deployment)

---

## Security Considerations

- All passwords are hashed with bcrypt
- JWT tokens with short expiration
- Rate limiting on all endpoints
- Input validation and sanitization
- SQL injection protection
- XSS protection
- CORS configured
- Security headers enabled

---

## License

This project is created for academic purposes as part of MSc Cyber Security coursework at Amity University Rajasthan.

---

## Support

For support and inquiries:
- Email: support@keystrokeauth.com
- Documentation: http://localhost:8000/api/docs (when running locally)

---

## Acknowledgments

- Amity University Rajasthan for academic guidance
- Open source community for the amazing tools and libraries

---

**Built with ❤️ by Kamran Alam (A217131255059)**
