# MVP Development Roadmap (6-Week Plan)

## Development Philosophy

**Build in this order:**
1. **Core Library** (calculation engine) - Pure Python, no dependencies
2. **Data Layer** (models, migrations) - Database structure
3. **Service Layer** (business logic) - Orchestration
4. **API Layer** (FastAPI endpoints) - External interface
5. **Testing** (unit, integration) - Quality assurance

**Why This Order?**
- Bottom-up approach ensures foundation is solid
- Each layer can be tested independently
- Calculation engine can be used in tests, notebooks, CLI tools
- API is the thinnest layer (just request/response handling)

---

## Week 1: Foundation & Calculation Engine

### Day 1-2: Project Setup & Core Library Structure

**Tasks:**
```
adaptive-fitness-calculator/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py           # FastAPI app entry point
│   │   ├── config.py         # Configuration management
│   │   ├── core/             # Calculation engine (pure Python)
│   │   │   ├── __init__.py
│   │   │   ├── bmr.py        # BMR calculations
│   │   │   ├── neat.py       # NEAT calculations
│   │   │   ├── eee.py        # Exercise energy expenditure
│   │   │   ├── tdee.py       # TDEE orchestration
│   │   │   ├── adjustment.py # Weekly adjustment algorithm
│   │   │   └── types.py      # Data classes / types
│   │   ├── models/           # SQLAlchemy models
│   │   ├── services/         # Business logic
│   │   ├── api/              # API routes
│   │   └── utils/            # Helpers
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── alembic/              # Database migrations
├── frontend/                 # (Week 5-6)
├── docs/
├── .env.example
└── README.md
```

**Setup Tasks:**
- [ ] Initialize Git repository
- [ ] Create virtual environment: `python -m venv venv`
- [ ] Install core dependencies: FastAPI, SQLAlchemy, psycopg2, pytest
- [ ] Setup environment variables (.env file)
- [ ] Configure pre-commit hooks (black, flake8, mypy)

---

### Day 3-4: Calculation Engine - BMR & NEAT

**File: `app/core/types.py`**
```python
from dataclasses import dataclass
from enum import Enum

class Sex(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"

class NEATLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"

@dataclass
class UserProfile:
    age: int
    sex: Sex
    height_cm: float
    weight_kg: float
    body_fat_pct: float | None = None
    neat_level: NEATLevel = NEATLevel.LIGHTLY_ACTIVE

@dataclass
class BMRResult:
    bmr_kcal: float
    formula_used: str  # "mifflin_st_jeor" or "katch_mcardle"
    components: dict   # Breakdown for transparency
```

**File: `app/core/bmr.py`**
```python
from app.core.types import UserProfile, BMRResult, Sex

def calculate_bmr(profile: UserProfile) -> BMRResult:
    """
    Calculate Basal Metabolic Rate using appropriate formula.
    Returns BMRResult with calculation breakdown.
    """
    
    # Use Katch-McArdle if body fat % is provided
    if profile.body_fat_pct is not None:
        return _katch_mcardle(profile)
    else:
        return _mifflin_st_jeor(profile)

def _mifflin_st_jeor(profile: UserProfile) -> BMRResult:
    """Mifflin-St Jeor equation"""
    base = (10 * profile.weight_kg) + (6.25 * profile.height_cm) - (5 * profile.age)
    
    if profile.sex == Sex.MALE:
        bmr = base + 5
    elif profile.sex == Sex.FEMALE:
        bmr = base - 161
    else:
        # For "other", use average or allow manual override
        bmr = base - 78  # Midpoint between male/female adjustments
    
    return BMRResult(
        bmr_kcal=round(bmr, 1),
        formula_used="mifflin_st_jeor",
        components={
            "weight_component": round(10 * profile.weight_kg, 1),
            "height_component": round(6.25 * profile.height_cm, 1),
            "age_component": round(-5 * profile.age, 1),
            "sex_adjustment": 5 if profile.sex == Sex.MALE else -161
        }
    )

def _katch_mcardle(profile: UserProfile) -> BMRResult:
    """Katch-McArdle equation (uses lean body mass)"""
    lean_mass_kg = profile.weight_kg * (1 - profile.body_fat_pct / 100)
    bmr = 370 + (21.6 * lean_mass_kg)
    
    return BMRResult(
        bmr_kcal=round(bmr, 1),
        formula_used="katch_mcardle",
        components={
            "lean_body_mass_kg": round(lean_mass_kg, 2),
            "base": 370,
            "lbm_multiplier": 21.6
        }
    )
```

