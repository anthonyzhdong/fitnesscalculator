# Complete Request Flow Examples

## Example 1: User Adds a Workout and Gets Updated TDEE

```
┌──────────────────────────────────────────────────────────────────────┐
│                         USER ACTION                                   │
│  "I want to add my morning run and see my calorie target"           │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      FRONTEND (React)                                 │
│                                                                       │
│  Component: WorkoutForm                                               │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ POST /api/workouts                                              │ │
│  │ Headers: { Authorization: "Bearer <JWT>" }                     │ │
│  │ Body: {                                                         │ │
│  │   "date": "2025-12-05",                                        │ │
│  │   "start_time": "06:00",                                       │ │
│  │   "duration_min": 90,                                          │ │
│  │   "title": "Long Run",                                         │ │
│  │   "activity_type": "running_moderate"                          │ │
│  │ }                                                               │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 │ HTTP POST
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      API LAYER (FastAPI)                              │
│                                                                       │
│  Endpoint: POST /api/workouts                                         │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ 1. JWT Middleware validates token                              │ │
│  │    → Extract user_id from token                                │ │
│  │                                                                 │ │
│  │ 2. Pydantic validation                                          │ │
│  │    → Validate request body schema                              │ │
│  │    → Convert types (string → date, etc)                        │ │
│  │                                                                 │ │
│  │ 3. Call WorkoutService.create_workout()                        │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                   SERVICE LAYER (Business Logic)                      │
│                                                                       │
│  WorkoutService.create_workout()                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Step 1: Get MET value for activity_type                        │ │
│  │   activity_type_repo.get_by_name("running_moderate")           │ │
│  │   → Returns: MET = 10.0                                        │ │
│  │                                                                 │ │
│  │ Step 2: Calculate estimated calories                           │ │
│  │   User weight: 70 kg                                           │ │
│  │   EEE = 10.0 × 70 × 1.5 hrs = 1,050 kcal                      │ │
│  │                                                                 │ │
│  │ Step 3: Create Workout record                                  │ │
│  │   workout = Workout(                                            │ │
│  │     user_id=user_id,                                           │ │
│  │     date="2025-12-05",                                         │ │
│  │     start_time="06:00",                                        │ │
│  │     duration_min=90,                                           │ │
│  │     title="Long Run",                                          │ │
│  │     activity_type="running_moderate",                          │ │
│  │     estimated_kcal=1050                                        │ │
│  │   )                                                             │ │
│  │                                                                 │ │
│  │ Step 4: Save to database                                       │ │
│  │   db.add(workout)                                              │ │
│  │   db.commit()                                                  │ │
│  │                                                                 │ │
│  │ Step 5: Trigger TDEE recalculation                             │ │
│  │   calculation_service.calculate_daily_target(                  │ │
│  │     user_id, date="2025-12-05"                                │ │
│  │   )                                                             │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│              CALCULATION SERVICE (Orchestration)                      │
│                                                                       │
│  calculate_daily_target(user_id, date)                                │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Step 1: Get user profile                                       │ │
│  │   user_service.get_user_profile(user_id)                       │ │
│  │   → Returns: UserProfile(                                      │ │
│  │       age=30, sex=MALE, height_cm=180,                        │ │
│  │       weight_kg=70, neat_level=LIGHTLY_ACTIVE                 │ │
│  │     )                                                           │ │
│  │                                                                 │ │
│  │ Step 2: Get workouts for this date                            │ │
│  │   workout_service.get_workouts_for_date(user_id, "2025-12-05")│ │
│  │   → Returns: [Workout(activity_type="running_moderate", ...)] │ │
│  │                                                                 │ │
│  │ Step 3: Convert to calculation engine format                  │ │
│  │   workouts = [                                                  │ │
│  │     Workout(                                                    │ │
│  │       activity_type="running_moderate",                        │ │
│  │       met_value=10.0,                                          │ │
│  │       duration_hours=1.5                                       │ │
│  │     )                                                           │ │
│  │   ]                                                             │ │
│  │                                                                 │ │
│  │ Step 4: Call core calculation engine                          │ │
│  │   [Passes control to CALCULATION ENGINE layer]                │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│            CALCULATION ENGINE (Pure Python, No Dependencies)          │
│                                                                       │
│  calculate_tdee(profile, workouts, goal)                              │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Step 1: Calculate BMR                                          │ │
│  │   bmr.calculate_bmr(profile)                                   │ │
│  │   → Male: (10×70) + (6.25×180) - (5×30) + 5                  │ │
│  │   → BMR = 1,660 kcal                                          │ │
│  │                                                                 │ │
│  │ Step 2: Calculate NEAT                                         │ │
│  │   neat.calculate_neat_calories(1660, LIGHTLY_ACTIVE)          │ │
│  │   → 1,660 × (1.375 - 1.0) = 622 kcal                         │ │
│  │                                                                 │ │
│  │ Step 3: Calculate EEE                                          │ │
│  │   eee.calculate_exercise_calories(workouts, 70)                │ │
│  │   → 10.0 × 70 × 1.5 = 1,050 kcal                             │ │
│  │                                                                 │ │
│  │ Step 4: Raw TDEE                                               │ │
│  │   raw_tdee = 1,660 + 622 + 1,050 = 3,332 kcal                │ │
│  │                                                                 │ │
│  │ Step 5: Adjust for TEF (10%)                                  │ │
│  │   adjusted_tdee = 3,332 / 0.90 = 3,702 kcal                  │ │
│  │                                                                 │ │
│  │ Step 6: Apply goal adjustment                                 │ │
│  │   User goal: MODERATE_DEFICIT (-275 kcal)                    │ │
│  │   final_target = 3,702 - 275 = 3,427 kcal                    │ │
│  │                                                                 │ │
│  │ Step 7: Return complete breakdown                             │ │
│  │   return {                                                      │ │
│  │     "bmr_kcal": 1660,                                          │ │
│  │     "neat_kcal": 622,                                          │ │
│  │     "eee_kcal": 1050,                                          │ │
│  │     "raw_tdee": 3332,                                          │ │
│  │     "adjusted_tdee": 3702,                                     │ │
│  │     "goal_adjustment": -275,                                   │ │
│  │     "final_target_kcal": 3427,                                │ │
│  │     "breakdown": {...}                                          │ │
│  │   }                                                             │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │ Result flows back up
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│              CALCULATION SERVICE (Resume)                             │
│                                                                       │
│  Step 5: Save calculated target to daily_metrics                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ daily_metric = DailyMetric(                                    │ │
│  │   user_id=user_id,                                             │ │
│  │   date="2025-12-05",                                           │ │
│  │   caloric_target=3427                                          │ │
│  │ )                                                               │ │
│  │ db.merge(daily_metric)  # Update if exists, insert if new     │ │
│  │ db.commit()                                                     │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                   SERVICE LAYER (Resume)                              │
│                                                                       │
│  Step 6: Return workout + calculated target                           │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ return {                                                        │ │
│  │   "workout": workout.to_dict(),                                │ │
│  │   "daily_target": tdee_result                                  │ │
│  │ }                                                               │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      API LAYER (Resume)                               │
│                                                                       │
│  Endpoint returns HTTP 201 Created                                    │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Response: {                                                     │ │
│  │   "workout": {                                                  │ │
│  │     "id": "uuid-123",                                          │ │
│  │     "date": "2025-12-05",                                      │ │
│  │     "start_time": "06:00",                                     │ │
│  │     "title": "Long Run",                                       │ │
│  │     "duration_min": 90,                                        │ │
│  │     "estimated_kcal": 1050                                     │ │
│  │   },                                                            │ │
│  │   "daily_target": {                                             │ │
│  │     "final_target_kcal": 3427,                                │ │
│  │     "breakdown": {                                              │ │
│  │       "bmr": 1660,                                             │ │
│  │       "neat": 622,                                             │ │
│  │       "exercise": 1050,                                        │ │
│  │       "goal_adjustment": -275                                  │ │
│  │     }                                                           │ │
│  │   }                                                             │ │
│  │ }                                                               │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      FRONTEND (React)                                 │
│                                                                       │
│  Component: WorkoutForm                                               │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ 1. Parse response                                               │ │
│  │ 2. Update local state:                                          │ │
│  │    - Add workout to calendar                                    │ │
│  │    - Update daily calorie target display                       │ │
│  │ 3. Show success notification:                                   │ │
│  │    "Workout added! Your target is now 3,427 kcal"            │ │
│  │ 4. Refresh calendar view                                        │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         USER SEES                                     │
│                                                                       │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ ✓ Workout added successfully!                                  │ │
│  │                                                                 │ │
│  │ Today's Target: 3,427 calories                                │ │
│  │                                                                 │ │
│  │ Breakdown:                                                      │ │
│  │   Base Metabolism (BMR):    1,660 kcal                        │ │
│  │   Daily Activity (NEAT):      622 kcal                        │ │
│  │   Exercise (Long Run):      1,050 kcal                        │ │
│  │   ─────────────────────────────────                            │ │
│  │   Subtotal:                 3,332 kcal                        │ │
│  │   Digestion Adjustment:      +370 kcal                        │ │
│  │   Goal (Moderate Deficit):   -275 kcal                        │ │
│  │   ═════════════════════════════════                            │ │
│  │   TOTAL TARGET:             3,427 kcal                        │ │
│  └────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
```

