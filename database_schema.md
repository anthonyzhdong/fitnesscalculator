# Database Schema Design

## Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                              USERS                                   │
├──────────────────────┬──────────────────────────────────────────────┤
│ PK  id               │ uuid                                          │
│     email            │ string, unique, indexed                       │
│     password_hash    │ string                                        │
│     created_at       │ timestamp                                     │
│     updated_at       │ timestamp                                     │
│                      │                                               │
│     age              │ integer                                       │
│     sex              │ enum ('male', 'female', 'other')             │
│     height_cm        │ decimal                                       │
│     current_weight   │ decimal (updated via daily_metrics)          │
│     body_fat_pct     │ decimal, nullable                            │
│     neat_level       │ enum (sedentary, lightly_active, etc)        │
│     goal             │ enum (surplus, maintenance, deficit)         │
│     target_rate      │ decimal (kg/week, can be negative)           │
└──────────────────────┴──────────────────────────────────────────────┘
                               │
                               │ 1:Many
                ┌──────────────┼──────────────┐
                │              │              │
                ▼              ▼              ▼
┌───────────────────────┐ ┌────────────────────────┐ ┌──────────────────┐
│      WORKOUTS         │ │    DAILY_METRICS       │ │  WEEKLY_ADJUSTS  │
├───────┬───────────────┤ ├────────┬───────────────┤ ├──────┬───────────┤
│ PK id │ uuid          │ │ PK id  │ uuid          │ │ PK id│ uuid      │
│ FK    │ user_id       │ │ FK     │ user_id       │ │ FK   │ user_id   │
│       │ date          │ │        │ date          │ │      │           │
│       │ start_time    │ │        │ weight_kg     │ │      │ week_start│
│       │ duration_min  │ │        │ caloric_target│ │      │ week_end  │
│       │ title         │ │        │ consumed_kcal │ │      │           │
│       │ activity_type │ │        │ notes         │ │      │ prev_avg  │
│       │ estimated_kcal│ │        │ created_at    │ │      │ curr_avg  │
│       │ notes         │ │        │               │ │      │ actual_chg│
│       │ created_at    │ │        │               │ │      │ target_chg│
└───────┴───────────────┘ └────────┴───────────────┘ │      │ deviation │
                │                                     │      │ adjustment│
                │ 1:1                                 │      │ applied   │
                ▼                                     │      │ created_at│
┌───────────────────────────────────┐                └──────┴───────────┘
│      WORKOUT_DETAILS              │
│      (Future: Optional)           │
├────────┬──────────────────────────┤
│ PK id  │ uuid                     │
│ FK     │ workout_id               │
│        │ exercise_name            │
│        │ sets, reps, weight       │
│        │ intensity, RPE           │
└────────┴──────────────────────────┘

                 ┌────────────────────┐
                 │   MEAL_PLANS       │
                 ├──────┬─────────────┤
                 │ PK id│ uuid        │
                 │ FK   │ user_id     │
                 │      │ date        │
                 │      │ meal_time   │
                 │      │ meal_type   │
                 │      │ description │
                 │      │ calories    │
                 │      │ protein_g   │
                 │      │ carbs_g     │
                 │      │ fat_g       │
                 │      │ created_at  │
                 └──────┴─────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                      ACTIVITY_TYPES (Reference Table)                │
├──────────────┬──────────────────────────────────────────────────────┤
│ PK id        │ integer                                               │
│    name      │ string (e.g., 'running_easy', 'cycling_vigorous')   │
│    category  │ string (e.g., 'running', 'cycling')                 │
│    met_value │ decimal                                               │
│    description│ text                                                 │
└──────────────┴──────────────────────────────────────────────────────┘
```

## Table Details

### USERS Table
**Purpose**: Store user profile and biometric data

**Key Columns**:
- `current_weight`: Denormalized for fast access; updated when daily_metrics are logged
- `neat_level`: Enum ensures only valid values
- `body_fat_pct`: Nullable; only required for Katch-McArdle formula

**Indexes**:
```sql
CREATE INDEX idx_users_email ON users(email);
```

---

### WORKOUTS Table
**Purpose**: Store scheduled workouts in the weekly calendar

**Key Columns**:
- `date`: Date of workout (not timestamp)
- `start_time`: Time of day (can be time type or string like "06:30")
- `activity_type`: Foreign key to ACTIVITY_TYPES or enum
- `estimated_kcal`: Can be calculated or manually entered

**Indexes**:
```sql
CREATE INDEX idx_workouts_user_date ON workouts(user_id, date);
CREATE INDEX idx_workouts_user_week ON workouts(user_id, date) 
  WHERE date >= CURRENT_DATE - INTERVAL '7 days';
```

**Constraints**:
- `duration_min` must be > 0
- `estimated_kcal` must be >= 0

---

### DAILY_METRICS Table
**Purpose**: Track daily weight and caloric targets/consumption

**Key Columns**:
- `date`: Unique per user (one entry per day)
- `weight_kg`: Morning weight
- `caloric_target`: Calculated target for this day
- `consumed_kcal`: Optional - for tracking actual intake

**Indexes**:
```sql
CREATE UNIQUE INDEX idx_daily_metrics_user_date ON daily_metrics(user_id, date);
CREATE INDEX idx_daily_metrics_recent ON daily_metrics(user_id, date DESC)
  LIMIT 30; -- For recent queries