**File: `app/core/neat.py`**
```python
from app.core.types import NEATLevel

NEAT_MULTIPLIERS = {
    NEATLevel.SEDENTARY: 1.2,
    NEATLevel.LIGHTLY_ACTIVE: 1.375,
    NEATLevel.MODERATELY_ACTIVE: 1.55,
    NEATLevel.VERY_ACTIVE: 1.725
}

def calculate_neat_calories(bmr_kcal: float, neat_level: NEATLevel) -> float:
    """
    Calculate Non-Exercise Activity Thermogenesis.
    Returns additional calories burned from daily activities.
    """
    multiplier = NEAT_MULTIPLIERS[neat_level]
    neat_calories = bmr_kcal * (multiplier - 1.0)
    return round(neat_calories, 1)
```

**Tests: `tests/unit/test_bmr.py`**
```python
import pytest
from app.core.bmr import calculate_bmr
from app.core.types import UserProfile, Sex, NEATLevel

def test_mifflin_st_jeor_male():
    """Test BMR calculation for a male using known values"""
    profile = UserProfile(
        age=30,
        sex=Sex.MALE,
        height_cm=180,
        weight_kg=80
    )
    result = calculate_bmr(profile)
    
    # Expected: (10*80) + (6.25*180) - (5*30) + 5 = 800 + 1125 - 150 + 5 = 1780
    assert result.bmr_kcal == 1780.0
    assert result.formula_used == "mifflin_st_jeor"

def test_mifflin_st_jeor_female():
    """Test BMR calculation for a female"""
    profile = UserProfile(
        age=25,
        sex=Sex.FEMALE,
        height_cm=165,
        weight_kg=60
    )
    result = calculate_bmr(profile)
    
    # Expected: (10*60) + (6.25*165) - (5*25) - 161 = 600 + 1031.25 - 125 - 161 = 1345.25
    assert result.bmr_kcal == 1345.2
    assert result.formula_used == "mifflin_st_jeor"

def test_katch_mcardle_with_body_fat():
    """Test BMR with body fat percentage (Katch-McArdle)"""
    profile = UserProfile(
        age=30,
        sex=Sex.MALE,
        height_cm=180,
        weight_kg=80,
        body_fat_pct=15.0
    )
    result = calculate_bmr(profile)
    
    # Lean mass: 80 * (1 - 0.15) = 68 kg
    # BMR: 370 + (21.6 * 68) = 370 + 1468.8 = 1838.8
    assert result.bmr_kcal == 1838.8
    assert result.formula_used == "katch_mcardle"
```

**Deliverables:**
- [ ] BMR calculation module with both formulas
- [ ] NEAT calculation module
- [ ] Type definitions for core data structures
- [ ] Unit tests with >95% coverage
- [ ] Documentation strings for all functions

---

### Day 5-7: Calculation Engine - EEE, TDEE, Adjustments

**File: `app/core/eee.py`**
```python
from dataclasses import dataclass
from typing import List

@dataclass
class Workout:
    activity_type: str
    met_value: float
    duration_hours: float

def calculate_exercise_calories(
    workouts: List[Workout],
    weight_kg: float
) -> dict:
    """
    Calculate Exercise Energy Expenditure for all workouts.
    Returns breakdown and total.
    """
    total_kcal = 0
    breakdown = []
    
    for workout in workouts:
        kcal = workout.met_value * weight_kg * workout.duration_hours
        total_kcal += kcal
        breakdown.append({
            "activity": workout.activity_type,
            "met": workout.met_value,
            "duration_hours": workout.duration_hours,
            "calories": round(kcal, 1)
        })
    
    return {
        "total_eee_kcal": round(total_kcal, 1),
        "workouts": breakdown
    }
```