## Key Observations

### 1. **Separation of Concerns**
- API layer: HTTP handling only
- Service layer: Business logic orchestration
- Calculation engine: Pure math, zero dependencies
- Database layer: Data persistence

### 2. **Data Flow Is Unidirectional**
Request → API → Service → Calculation → Service → API → Response

No shortcuts, no jumping layers.

### 3. **Transparency at Every Step**
- API logs request/response
- Service logs business operations
- Calculation engine returns complete breakdown
- User sees the math

### 4. **Testability**
Each layer can be tested independently:
- Calculation engine: Unit tests with known inputs
- Service layer: Mock database, test business logic
- API layer: Integration tests with test database

---

## Example 2: Weekly Adjustment Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                   SYSTEM: Sunday Night (Automated)                    │
│  "Check if users need weekly calorie adjustments"                    │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│              BACKGROUND JOB (Celery/APScheduler)                      │
│                                                                       │
│  weekly_adjustment_job()                                              │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ FOR EACH active_user:                                           │ │
│  │   adjustment_service.analyze_and_notify(user_id, this_week)    │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                   ADJUSTMENT SERVICE                                  │
│                                                                       │
│  analyze_and_notify(user_id, week_end_date)                           │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Step 1: Get weight data                                        │ │
│  │   current_week = get_weights(user_id, past 7 days)             │ │
│  │   previous_week = get_weights(user_id, days 8-14)              │ │
│  │                                                                 │ │
│  │ Step 2: Check data completeness                                │ │
│  │   IF missing >2 days in either week:                           │ │
│  │     → Skip analysis, notify user to log weights                │ │
│  │     → RETURN                                                    │ │
│  │                                                                 │ │
│  │ Step 3: Call calculation engine                                │ │
│  │   analysis = adjustment.calculate_weekly_adjustment(            │ │
│  │     current_week_weights=[75.0, 74.9, 75.1, ...],             │ │
│  │     previous_week_weights=[75.5, 75.4, 75.6, ...],            │ │
│  │     target_rate=-0.5  # User wants to lose 0.5 kg/week        │ │
│  │   )                                                             │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│            CALCULATION ENGINE (Weekly Adjustment)                     │
│                                                                       │
│  calculate_weekly_adjustment(...)                                     │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Calculation:                                                    │ │
│  │   prev_avg = mean([75.5, 75.4, ...]) = 75.46 kg              │ │
│  │   curr_avg = mean([75.0, 74.9, ...]) = 75.04 kg              │ │
│  │   actual_change = 75.04 - 75.46 = -0.42 kg                   │ │
│  │   target_change = -0.5 kg                                      │ │
│  │   deviation = -0.42 - (-0.5) = +0.08 kg                       │ │
│  │                                                                 │ │
│  │ Decision:                                                       │ │
│  │   abs(0.08) < 0.15 tolerance → NO ADJUSTMENT NEEDED           │ │
│  │                                                                 │ │
│  │ Return:                                                         │ │
│  │   WeeklyAnalysis(                                              │ │
│  │     previous_week_avg=75.46,                                   │ │
│  │     current_week_avg=75.04,                                    │ │
│  │     actual_change_kg=-0.42,                                    │ │
│  │     target_change_kg=-0.5,                                     │ │
│  │     deviation_kg=0.08,                                         │ │
│  │     adjustment_kcal=0,                                         │ │
│  │     needs_adjustment=False,                                    │ │
│  │     reason="Within tolerance, great progress!"                 │ │
│  │   )                                                             │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                   ADJUSTMENT SERVICE (Resume)                         │
│                                                                       │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ Step 4: Save analysis to database                              │ │
│  │   weekly_adj = WeeklyAdjustment(                               │ │
│  │     user_id=user_id,                                           │ │
│  │     week_start="2025-11-28",                                   │ │
│  │     week_end="2025-12-04",                                     │ │
│  │     previous_avg=75.46,                                        │ │
│  │     current_avg=75.04,                                         │ │
│  │     deviation=0.08,                                            │ │
│  │     adjustment=0,                                              │ │
│  │     applied=None  # User hasn't seen it yet                   │ │
│  │   )                                                             │ │
│  │   db.add(weekly_adj)                                           │ │
│  │   db.commit()                                                   │ │
│  │                                                                 │ │
│  │ Step 5: Notify user                                            │ │
│  │   notification_service.send(                                    │ │
│  │     user_id=user_id,                                           │ │
│  │     type="weekly_summary",                                     │ │
│  │     title="Weekly Progress Update",                            │ │
│  │     message="You lost 0.42 kg this week! On track!"          │ │
│  │   )                                                             │ │
│  └────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                 USER OPENS APP (Monday Morning)                       │
│                                                                       │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │ 🎉 Weekly Progress Update                                      │ │
│  │                                                                 │ │
│  │ Last week (Nov 28 - Dec 4):                                   │ │
│  │                                                                 │ │
│  │ Previous average: 75.46 kg                                     │ │
│  │ Current average:  75.04 kg                                     │ │
│  │ Change:           -0.42 kg ✓                                  │ │
│  │                                                                 │ │
│  │ Target:           -0.50 kg/week                                │ │
│  │ Deviation:        +0.08 kg (within tolerance)                 │ │
│  │                                                                 │ │
│  │ ✓ Great progress! No calorie adjustment needed.               │ │
│  │   Continue with current target.                                │ │
│  │                                                                 │ │
│  │ [View Details] [Got It]                                        │ │
│  └────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Performance Considerations