```

**Constraints**:
- Unique constraint on (user_id, date)
- `weight_kg` must be > 0

---

### WEEKLY_ADJUSTMENTS Table
**Purpose**: Log weekly analysis and caloric adjustments

**Key Columns**:
- `week_start`, `week_end`: Date range for this analysis
- `prev_avg`, `curr_avg`: 7-day average weights
- `actual_chg`: Actual weight change (curr_avg - prev_avg)
- `target_chg`: Expected change based on goal
- `deviation`: actual_chg - target_chg
- `adjustment`: Recommended kcal adjustment per day
- `applied`: Boolean - did user accept the adjustment?

**Indexes**:
```sql
CREATE INDEX idx_weekly_adj_user_date ON weekly_adjustments(user_id, week_end DESC);
```

---

### MEAL_PLANS Table
**Purpose**: Store generated meal plans with timing

**Key Columns**:
- `meal_time`: Time of day (e.g., "07:00", "12:30")
- `meal_type`: Enum ('pre_workout', 'post_workout', 'regular', 'snack')
- `description`: Text description of meal
- Macros: `calories`, `protein_g`, `carbs_g`, `fat_g`

**Indexes**:
```sql
CREATE INDEX idx_meal_plans_user_date ON meal_plans(user_id, date);
```

---

### ACTIVITY_TYPES Table (Reference)
**Purpose**: Lookup table for MET values

**Sample Data**:
```
id | name              | category  | met_value | description
---+-------------------+-----------+-----------+------------------------
1  | running_easy      | running   | 8.0       | Easy pace (conversational)
2  | running_tempo     | running   | 12.0      | Tempo/threshold pace
3  | cycling_moderate  | cycling   | 8.0       | Moderate effort cycling
4  | strength_general  | strength  | 3.5       | General weight training
5  | crossfit_wod      | crossfit  | 10.0      | CrossFit workout
```

**Why Separate Table?**
- Allows admin to update MET values without changing code
- Users can see available activity types in a dropdown
- Can add custom activities per user in future

---

## Data Access Patterns

### Hot Queries (Must Be Fast)
```sql
-- Get user profile with current weight
SELECT * FROM users WHERE id = ?;

-- Get workouts for current week
SELECT * FROM workouts 
WHERE user_id = ? 
  AND date >= ? 
  AND date <= ?
ORDER BY date, start_time;

-- Get recent daily weights (for chart)
SELECT date, weight_kg 
FROM daily_metrics 
WHERE user_id = ? 
  AND date >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY date DESC;

-- Get today's meal plan
SELECT * FROM meal_plans
WHERE user_id = ? AND date = CURRENT_DATE
ORDER BY meal_time;
```

### Weekly Aggregations
```sql
-- Calculate 7-day moving average
SELECT AVG(weight_kg) as avg_weight
FROM daily_metrics
WHERE user_id = ?
  AND date >= ? AND date <= ?;

-- Weekly training summary
SELECT 
  activity_type,
  SUM(duration_min) as total_minutes,
  SUM(estimated_kcal) as total_calories
FROM workouts
WHERE user_id = ? AND date >= ? AND date <= ?
GROUP BY activity_type;
```

---

## Migration Strategy

### Phase 1 (MVP):
- Create all core tables: users, workouts, daily_metrics, weekly_adjustments
- Basic indexes on foreign keys and date columns
- Seed ACTIVITY_TYPES table with standard MET values

### Phase 2:
- Add meal_plans table
- Add workout_details table (optional)
- Performance optimization indexes based on actual query patterns

### Phase 3 (AI Features):
- Add tables for conversation history (if storing chat context)
- Add user preferences for AI features
- Add feedback tables (meal ratings, etc.)

---

## Database Initialization Script

```python
# models.py (SQLAlchemy ORM)

from sqlalchemy import Column, Integer, String, Decimal, DateTime, Date, Time, Enum, Boolean, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
import uuid
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    
    age = Column(Integer, nullable=False)
    sex = Column(Enum('male', 'female', 'other', name='sex_enum'), nullable=False)
    height_cm = Column(Decimal(5, 2), nullable=False)
    current_weight = Column(Decimal(5, 2), nullable=False)
    body_fat_pct = Column(Decimal(4, 2), nullable=True)
    neat_level = Column(Enum('sedentary', 'lightly_active', 'moderately_active', 'very_active', name='neat_enum'))
    goal = Column(Enum('surplus', 'maintenance', 'deficit', name='goal_enum'))
    target_rate = Column(Decimal(4, 2), nullable=False)  # kg/week
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workouts = relationship("Workout", back_populates="user", cascade="all, delete-orphan")
    daily_metrics = relationship("DailyMetric", back_populates="user", cascade="all, delete-orphan")

class Workout(Base):
    __tablename__ = 'workouts'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    duration_min = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    activity_type = Column(String(50), nullable=False)
    estimated_kcal = Column(Integer, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="workouts")
    
    __table_args__ = (
        Index('idx_workouts_user_date', 'user_id', 'date'),
    )

class DailyMetric(Base):
    __tablename__ = 'daily_metrics'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    date = Column(Date, nullable=False)
    weight_kg = Column(Decimal(5, 2), nullable=False)
    caloric_target = Column(Integer, nullable=False)
    consumed_kcal = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="daily_metrics")
    
    __table_args__ = (
        UniqueConstraint('user_id', 'date', name='uq_user_date'),
    )

# ... Additional models for WeeklyAdjustment, MealPlan, ActivityType
```

---

## Database Configuration

```python
# database.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./adaptive_fitness.db"  # Development default
)

# Production example: "postgresql://user:password@localhost/adaptive_fitness"

engine = create_engine(
    DATABASE_URL,
    echo=True if os.getenv("ENV") == "development" else False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```