**File: `app/core/tdee.py`**
```python
from app.core.types import UserProfile
from app.core.bmr import calculate_bmr
from app.core.neat import calculate_neat_calories
from app.core.eee import calculate_exercise_calories, Workout
from typing import List
from enum import Enum

class Goal(str, Enum):
    MAINTENANCE = "maintenance"
    MODERATE_SURPLUS = "moderate_surplus"
    AGGRESSIVE_SURPLUS = "aggressive_surplus"
    MODERATE_DEFICIT = "moderate_deficit"
    AGGRESSIVE_DEFICIT = "aggressive_deficit"

GOAL_ADJUSTMENTS = {
    Goal.MAINTENANCE: 0,
    Goal.MODERATE_SURPLUS: 275,
    Goal.AGGRESSIVE_SURPLUS: 500,
    Goal.MODERATE_DEFICIT: -275,
    Goal.AGGRESSIVE_DEFICIT: -625
}

def calculate_tdee(
    profile: UserProfile,
    workouts: List[Workout],
    goal: Goal
) -> dict:
    """
    Master function: Calculate Total Daily Energy Expenditure.
    Returns complete breakdown and final target.
    """
    
    # Step 1: BMR
    bmr_result = calculate_bmr(profile)
    bmr = bmr_result.bmr_kcal
    
    # Step 2: NEAT
    neat = calculate_neat_calories(bmr, profile.neat_level)
    
    # Step 3: EEE
    eee_result = calculate_exercise_calories(workouts, profile.weight_kg)
    eee = eee_result["total_eee_kcal"]
    
    # Step 4: Raw TDEE
    raw_tdee = bmr + neat + eee
    
    # Step 5: Adjust for TEF (10% of total)
    adjusted_tdee = raw_tdee / 0.90
    
    # Step 6: Apply goal adjustment
    goal_adjustment = GOAL_ADJUSTMENTS[goal]
    final_target = adjusted_tdee + goal_adjustment
    
    return {
        "bmr_kcal": bmr,
        "neat_kcal": neat,
        "eee_kcal": eee,
        "raw_tdee": round(raw_tdee, 1),
        "tef_adjustment": round(adjusted_tdee - raw_tdee, 1),
        "adjusted_tdee": round(adjusted_tdee, 1),
        "goal": goal.value,
        "goal_adjustment": goal_adjustment,
        "final_target_kcal": round(final_target, 0),
        "breakdown": {
            "bmr_details": bmr_result.components,
            "workouts": eee_result["workouts"]
        }
    }
```

**File: `app/core/adjustment.py`**
```python
from typing import List
from dataclasses import dataclass

@dataclass
class WeeklyAnalysis:
    previous_week_avg: float
    current_week_avg: float
    actual_change_kg: float
    target_change_kg: float
    deviation_kg: float
    adjustment_kcal: int
    needs_adjustment: bool
    reason: str

def calculate_weekly_adjustment(
    current_week_weights: List[float],
    previous_week_weights: List[float],
    target_rate_kg_per_week: float,
    tolerance_kg: float = 0.15
) -> WeeklyAnalysis:
    """
    Analyze weekly weight trend and recommend caloric adjustment.
    """
    
    prev_avg = sum(previous_week_weights) / len(previous_week_weights)
    curr_avg = sum(current_week_weights) / len(current_week_weights)
    
    actual_change = curr_avg - prev_avg
    deviation = actual_change - target_rate_kg_per_week
    
    needs_adjustment = abs(deviation) > tolerance_kg
    
    if needs_adjustment:
        # 1 kg = 7700 kcal, divided by 7 days
        adjustment_kcal = round((deviation * 7700) / 7)
        reason = f"Weight change ({actual_change:.2f} kg) deviates from target ({target_rate_kg_per_week:.2f} kg)"
    else:
        adjustment_kcal = 0
        reason = "Weight change within target range, no adjustment needed"
    
    return WeeklyAnalysis(
        previous_week_avg=round(prev_avg, 2),
        current_week_avg=round(curr_avg, 2),
        actual_change_kg=round(actual_change, 3),
        target_change_kg=target_rate_kg_per_week,
        deviation_kg=round(deviation, 3),
        adjustment_kcal=adjustment_kcal,
        needs_adjustment=needs_adjustment,
        reason=reason
    )
```