### Response Time Breakdown

**Target: <200ms total**

```
User Request → API Gateway:           5-10ms
API → Auth Validation:               10-20ms
API → Service Layer:                  5-10ms
Service → Database Query:            20-50ms
Service → Calculation Engine:        30-60ms
  ├─ BMR Calculation:                  5ms
  ├─ NEAT Calculation:                 3ms
  ├─ EEE Calculation:                 10ms
  ├─ TDEE Calculation:                 8ms
  └─ Breakdown Formatting:             4ms
Service → Database Update:           20-40ms
Service → API:                        5-10ms
API → JSON Serialization:            10-20ms
API → User:                          10-20ms
──────────────────────────────────────────
TOTAL:                              130-240ms
```

### Optimization Strategies

**If response time >200ms:**

1. **Add Caching (Redis)**
   ```python
   @cache(key="tdee:{user_id}:{date}", ttl=3600)
   def calculate_daily_target(user_id, date):
       ...
   ```

2. **Database Query Optimization**
   - Add compound indexes
   - Use connection pooling
   - Avoid N+1 queries

3. **Async Processing**
   - Calculate meal plans asynchronously
   - Send notifications via background queue

4. **Database Read Replicas**
   - Write to primary
   - Read from replicas

---

## Error Handling Flow

```
User Request
    ↓
API Layer
    ↓ [Validation Error?]
    ├─ YES → Return 400 Bad Request
    │         {"error": "Invalid date format"}
    │
    ↓ [Auth Error?]
    ├─ YES → Return 401 Unauthorized
    │         {"error": "Invalid or expired token"}
    │
Service Layer
    ↓ [Business Logic Error?]
    ├─ YES → Return 422 Unprocessable Entity
    │         {"error": "Cannot calculate TDEE: no workouts scheduled"}
    │
Calculation Engine
    ↓ [Math Error?]
    ├─ YES → Return 500 Internal Server Error
    │         {"error": "Calculation failed", "details": "..."}
    │         [Log to monitoring system]
    │
Database
    ↓ [Database Error?]
    ├─ YES → Return 503 Service Unavailable
    │         {"error": "Database temporarily unavailable"}
    │         [Alert dev team]
    │
Success
    ↓
Return 200 OK with data
```

---

This completes the comprehensive technical documentation for the Adaptive Fitness Calculator project. You now have everything you need to start building!
