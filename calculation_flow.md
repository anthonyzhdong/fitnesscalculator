# Core Calculation Engine - Data Flow

## Daily TDEE Calculation Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         INPUT DATA                                   │
├─────────────────────────────────────────────────────────────────────┤
│  User Profile:                                                       │
│    - age, sex, height, current_weight                               │
│    - body_fat_percentage (optional)                                 │
│    - neat_level (sedentary/lightly_active/etc)                      │
│                                                                      │
│  Daily Schedule:                                                     │
│    - workouts[] (activity_type, duration, start_time)               │
│                                                                      │
│  Goal Settings:                                                      │
│    - goal (surplus/maintenance/deficit)                             │
│    - target_rate (kg/week)                                          │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    STEP 1: BMR CALCULATION                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  IF body_fat_percentage IS PROVIDED:                                │
│    └─> Use Katch-McArdle Formula                                    │
│        BMR = 370 + (21.6 × lean_body_mass_kg)                       │
│                                                                      │
│  ELSE:                                                               │
│    └─> Use Mifflin-St Jeor Formula                                  │
│        Male:   BMR = (10×weight) + (6.25×height) - (5×age) + 5     │
│        Female: BMR = (10×weight) + (6.25×height) - (5×age) - 161   │
│                                                                      │
│  OUTPUT: bmr_calories (e.g., 1,650 kcal)                            │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  STEP 2: NEAT CALCULATION                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  neat_multipliers = {                                                │
│    'sedentary': 1.2,                                                 │
│    'lightly_active': 1.375,                                          │
│    'moderately_active': 1.55,                                        │
│    'very_active': 1.725                                              │
│  }                                                                   │
│                                                                      │
│  neat_calories = BMR × (multiplier - 1.0)                           │
│                                                                      │
│  Example: 1,650 × (1.375 - 1.0) = 619 kcal                          │
│                                                                      │
│  OUTPUT: neat_calories (e.g., 619 kcal)                             │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│              STEP 3: EXERCISE ENERGY EXPENDITURE                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  FOR EACH workout IN daily_schedule:                                │
│    eee = MET × weight_kg × duration_hours                           │
│                                                                      │
│  Example Daily Workouts:                                             │
│    - Morning Run: MET=10, 70kg, 1.5hrs = 1,050 kcal                │
│    - Evening Weights: MET=5, 70kg, 1hr = 350 kcal                  │
│                                                                      │
│  total_eee = sum(all workouts)                                      │
│                                                                      │
│  OUTPUT: total_eee_calories (e.g., 1,400 kcal)                      │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  STEP 4: TDEE CALCULATION                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  raw_tdee = BMR + NEAT + EEE                                        │
│                                                                      │
│  Example: 1,650 + 619 + 1,400 = 3,669 kcal                          │
│                                                                      │
│  OUTPUT: raw_tdee (e.g., 3,669 kcal)                                │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│             STEP 5: THERMIC EFFECT OF FOOD (TEF)                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  TEF accounts for ~10% of total intake                              │
│  We adjust TDEE upward to account for this:                         │
│                                                                      │
│  adjusted_tdee = raw_tdee / (1 - 0.10)                              │
│  adjusted_tdee = raw_tdee / 0.90                                    │
│                                                                      │
│  Example: 3,669 / 0.90 = 4,077 kcal                                 │
│                                                                      │
│  OUTPUT: adjusted_tdee (e.g., 4,077 kcal)                           │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│              STEP 6: GOAL-BASED ADJUSTMENT                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  goal_adjustments = {                                                │
│    'maintenance': 0,                                                 │
│    'moderate_surplus': +275,                                         │
│    'aggressive_surplus': +500,                                       │
│    'moderate_deficit': -275,                                         │
│    'aggressive_deficit': -625                                        │
│  }                                                                   │
│                                                                      │
│  final_target = adjusted_tdee + goal_adjustments[user.goal]        │
│                                                                      │
│  Example (moderate deficit): 4,077 - 275 = 3,802 kcal              │
│                                                                      │
│  OUTPUT: daily_calorie_target (e.g., 3,802 kcal)                    │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       CALCULATION SUMMARY                            │
├─────────────────────────────────────────────────────────────────────┤
│  Components:                                                         │
│    BMR:        1,650 kcal                                           │
│    NEAT:         619 kcal                                           │
│    EEE:        1,400 kcal                                           │
│    ─────────────────────                                            │
│    Raw TDEE:   3,669 kcal                                           │
│    TEF Adj:    +  408 kcal (11% increase)                           │
│    ─────────────────────                                            │
│    Adj TDEE:   4,077 kcal                                           │
│    Goal Adj:   -  275 kcal (moderate deficit)                       │
│    ═════════════════════                                            │
│    FINAL:      3,802 kcal/day                                       │
└─────────────────────────────────────────────────────────────────────┘
```

## Weekly Adjustment Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                   WEEKLY ADJUSTMENT ALGORITHM                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  INPUTS:                                                             │
│    - Daily weights from past 7 days (current week)                  │
│    - Daily weights from previous 7 days (last week)                 │
│    - User's target_rate (e.g., -0.25 kg/week)                       │
│                                                                      │
│  STEP 1: Calculate 7-day moving averages                            │
│    current_week_avg = mean(weights[day 1-7])                        │
│    previous_week_avg = mean(weights[day -7 to 0])                   │
│                                                                      │
│  STEP 2: Calculate actual change                                    │
│    actual_change = current_week_avg - previous_week_avg             │
│                                                                      │
│  STEP 3: Calculate deviation from target                            │
│    deviation = actual_change - target_rate                          │
│                                                                      │
│  STEP 4: Determine if adjustment needed                             │
│    IF abs(deviation) <= 0.15:                                       │
│      ├─> No adjustment needed (within tolerance)                    │
│      └─> RETURN: adjustment = 0 kcal                                │
│                                                                      │
│    ELSE:                                                             │
│      └─> Calculate adjustment                                       │
│                                                                      │
│  STEP 5: Calculate calorie adjustment                               │
│    calorie_adjustment = (deviation × 7700 kcal/kg) / 7 days        │
│                                                                      │
│  Example Scenario:                                                   │
│    Target: -0.25 kg/week (moderate deficit)                         │
│    Actual: -0.10 kg/week (losing slower than target)               │
│    Deviation: -0.10 - (-0.25) = +0.15 kg                            │
│    Adjustment: (0.15 × 7700) / 7 = +165 kcal/day                   │
│    Action: REDUCE intake by 165 kcal/day                            │
│                                                                      │
│  OUTPUT:                                                             │
│    - adjustment_kcal (signed integer)                               │
│    - adjustment_reason (string explanation)                         │
│    - new_target (current_target + adjustment)                       │
└─────────────────────────────────────────────────────────────────────┘
```