**Tests: `tests/unit/test_adjustment.py`**
```python
def test_weekly_adjustment_losing_too_slowly():
    """User in deficit but not losing enough weight"""
    current = [75.2, 75.0, 74.9, 75.1, 75.0, 74.8, 75.0]  # Avg: 75.0
    previous = [75.5, 75.4, 75.6, 75.3, 75.5, 75.4, 75.5]  # Avg: 75.46
    
    analysis = calculate_weekly_adjustment(
        current_week_weights=current,
        previous_week_weights=previous,
        target_rate_kg_per_week=-0.5  # Want to lose 0.5 kg/week
    )
    
    # Actual change: 75.0 - 75.46 = -0.46 kg
    # Target: -0.5 kg
    # Deviation: -0.46 - (-0.5) = +0.04 kg (losing slower, need more deficit)
    # But 0.04 < 0.15 tolerance, so no adjustment
    assert analysis.needs_adjustment == False
    assert analysis.adjustment_kcal == 0

def test_weekly_adjustment_needs_correction():
    """User significantly off target"""
    current = [75.0, 75.1, 75.2, 75.0, 75.1, 74.9, 75.0]  # Avg: 75.04
    previous = [76.0, 75.9, 76.1, 75.8, 76.0, 75.9, 76.0]  # Avg: 75.96
    
    analysis = calculate_weekly_adjustment(
        current_week_weights=current,
        previous_week_weights=previous,
        target_rate_kg_per_week=-0.5
    )
    
    # Actual: -0.92 kg, Target: -0.5 kg
    # Deviation: -0.42 kg (losing too fast)
    # Adjustment: (-0.42 * 7700) / 7 = -462 kcal (reduce deficit)
    assert analysis.needs_adjustment == True
    assert analysis.adjustment_kcal == -462
```

**Deliverables:**
- [ ] Complete TDEE calculation pipeline
- [ ] Weekly adjustment algorithm
- [ ] Integration tests for full calculation flows
- [ ] Edge case handling (zero workouts, extreme values)
- [ ] Performance benchmarks

---

## Week 2: Data Layer & Database

### Day 8-9: SQLAlchemy Models

**Tasks:**
- [ ] Implement all models from schema design
- [ ] Create database initialization script
- [ ] Setup Alembic for migrations
- [ ] Create seed data for ACTIVITY_TYPES table

**File: `app/models/user.py`**
```python
# (See database_schema.md for complete implementation)
```

**File: `alembic/versions/001_initial_schema.py`**
```python
# Migration to create all tables
```

---

### Day 10-11: Database Layer Tests

**Tests:**
- [ ] Model relationships (user -> workouts, user -> metrics)
- [ ] Constraints (unique indexes, foreign keys)
- [ ] CRUD operations for each model
- [ ] Transaction rollback scenarios

---

### Day 12-14: Service Layer

**File: `app/services/user_service.py`**
```python
class UserService:
    def __init__(self, db_session):
        self.db = db_session
    
    def create_user(self, email: str, password: str, profile_data: dict) -> User:
        """Create new user with profile"""
        # Hash password
        # Create user record
        # Return user
        pass
    
    def get_user_profile(self, user_id: UUID) -> UserProfile:
        """Get user and convert to calculation-engine UserProfile"""
        pass
    
    def update_current_weight(self, user_id: UUID, new_weight: float):
        """Update denormalized current_weight field"""
        pass
```

