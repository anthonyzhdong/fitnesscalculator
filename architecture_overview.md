# Adaptive Fitness Calculator - System Architecture

## High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                          CLIENT LAYER                                │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────────┐  │
│  │  React Web App │  │  Mobile App    │  │  Future: CLI Tools  │  │
│  │                │  │  (Future)      │  │                     │  │
│  └────────┬───────┘  └────────┬───────┘  └──────────┬──────────┘  │
│           │                   │                      │              │
│           └───────────────────┴──────────────────────┘              │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
                          HTTPS / REST API
                                 │
┌────────────────────────────────┴────────────────────────────────────┐
│                          API LAYER (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Authentication Middleware (JWT)                              │  │
│  └──────────────────────────────────────────────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐    │
│  │   User       │  │   Workout    │  │   Nutrition          │    │
│  │   Endpoints  │  │   Endpoints  │  │   Endpoints          │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────────────┘    │
│         │                  │                  │                     │
│         └──────────────────┴──────────────────┘                     │
└────────────────────────────┬────────────────────────────────────────┘
                             │
┌────────────────────────────┴────────────────────────────────────────┐
│                       BUSINESS LOGIC LAYER                           │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              CALCULATION ENGINE (Core Library)                │  │
│  │  ┌────────────┐  ┌────────────┐  ┌──────────────────────┐  │  │
│  │  │    BMR     │  │    NEAT    │  │    EEE (MET-based)   │  │  │
│  │  │ Calculator │  │ Calculator │  │      Calculator      │  │  │
│  │  └────────────┘  └────────────┘  └──────────────────────┘  │  │
│  │  ┌────────────┐  ┌────────────┐  ┌──────────────────────┐  │  │
│  │  │    TDEE    │  │   Weekly   │  │   Meal Planning      │  │  │
│  │  │ Calculator │  │ Adjustment │  │   Engine             │  │  │
│  │  └────────────┘  └────────────┘  └──────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              SERVICE LAYER (Business Operations)              │  │
│  │  - UserService  - WorkoutService  - MetricsService           │  │
│  │  - MealService  - AnalyticsService                           │  │
│  └──────────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────────┘
                             │
┌────────────────────────────┴────────────────────────────────────────┐
│                         DATA LAYER                                   │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              SQLAlchemy ORM (Data Access Layer)               │  │
│  └──────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              PostgreSQL Database (Production)                 │  │
│  │              SQLite Database (Development)                    │  │
│  │                                                               │  │
│  │  Tables: users, workouts, daily_metrics, meal_plans,         │  │
│  │          weekly_adjustments, activity_types                  │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                     EXTERNAL SERVICES (Future)                       │
│  ┌───────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │  Anthropic    │  │  Food DB API │  │  Wearable Integrations  │ │
│  │  Claude API   │  │  (USDA, etc) │  │  (Garmin, Strava)       │ │
│  └───────────────┘  └──────────────┘  └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

## Key Architectural Decisions

### 1. **Separation of Calculation Engine**
The calculation engine is a **pure Python library** with NO dependencies on:
- Database
- Web framework
- External APIs

**Why?**
- Easy to unit test with known inputs/outputs
- Can be used in CLI tools, notebooks, or future services
- Deterministic and transparent (core requirement)
- Could be published as a separate package

### 2. **Service Layer Pattern**
Business operations (e.g., "create workout and recalculate TDEE") are in service classes.

**Why?**
- Keeps API endpoints thin (just request/response handling)
- Reusable business logic
- Easier to test complex workflows

### 3. **Database Abstraction**
Using SQLAlchemy ORM with support for both SQLite (dev) and PostgreSQL (prod).

**Why?**
- Easy local development without PostgreSQL setup
- Production-ready with minimal changes
- Type-safe queries with proper models

### 4. **Future-Proof for AI**
AI features are designed as **optional enhancements**, not core functionality.

**Why?**
- Core calculations remain deterministic
- Users can opt-out of AI features
- Can swap AI providers without breaking the app
