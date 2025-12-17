# Adaptive Fitness Calculator - Project Kickoff Guide

**Welcome!** This document provides a comprehensive overview of how to start building the Adaptive Fitness Calculator based on your PRD.

---

## 📋 Quick Navigation

I've created detailed documentation for every aspect of the project:

1. **[architecture_overview.md](computer:///mnt/user-data/outputs/architecture_overview.md)** - System architecture and high-level design
2. **[calculation_flow.md](computer:///mnt/user-data/outputs/calculation_flow.md)** - Core calculation engine data flow
3. **[database_schema.md](computer:///mnt/user-data/outputs/database_schema.md)** - Complete database design with models
4. **[mvp_roadmap.md](computer:///mnt/user-data/outputs/mvp_roadmap.md)** - 6-week implementation plan
5. **[risk_analysis.md](computer:///mnt/user-data/outputs/risk_analysis.md)** - Risks, decisions, and mitigation strategies

---

## 🎯 Core Development Strategy

### The Big Picture

Your app's value proposition is **deterministic, transparent calculations**. This shapes everything:

```
┌─────────────────────────────────────────────────────────────┐
│                   CORE VALUE PROPOSITION                     │
│                                                              │
│  "Same inputs ALWAYS produce same outputs"                  │
│  "All formulas are visible and explainable"                 │
│  "Closed-loop feedback corrects for individual variation"   │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                  ARCHITECTURE IMPLICATIONS                   │
│                                                              │
│  1. Calculation engine is PURE PYTHON (no external deps)   │
│  2. Every calculation returns complete breakdown            │
│  3. Weekly adjustments use proven formulas, not ML          │
│  4. AI features are OPTIONAL enhancements (Phase 4)         │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 How to Start (Your First Day)

### Option A: Dive Straight Into Code (Recommended if you have development experience)

```bash
# 1. Set up your development environment
mkdir adaptive-fitness-calculator
cd adaptive-fitness-calculator
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install fastapi uvicorn sqlalchemy psycopg2-binary pydantic python-jose[cryptography] passlib[bcrypt] pytest

# 3. Create initial structure (see mvp_roadmap.md Day 1-2)
mkdir -p backend/app/{core,models,services,api,utils}
mkdir -p backend/tests/{unit,integration,fixtures}

# 4. Start with the calculation engine
# Create backend/app/core/types.py (see calculation_flow.md)
# Create backend/app/core/bmr.py
# Create backend/tests/unit/test_bmr.py

# 5. Run your first test
pytest backend/tests/unit/test_bmr.py -v
```

### Option B: Prototype & Validate First (Recommended if you're new to the domain)

Before writing production code, validate the calculations:

1. **Create a Jupyter Notebook or simple Python script**
   - Implement BMR, NEAT, EEE, TDEE calculations
   - Test with your own data or sample athlete profiles
   - Verify results match published formulas

2. **Build a simple calculator spreadsheet**
   - Input: age, weight, height, workouts
   - Output: Daily calorie target with breakdown
   - Share with potential users for feedback

3. **Prototype weekly adjustments**
   - Mock 4 weeks of weight data
   - Test adjustment algorithm
   - See if recommendations feel "right"

**Why this approach?**
- Validates formulas before committing to architecture
- Gets user feedback early
- Helps you understand the domain better
- Faster iteration than full production code

---

## 📊 Development Workflow (Bottom-Up)

```
Week 1: CALCULATION ENGINE
         ↓
    [Pure Python library]
    [100% unit tested]
    [Zero external dependencies]
         ↓
    Can be used in: notebooks, CLI tools, tests
    
         ↓
Week 2: DATA LAYER
         ↓
    [SQLAlchemy models]
    [Database migrations]
    [Relationships & constraints]
         ↓
    Foundation for all persistence
    
         ↓
Week 3: SERVICE LAYER
         ↓
    [UserService, WorkoutService, etc.]
    [Orchestrates calculations + database]
    [Business logic lives here]
         ↓
    Reusable across API, CLI, background jobs
    
         ↓
Week 4: API LAYER
         ↓
    [FastAPI endpoints]
    [Request/response validation]
    [Authentication]
         ↓
    Thin layer that just handles HTTP
    
         ↓
Week 5-6: FRONTEND (Optional for backend-first)
         ↓
    [React UI for testing]
    [Can be replaced with mobile app later]
```

**Why This Order?**
- Each layer can be tested independently
- No need to build UI to test business logic
- Easy to add alternative interfaces (CLI, mobile, webhooks)
- Clear separation of concerns

---

## 🧪 Testing Strategy (Critical!)

### Your Testing Pyramid

```
              /\
             /  \          E2E Tests (10%)
            /    \         - Complete user flows
           /──────\        - API integration tests
          /        \
         /  INTE-   \      Integration Tests (30%)
        /   GRATION  \     - Services + Database
       /──────────────\    - Multi-component workflows
      /                \
     /   UNIT TESTS     \  Unit Tests (60%)
    /     (LOTS!)       \ - Calculation engine
   /____________________\ - Pure functions
                          - Fast & deterministic
```

### Key Test Cases (Must Have)

**Calculation Accuracy:**
```python
def test_bmr_matches_published_data():
    """
    Test against known BMR values from research papers.
    Example: Male, 30y, 180cm, 80kg should be ~1780 kcal
    """
    profile = UserProfile(age=30, sex=Sex.MALE, height_cm=180, weight_kg=80)
    result = calculate_bmr(profile)
    assert abs(result.bmr_kcal - 1780) < 5  # Allow 5 kcal tolerance

def test_tdee_is_deterministic():
    """Same inputs must ALWAYS produce same outputs"""
    profile = UserProfile(...)
    workouts = [...]
    
    result1 = calculate_tdee(profile, workouts, Goal.MAINTENANCE)
    result2 = calculate_tdee(profile, workouts, Goal.MAINTENANCE)
    
    assert result1 == result2  # Exact match, not approximate

def test_weekly_adjustment_handles_edge_cases():
    """Test with missing weights, first week, extreme changes"""
    # Case 1: User only logged 3 days
    # Case 2: First week (no previous data)
    # Case 3: Weight jumped 5kg (water retention)
```

**Database Integrity:**
```python
def test_user_cannot_have_duplicate_weight_entries():
    """Unique constraint on (user_id, date)"""
    # Try to insert two weights for same day → should fail

def test_workout_deletion_cascades():
    """When user deleted, workouts also deleted"""
```

**API Security:**
```python
def test_unauthenticated_requests_rejected():
    """All /api/* endpoints require valid JWT"""

def test_user_cannot_access_other_users_data():
    """Authorization checks prevent data leakage"""
```

---

## 🎭 Key Architectural Decisions Explained

### 1. Why Separate Calculation Engine?

**Decision:** Core calculations are a standalone Python library

**Reasoning:**
- Can test calculations WITHOUT database, API, or web framework
- Could publish as separate package (`pip install adaptive-fitness-calc`)
- Easy to use in Jupyter notebooks for analysis
- Could power a CLI tool, mobile app backend, or batch processing
- Zero coupling to FastAPI or SQLAlchemy

**Example:**
```python
# This works without ANY database or API
from app.core.tdee import calculate_tdee
from app.core.types import UserProfile, Workout, Goal

profile = UserProfile(age=30, sex="male", height_cm=180, weight_kg=80)
workouts = [Workout(activity_type="running", met_value=10.0, duration_hours=1.5)]

result = calculate_tdee(profile, workouts, Goal.MODERATE_DEFICIT)
print(f"Daily target: {result['final_target_kcal']} kcal")
```

### 2. Why Template-Based Meal Planning for MVP?

**Decision:** Use simple meal templates instead of recipe database or AI

**Reasoning:**
- **Fast to implement**: 1-2 days vs 2-3 weeks
- **Zero external dependencies**: No API costs, no database of 10,000 recipes
- **Deterministic**: Same macros always produce same suggestions
- **Proven pattern**: Many successful apps started this way (MacroFactor, Carbon Diet Coach)
- **Easy to upgrade**: Can add recipe DB in Phase 2, AI in Phase 4

**What it looks like:**
```python
# app/services/meal_templates.py
MEAL_TEMPLATES = {
    "high_carb_pre_workout": {
        "description": "Oatmeal with banana, honey, and protein powder",
        "calories": 650,
        "protein_ratio": 0.25,
        "carb_ratio": 0.60,
        "fat_ratio": 0.15
    },
    "balanced_lunch": {
        "description": "Grilled chicken with rice and vegetables",
        "calories": 800,
        "protein_ratio": 0.35,
        "carb_ratio": 0.45,
        "fat_ratio": 0.20
    }
    # ... ~20-30 templates total
}
```

Users get:
- ✅ Correct macros (deterministic)
- ✅ Timing guidance ("eat this before workout")
- ✅ Descriptions they can follow or adapt
- ❌ BUT: Limited variety (acceptable for MVP)

### 3. Why JWT Instead of Sessions?

**Decision:** Use JWT tokens for authentication

**Reasoning:**
- **Stateless**: Server doesn't need to store sessions
- **Scalable**: Easy to add more API servers
- **Mobile-friendly**: Works for React, iOS, Android with same API
- **Industry standard**: Well-understood security model

**Tradeoff:**
- Token revocation is harder (mitigate with short expiry + refresh tokens)
- Slightly larger request size (token in every request)

**Implementation:**
```python
# Login returns JWT
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600  # 1 hour
}

# Client includes in subsequent requests
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### 4. Why PostgreSQL Instead of NoSQL?

**Decision:** Use relational database (PostgreSQL)

**Reasoning:**
- **Structured data**: Users, workouts, metrics have clear relationships
- **ACID guarantees**: Weight tracking requires consistency
- **Complex queries**: Weekly aggregations, moving averages
- **Proven at scale**: Can handle millions of users
- **SQLAlchemy ORM**: Python's best ORM is built for SQL databases

**When you'd use NoSQL:**
- Unstructured data (chat logs, user-generated content)
- Extremely high write volume (millions of events/second)
- Need horizontal scaling from day 1

Your app doesn't need these (yet).

---

## ⚠️ Common Pitfalls to Avoid

### Pitfall 1: Over-Engineering the MVP

**Don't do this:**
- ❌ Building 100-recipe database before testing if anyone uses the app
- ❌ Integrating 5 different wearable APIs before validating core calculations
- ❌ Creating microservices for 0 users
- ❌ Implementing real-time websockets for calendar updates

**Do this instead:**
- ✅ Build the simplest version that proves the concept
- ✅ Add 1 feature at a time based on user feedback
- ✅ Optimize for time-to-user-feedback, not perfection

### Pitfall 2: Ignoring Calculation Accuracy

**Don't do this:**
- ❌ "BMR formula looks right, ship it"
- ❌ Not testing with real data
- ❌ Assuming MET values are accurate

**Do this instead:**
- ✅ Test calculations against published research data
- ✅ Get 10-20 athletes to use it for a month
- ✅ Track predicted vs actual weight changes
- ✅ Weekly adjustments will correct for errors, but start as accurate as possible

### Pitfall 3: Forgetting the Closed-Loop

**Don't do this:**
- ❌ Calculate TDEE once at signup, never update
- ❌ Ignore weekly weight trends
- ❌ Let users drift off target without recommendations

**Do this instead:**
- ✅ Implement weekly adjustment algorithm (this is your killer feature!)
- ✅ Notify users when adjustment is needed
- ✅ Show them why (transparency builds trust)
- ✅ Track whether adjustments are accepted (metric for success)

### Pitfall 4: Security Afterthought

**Don't do this:**
- ❌ Store passwords in plain text
- ❌ Allow SQL injection
- ❌ No input validation
- ❌ Expose other users' data

**Do this instead:**
- ✅ Hash passwords with bcrypt (built into FastAPI)
- ✅ Use SQLAlchemy's parameterized queries (prevents SQL injection)
- ✅ Validate ALL inputs with Pydantic models
- ✅ Add authorization checks (user can only access their own data)

---

## 📈 Success Metrics (How You'll Know It's Working)

### Week 1-2 (Development)
- ✅ All unit tests pass
- ✅ BMR calculations match published data (within 2%)
- ✅ TDEE calculations are deterministic
- ✅ Database can handle 10,000 workouts without slowdown

### Week 3-4 (MVP Complete)
- ✅ You can onboard yourself as a user
- ✅ You can schedule a week of workouts
- ✅ You can see daily calorie targets
- ✅ You can log weights and see trends
- ✅ Weekly adjustment algorithm works correctly

### Week 5-6 (Beta Testing)
- ✅ 10-20 athletes using the app
- ✅ 70%+ daily weight logging rate
- ✅ 85%+ of users within 0.15 kg/week tolerance
- ✅ Collecting user feedback
- ✅ No critical bugs

### Month 2-3 (Post-Launch)
- ✅ 100+ active users
- ✅ 50%+ retention (users still active after 4 weeks)
- ✅ Average session: 5+ minutes
- ✅ Users scheduling 4+ workouts per week
- ✅ Net Promoter Score (NPS) >40

---

## 🛠️ Tools & Technologies

### Development Tools
```bash
# Python environment
pyenv          # Manage Python versions
poetry         # Dependency management (alternative to pip)
black          # Code formatting
flake8         # Linting
mypy           # Type checking
pytest         # Testing

# Database
PostgreSQL     # Production database
pgAdmin        # Database GUI
Alembic        # Migrations

# API Development
FastAPI        # Web framework
Uvicorn        # ASGI server
Swagger/ReDoc  # Auto-generated API docs

# Version Control
Git            # Source control
GitHub/GitLab  # Remote repository

# Optional but Helpful
Docker         # Containerization
Jupyter        # Prototyping calculations
Postman        # API testing
```

### Recommended VS Code Extensions
- Python (Microsoft)
- Pylance (Microsoft)
- SQLTools
- REST Client
- GitLens
- Error Lens

---

## 🎯 Your Next Steps

### This Week (Getting Started)

**Day 1: Setup & Validation**
- [ ] Read all documentation files (2-3 hours)
- [ ] Decide: prototype first or dive into code?
- [ ] Set up development environment
- [ ] Create project repository

**Day 2-3: Calculation Engine**
- [ ] Implement BMR calculation (both formulas)
- [ ] Write unit tests
- [ ] Implement NEAT calculation
- [ ] Implement EEE calculation

**Day 4-5: TDEE & Adjustments**
- [ ] Implement TDEE orchestration
- [ ] Implement weekly adjustment algorithm
- [ ] Write integration tests
- [ ] Test with sample data

**Day 6-7: Database Setup**
- [ ] Create SQLAlchemy models
- [ ] Set up Alembic migrations
- [ ] Create initial migration
- [ ] Test database operations

### Next Week (Service & API Layer)
- Continue with mvp_roadmap.md Week 2-3

---

## 💡 Final Tips

### 1. Start Small, Iterate Fast
Build the smallest thing that works, get feedback, improve.

### 2. Trust the Formulas
Use published, peer-reviewed metabolic equations. Don't try to be smarter than decades of research.

### 3. Transparency Builds Trust
Show your work. Let users see the breakdown. This is your competitive advantage.

### 4. Weekly Adjustments Are Your Secret Sauce
This closed-loop feedback is what makes your app adaptive. Don't skip this feature.

### 5. Test, Test, Test
Especially calculations. They're the foundation of everything.

### 6. Listen to Athletes
They know their bodies and training. Your app should enhance their knowledge, not replace it.

### 7. Keep AI Optional
Deterministic calculations are your core value. AI is an enhancement, not a replacement.

---

## 🆘 When You Need Help

### Stuck on Calculations?
- Re-read calculation_flow.md
- Check your math manually with a calculator
- Compare against online BMR/TDEE calculators
- Post in r/fitness or r/AdvancedFitness for validation

### Database Issues?
- Check database_schema.md
- Review SQLAlchemy documentation
- Use pgAdmin to inspect your database
- Check constraints and indexes

### Architecture Questions?
- Re-read architecture_overview.md
- Consider: "Is this the simplest thing that could work?"
- Ask: "Will this scale to 10,000 users?"
- Don't over-engineer

### Risk Assessment?
- Read risk_analysis.md
- Prioritize based on impact and likelihood
- Mitigate high-impact risks first
- Accept low-impact risks for MVP

---

## 📚 Additional Resources

### Metabolic Research
- Mifflin MD, St Jeor ST, et al. "A new predictive equation for resting energy expenditure in healthy individuals." Am J Clin Nutr. 1990.
- Katch-McArdle Formula research papers
- NIH Body Weight Planner (validate your calculations)

### FastAPI Documentation
- https://fastapi.tiangolo.com/
- Authentication tutorial
- Database integration

### SQLAlchemy
- https://docs.sqlalchemy.org/
- ORM tutorial
- Relationships and joins

### Testing
- pytest documentation
- Testing best practices
- TDD (Test-Driven Development)

---

## ✅ Pre-Flight Checklist

Before you write your first line of code, make sure you've:

- [ ] Read the entire PRD
- [ ] Reviewed all 5 documentation files
- [ ] Understood the core value proposition (deterministic calculations)
- [ ] Decided on your development approach (prototype vs dive in)
- [ ] Set up your development environment
- [ ] Have a clear picture of Week 1 tasks
- [ ] Know which decisions you need to make (see risk_analysis.md)
- [ ] Are excited to build this! 🚀

---

## 🎉 You're Ready!

You now have:
- ✅ Complete system architecture
- ✅ Detailed calculation engine design
- ✅ Full database schema
- ✅ 6-week implementation roadmap
- ✅ Risk analysis and mitigation strategies
- ✅ Clear next steps

**The foundation is solid. Time to build something amazing!**

Questions? Review the documentation files or adjust the plan based on your specific needs and constraints.

Good luck with your build! 💪

---

*Last updated: December 2025*
*Based on Adaptive Fitness Calculator PRD v1.0*