**File: `app/services/calculation_service.py`**
```python
from app.core.tdee import calculate_tdee, Goal
from app.services.user_service import UserService
from app.services.workout_service import WorkoutService

class CalculationService:
    def __init__(self, db_session):
        self.user_service = UserService(db_session)
        self.workout_service = WorkoutService(db_session)
    
    def calculate_daily_target(self, user_id: UUID, date: date) -> dict:
        """
        Calculate TDEE for a specific date.
        Combines user profile with scheduled workouts.
        """
        # Get user profile
        profile = self.user_service.get_user_profile(user_id)
        
        # Get workouts for this date
        workouts = self.workout_service.get_workouts_for_date(user_id, date)
        
        # Convert to calculation engine format
        workout_objects = [
            Workout(
                activity_type=w.activity_type,
                met_value=self._get_met_value(w.activity_type),
                duration_hours=w.duration_min / 60.0
            )
            for w in workouts
        ]
        
        # Calculate using core engine
        result = calculate_tdee(profile, workout_objects, Goal(user.goal))
        
        return result
```

**Deliverables:**
- [ ] UserService (CRUD + profile management)
- [ ] WorkoutService (CRUD + weekly summaries)
- [ ] MetricsService (weight tracking + trend analysis)
- [ ] CalculationService (orchestrates core calculations)
- [ ] AdjustmentService (weekly analysis + recommendations)
- [ ] Integration tests for all services

---

## Week 3-4: API Layer & Authentication

### Day 15-18: FastAPI Endpoints

**File: `app/api/routes/users.py`**
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.user_service import UserService
from app.api.dependencies import get_current_user, get_db

router = APIRouter(prefix="/api/users", tags=["users"])