## Meal Planning Flow (Simplified for MVP)

```
┌─────────────────────────────────────────────────────────────────────┐
│                      MEAL PLANNING ENGINE                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  INPUTS:                                                             │
│    - daily_calorie_target (from TDEE calculation)                   │
│    - user_weight (for protein calculation)                          │
│    - scheduled_workouts[] (for nutrient timing)                     │
│    - user preferences (meal_count, dietary_restrictions)            │
│                                                                      │
│  STEP 1: Calculate macronutrient targets                            │
│    protein_g = user_weight_kg × 1.8  (1.6-2.2 range)               │
│    protein_kcal = protein_g × 4                                     │
│                                                                      │
│    fat_kcal = daily_target × 0.25  (20-35% range)                  │
│    fat_g = fat_kcal / 9                                             │
│                                                                      │
│    carb_kcal = daily_target - protein_kcal - fat_kcal              │
│    carb_g = carb_kcal / 4                                           │
│                                                                      │
│  STEP 2: Identify workout timing windows                            │
│    FOR EACH workout:                                                 │
│      - pre_workout_window = workout.start_time - 2.5 hours         │
│      - post_workout_window = workout.end_time + 2 hours            │
│                                                                      │
│  STEP 3: Distribute meals across day                                │
│    IF rest_day:                                                      │
│      └─> 3-4 evenly spaced meals                                    │
│          Higher fat %, moderate carbs                               │
│                                                                      │
│    IF training_day:                                                  │
│      └─> Schedule meals around workout windows                      │
│          Pre-workout: Higher carbs                                  │
│          Post-workout: Balanced carbs + protein                     │
│                                                                      │
│  STEP 4: Generate meal templates                                    │
│    meal_templates = {                                                │
│      'pre_workout': { 'carb_ratio': 0.5, 'protein': 0.3, ... },    │
│      'post_workout': { 'carb_ratio': 0.4, 'protein': 0.35, ... },  │
│      'regular_meal': { 'carb_ratio': 0.35, 'protein': 0.3, ... }   │
│    }                                                                 │
│                                                                      │
│  STEP 5: Assign template descriptions (MVP - simple)                │
│    Example meal suggestions:                                         │
│      - "Oatmeal with protein powder, banana, peanut butter"         │
│      - "Chicken breast with rice and vegetables"                    │
│      - "Salmon with sweet potato and mixed greens"                  │
│                                                                      │
│  OUTPUT:                                                             │
│    meal_plan = [                                                     │
│      {                                                               │
│        time: "07:00",                                                │
│        type: "pre_workout",                                          │
│        description: "Oatmeal with protein...",                      │
│        calories: 650,                                                │
│        protein_g: 35, carbs_g: 85, fat_g: 15                        │
│      },                                                              │
│      ...                                                             │
│    ]                                                                 │
└─────────────────────────────────────────────────────────────────────┘
```

## Key Design Principles

1. **Pure Functions**: Each calculation step is a pure function with no side effects
2. **Transparent**: Every intermediate value is returned and logged
3. **Testable**: Each step can be unit tested independently
4. **Composable**: Calculations build on each other in a clear pipeline
5. **Deterministic**: Same inputs ALWAYS produce same outputs
