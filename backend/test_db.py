"""
Test database setup - creates tables and adds sample data.
"""
from datetime import date, time
from app.database.config import init_db, SessionLocal
from app.models import User, Workout, DailyMetric, SexEnum, ActivityLevelEnum, GoalEnum

# Initialize database (creates tables)
print("Creating database tables...")
init_db()

# Create a session
db = SessionLocal()

try:
    # Create a test user
    print("\n📝 Creating test user...")
    user = User(
        email="john@example.com",
        age=30,
        sex=SexEnum.MALE,
        height_cm=180,
        current_weight=75.0,
        activity_level=ActivityLevelEnum.LIGHTLY_ACTIVE,
        goal=GoalEnum.MAINTAIN,
        target_rate=0.0
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"✅ Created user: {user}")
    
    # Create a test workout
    print("\n🏃 Creating test workout...")
    workout = Workout(
        user_id=user.id,
        date=date.today(),
        start_time=time(6, 30),
        duration_minutes=30,
        title="Morning Run",
        activity_type="Running",
        intensity="moderate",
        estimated_calories=250.0,
        notes="Felt great!"
    )
    db.add(workout)
    db.commit()
    db.refresh(workout)
    print(f"✅ Created workout: {workout}")
    
    # Create a test daily metric
    print("\n📊 Creating test daily metric...")
    metric = DailyMetric(
        user_id=user.id,
        date=date.today(),
        weight_kg=75.0,
        caloric_target=2500,
        actual_calories_consumed=2450,
        notes="On track"
    )
    db.add(metric)
    db.commit()
    db.refresh(metric)
    print(f"✅ Created metric: {metric}")
    
    # Query and display
    print("\n" + "="*50)
    print("DATABASE CONTENTS")
    print("="*50)
    
    users = db.query(User).all()
    print(f"\n👥 Users ({len(users)}):")
    for u in users:
        print(f"  - {u}")
    
    workouts = db.query(Workout).all()
    print(f"\n🏃 Workouts ({len(workouts)}):")
    for w in workouts:
        print(f"  - {w}")
    
    metrics = db.query(DailyMetric).all()
    print(f"\n📊 Daily Metrics ({len(metrics)}):")
    for m in metrics:
        print(f"  - {m}")
    
    print("\n✅ Database test successful!")

except Exception as e:
    print(f"\n❌ Error: {e}")
    db.rollback()
finally:
    db.close()