@router.get("/profile")
def get_profile(
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """Get current user's profile"""
    service = UserService(db)
    return service.get_user_profile(current_user.id)

@router.put("/profile")
def update_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """Update user profile"""
    service = UserService(db)
    return service.update_profile(current_user.id, profile_data)
```

**File: `app/api/routes/workouts.py`**
```python
@router.post("/workouts")
def create_workout(
    workout_data: WorkoutCreate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """Create new workout"""
    pass

@router.get("/workouts/week")
def get_week_workouts(
    start_date: date,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """Get all workouts for a specific week"""
    pass
```

**Authentication Implementation:**
- [ ] JWT token generation and validation
- [ ] Password hashing (bcrypt)
- [ ] Login/logout endpoints
- [ ] Token refresh mechanism
- [ ] Middleware for protected routes

**Deliverables:**
- [ ] All API endpoints from PRD
- [ ] Request/response validation (Pydantic models)
- [ ] Error handling and status codes
- [ ] API documentation (FastAPI auto-generated)
- [ ] Postman/Thunder Client collection

---

### Day 19-21: Calculation Endpoints

**File: `app/api/routes/calculations.py`**
```python
@router.post("/calculate/tdee")
def calculate_tdee_endpoint(
    date: date,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Calculate TDEE for a specific date.
    Returns complete breakdown.
    """
    service = CalculationService(db)
    result = service.calculate_daily_target(current_user.id, date)
    return result

@router.post("/adjust/weekly")
def trigger_weekly_adjustment(
    week_end_date: date,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Analyze weekly weight trend and recommend adjustment.
    Requires 14 days of weight data (current + previous week).
    """
    service = AdjustmentService(db)
    analysis = service.analyze_week(current_user.id, week_end_date)
    
    if analysis.needs_adjustment:
        # Save recommendation to database
        service.save_adjustment(current_user.id, analysis)
    
    return analysis
```

---

## Week 4: Meal Planning & Integration Testing

### Day 22-24: Basic Meal Planning

**Simple template-based meal planning for MVP:**
- [ ] Macronutrient calculation (protein, fat, carbs)
- [ ] Meal distribution based on training schedule
- [ ] Template meal descriptions (not full recipes yet)
- [ ] Pre/post workout timing logic

**File: `app/services/meal_service.py`**
```python
class MealService:
    def generate_meal_plan(
        self,
        user_id: UUID,
        date: date,
        calorie_target: int
    ) -> List[MealPlan]:
        """
        Generate simple meal plan for the day.
        Returns list of meals with timing and macros.
        """
        # Calculate macros
        # Check for workouts this day
        # Distribute meals with appropriate timing
        # Return meal plan
        pass
```

---

### Day 25-28: Integration & End-to-End Testing

**Test Scenarios:**
1. **New User Onboarding Flow**
   - Create account
   - Set profile
   - Add first workout
   - Get TDEE calculation

2. **Weekly Training Cycle**
   - Add 7 days of workouts
   - Log daily weights
   - Trigger weekly adjustment
   - Apply recommendation

3. **Goal Change Scenario**
   - User switches from deficit to maintenance
   - Calculations update correctly

**Deliverables:**
- [ ] Complete integration test suite
- [ ] End-to-end API tests
- [ ] Performance benchmarks (target: <200ms for calculations)
- [ ] Load testing (simulate 100 concurrent users)

---

## Week 5-6: Frontend (React) - OPTIONAL FOR BACKEND-FIRST

If focusing on backend only, this can be deferred. However, basic frontend helps with testing:

### Minimal UI for Testing:
- [ ] Login/Register forms
- [ ] Weekly calendar view (read-only)
- [ ] Workout entry form
- [ ] Weight logging form
- [ ] TDEE display dashboard

---

## Testing Strategy

### Unit Tests (Target: >90% Coverage)
```
tests/unit/
├── test_bmr.py          # All BMR formulas
├── test_neat.py         # NEAT calculations
├── test_eee.py          # Exercise calories
├── test_tdee.py         # Full TDEE pipeline
├── test_adjustment.py   # Weekly adjustments
└── test_models.py       # Database models
```

### Integration Tests
```
tests/integration/
├── test_user_service.py
├── test_calculation_service.py
├── test_api_workouts.py
└── test_weekly_flow.py  # Complete weekly cycle
```

### Example Test Cases

**Critical Test Cases:**
1. BMR matches published formula values (validation datasets)
2. TDEE calculation is deterministic (same inputs = same outputs)
3. Weekly adjustment handles edge cases (missing weights, first week)
4. Macronutrient calculations sum to total calories
5. Database constraints prevent invalid data
6. API returns correct status codes
7. JWT authentication works correctly
8. Rate limiting and security

---

## Quality Assurance Checklist

- [ ] All calculations match PRD formulas exactly
- [ ] Transparent breakdown available for every calculation
- [ ] No randomness or AI-based estimates in core calculations
- [ ] All database operations are transactional
- [ ] API endpoints have proper error handling
- [ ] Security vulnerabilities addressed (SQL injection, XSS, etc.)
- [ ] Performance benchmarks met
- [ ] Documentation complete (API docs, README, inline comments)

---

## Deployment Preparation

### Week 6: Production Readiness

- [ ] Environment configuration (dev, staging, prod)
- [ ] Database migrations strategy
- [ ] Logging and monitoring setup
- [ ] Error tracking (Sentry or similar)
- [ ] API rate limiting
- [ ] CORS configuration
- [ ] SSL/HTTPS setup
- [ ] Backup strategy

### Docker Configuration
```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./app ./app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose for Local Development
```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:password@db:5432/adaptive_fitness
    depends_on:
      - db
  
  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=adaptive_fitness
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  postgres_data:
```

---

## Success Criteria for MVP

### Functional Requirements
✅ Users can create profiles with biometric data
✅ Users can schedule workouts in weekly calendar
✅ System calculates deterministic TDEE for any day
✅ Users can log daily weights
✅ System performs weekly analysis and recommends adjustments
✅ Basic meal planning with nutrient timing

### Technical Requirements
✅ Calculation engine is pure Python (no external dependencies)
✅ All calculations match PRD formulas exactly
✅ API response times < 200ms for calculations
✅ Database supports 1000+ users without performance issues
✅ 90%+ test coverage
✅ API documentation auto-generated

### Validation Requirements
✅ Compare calculations against published research data
✅ Test with real athlete data (if available)
✅ Verify against manual spreadsheet calculations
✅ Edge case handling (zero workouts, extreme weights, etc.)

---

## Post-MVP Roadmap

**Phase 2: Enhanced Features**
- Advanced meal planning with recipes
- Historical trend visualization
- Export/import data
- Mobile app

**Phase 3: AI Integration**
- Recipe generation
- Meal photo analysis
- Conversational interface
- Predictive analytics

**Phase 4: Social & Integration**
- Wearable device integration
- Social features
- Coach dashboard
- API for third-party apps
