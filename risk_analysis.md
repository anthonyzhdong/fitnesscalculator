# Risk Analysis & Decision Points

## Critical Decisions You'll Need to Make

### 1. **Authentication Strategy**

**Options:**

**A) Simple JWT (Recommended for MVP)**
- Pros: Fast to implement, stateless, works for web & mobile
- Cons: Token revocation is harder, need refresh token strategy
- Timeline: 2-3 days

**B) OAuth 2.0 / Social Login**
- Pros: Better UX (sign in with Google), no password management
- Cons: More complex, external dependencies
- Timeline: 4-5 days

**C) Session-Based**
- Pros: Easy to revoke, familiar pattern
- Cons: Requires Redis/similar for scale, doesn't work well for mobile
- Timeline: 2-3 days

**Recommendation:** Start with **Simple JWT** for MVP. Add OAuth in Phase 2.

---

### 2. **Food Database Strategy**

**Options:**

**A) Template-Based (Recommended for MVP)**
```python
MEAL_TEMPLATES = {
    "high_protein_breakfast": {
        "description": "Oatmeal with protein powder, banana, peanut butter",
        "calories": 650,
        "protein_ratio": 0.30,
        "carb_ratio": 0.50,
        "fat_ratio": 0.20
    }
}
```
- Pros: Zero external dependencies, fast, deterministic
- Cons: Limited variety, no user customization
- Timeline: 1-2 days
- Cost: $0

**B) Curated Recipe Database (Internal)**
- Build small database of ~100 recipes
- Pros: More control, better quality
- Cons: Manual work to create, maintain
- Timeline: 1-2 weeks
- Cost: Development time

**C) External API (USDA FoodData Central, Nutritionix)**
- Pros: Huge database, professional data
- Cons: API limits, costs, external dependency, complexity
- Timeline: 3-4 days integration
- Cost: $0-$500/month depending on volume

**D) Hybrid Approach**
- Template-based for MVP
- Add recipe database in Phase 2
- Add API integration in Phase 3

**Recommendation:** **Template-based for MVP**, then build internal recipe DB in Phase 2. Avoid external APIs until you have paying users to justify the cost.

---

### 3. **Meal Planning Complexity**

**Decision: How "smart" should meal planning be in MVP?**

**Option A: Simple Distribution (Recommended)**
```
Daily calories: 3000
Training day:
  - Breakfast (pre-workout): 700 kcal (higher carb)
  - Lunch: 800 kcal
  - Dinner: 900 kcal
  - Snacks: 600 kcal (distributed)
```
- Just distribute calories across meals
- Add "pre-workout" and "post-workout" labels
- Timeline: 2-3 days

**Option B: Sophisticated Timing**
- Calculate exact timing windows based on workout schedule
- Adjust macros per meal based on proximity to training
- Intra-workout nutrition for long sessions
- Timeline: 5-7 days

**Recommendation:** Start with **Option A**. Athletes understand "eat more before training" - they don't need minute-by-minute precision in MVP.

---

### 4. **Weight Tracking Compliance Strategy**

**Problem:** Users forget to log weight → weekly adjustments fail

**Solutions:**

**A) Reminders Only**
- Email/push notification each morning
- Pros: Non-invasive
- Cons: Easy to ignore
- Timeline: 1 day

**B) Progressive Gamification**
- Streak tracking: "7 days logged!"
- Visual progress: unlock badges
- Pros: Increases engagement
- Cons: Can feel gimmicky
- Timeline: 3-4 days

**C) Smart Interpolation**
- If user misses days, interpolate missing values
- Show "estimated" vs "actual" weights
- Pros: System still works with gaps
- Cons: Less accurate adjustments
- Timeline: 2 days

**D) Wearable Integration (Future)**
- Auto-import from smart scales
- Pros: Zero friction
- Cons: Not everyone has one, integration complexity
- Timeline: 1-2 weeks per device

**Recommendation:** Combine **A + C** for MVP. Add **B** in Phase 2 if needed. **D** is Phase 3+.

---

### 5. **TDEE Calculation Frequency**

**Question: When do we recalculate TDEE?**

**Options:**

**A) On-Demand Only**
- User clicks "Calculate" button
- Pros: Simple, predictable
- Cons: Users might forget, data can get stale

**B) Daily Auto-Calculate**
- Recalculate every day at midnight
- Pros: Always up to date
- Cons: Unnecessary calculations if user doesn't log in

**C) Event-Driven**
- Recalculate when:
  - Workout added/removed
  - Weight updated
  - Profile changed
- Pros: Efficient, always correct
- Cons: More complex logic

**D) Hybrid: Cache + Invalidation**
- Cache today's calculation
- Invalidate cache when relevant data changes
- Pros: Fast, efficient, accurate
- Cons: Cache management complexity

**Recommendation:** **Option C (Event-Driven)** for production. **Option A** is fine for MVP if timeline is tight.

---

## Technical Risks & Mitigation

### Risk 1: Calculation Accuracy

**Risk:** BMR/TDEE calculations don't match real-world results

**Impact:** HIGH - This is the core value proposition

**Mitigation:**
1. ✅ **Validation Dataset**: Test against published research data
   - Source: NIH metabolic chamber studies
   - Compare calculated BMR vs measured BMR for 100+ subjects
   
2. ✅ **Beta Testing**: Get 10-20 athletes to use for 4 weeks
   - Track predicted vs actual weight changes
   - Adjust if >30% of users are outside tolerance
   
3. ✅ **Formula Transparency**: Show all intermediate values
   - Users can verify calculations manually
   - Build trust even if results aren't perfect
   
4. ✅ **Weekly Adjustments**: Closed-loop feedback corrects errors
   - Even if initial TDEE is off by 200 kcal, adjustments fix it

**Monitoring:**
```python
# Track this metric weekly
accuracy_rate = users_within_tolerance / total_active_users
# Target: >85% within 0.15 kg/week
```

---

### Risk 2: Database Performance at Scale

**Risk:** Queries slow down with thousands of users

**Impact:** MEDIUM - Affects user experience

**Scenarios:**
- User has 2 years of daily weights (730 records)
- Calculating weekly trends requires multiple aggregations
- Calendar view loads 4 weeks of workouts

**Mitigation:**
1. ✅ **Proper Indexing** (see database_schema.md)
   ```sql
   CREATE INDEX idx_daily_metrics_recent 
   ON daily_metrics(user_id, date DESC) 
   WHERE date >= CURRENT_DATE - INTERVAL '90 days';
   ```

2. ✅ **Query Optimization**
   - Use window functions for moving averages
   - Avoid N+1 queries (use joins)
   - Paginate historical data

3. ✅ **Caching Strategy**
   ```python
   # Cache today's TDEE calculation
   @cache(ttl=3600)  # 1 hour
   def get_daily_target(user_id, date):
       ...
   ```

4. ✅ **Materialized Views** (if needed)
   - Pre-calculate weekly summaries
   - Refresh nightly

**Load Testing:**
```bash
# Test with 10,000 users, 500 concurrent requests
locust -f tests/load/locustfile.py --users 500 --spawn-rate 10
```

---

### Risk 3: User Adoption of Weekly Adjustments

**Risk:** Users don't trust or accept weekly adjustment recommendations

**Impact:** MEDIUM - Feature doesn't get used

**Why This Happens:**
- Adjustment feels arbitrary ("why -165 kcal?")
- Users want to stick to their original plan
- Psychological attachment to calorie numbers

**Mitigation:**
1. ✅ **Explain the Math**
   ```
   Target: Lose 0.5 kg/week (-3,850 kcal/week)
   Actual: Lost 0.3 kg (-2,310 kcal/week)
   Gap: 1,540 kcal/week ÷ 7 days = -220 kcal/day
   
   Recommendation: Reduce daily intake by 220 kcal
   ```

2. ✅ **Show Visual Trend**
   - Graph showing actual vs target weight trajectory
   - "At current rate, you'll reach goal in X weeks (vs Y weeks planned)"

3. ✅ **Make it Optional**
   - Users can reject adjustment
   - Show "Auto-adjust: ON/OFF" toggle
   - Some users prefer manual control

4. ✅ **Gradual Adjustments**
   - Cap adjustments at ±250 kcal/week
   - Prevents extreme swings
   - Feels more manageable

---

### Risk 4: MET Values Are Inaccurate

**Risk:** Exercise calorie estimates are off by 30-50%

**Impact:** HIGH - Affects daily targets

**Reality Check:**
- MET values are population averages
- Individual variation is HUGE
- Fitness level affects efficiency
- Heart rate would be more accurate (but requires wearables)

**Mitigation:**
1. ✅ **Use Conservative Estimates**
   ```python
   # Apply 0.9x multiplier to MET-based calculations
   estimated_calories = MET * weight_kg * duration_hours * 0.9
   ```

2. ✅ **User Override**
   - Allow manual calorie entry
   - "This workout felt harder/easier than usual"
   - Learn user-specific adjustments over time

3. ✅ **Weekly Adjustments Save You**
   - Even if EEE is wrong, closed-loop feedback corrects
   - Example: MET says 600 kcal, reality is 400 kcal
   - Weekly analysis sees slower-than-expected weight loss
   - System adjusts targets downward

4. ✅ **Future: Wearable Integration**
   - Import actual calorie burn from Garmin, Apple Watch
   - Much more accurate than MET values

**Monitor:**
```python
# Track how often users manually override
override_rate = manual_entries / total_workouts
# If >40%, MET values may be consistently wrong
```

---

### Risk 5: Complex Workout Schedules

**Risk:** Athletes with 2-3 sessions per day break the UI

**Impact:** LOW - Small user segment, but high-value users

**Examples:**
- 6 AM: Swimming (60 min)
- 12 PM: Strength training (45 min)
- 6 PM: Running (90 min)

**Mitigation:**
1. ✅ **Support Multiple Workouts Per Day**
   - Database already supports this (no unique constraint on date)
   - Calendar UI shows all workouts chronologically

2. ✅ **Smart Meal Timing**
   ```python
   # If multiple workouts, prioritize the longest/most intense
   primary_workout = max(workouts, key=lambda w: w.estimated_kcal)
   # Schedule main meal after primary workout
   ```

3. ✅ **Daily Summary View**
   - "Total Training: 3h 15min, 2,400 kcal"
   - Users can see aggregate easily

---

## Performance & Scale Considerations

### Current Architecture Limits

**With Current Design:**
- ✅ Handles: ~10,000 users comfortably
- ✅ API Response Time: <200ms average
- ✅ Database: PostgreSQL can handle 10k users with proper indexes

**When You'll Need to Scale:**
- 50,000+ users: Consider read replicas
- 100,000+ users: Migrate to microservices, add caching layer
- 500,000+ users: Distributed system, separate calculation service

**Bottlenecks to Watch:**
1. Weekly adjustment calculations (run async)
2. Historical weight queries (use materialized views)
3. Concurrent TDEE calculations (add Redis cache)

---

## Cost Projections

### MVP Phase (Development)
- Domain & Hosting: $20/month
- PostgreSQL Database: $25/month
- SSL Certificate: $0 (Let's Encrypt)
- **Total: ~$50/month**

### Post-Launch (100 users)
- Same as MVP: $50/month

### Growth Phase (1,000 users)
- Server Upgrade: $100/month
- Database: $75/month
- Monitoring (Sentry): $25/month
- **Total: ~$200/month**

### Scale Phase (10,000 users)
- Load Balancer: $50/month
- Multiple Servers: $500/month
- Database (managed): $300/month
- CDN: $50/month
- Monitoring/Logs: $100/month
- **Total: ~$1,000/month**

---

## Launch Readiness Checklist

### Pre-Launch (MVP Complete)
- [ ] All calculations validated against published data
- [ ] Security audit completed (OWASP Top 10)
- [ ] Backup system in place
- [ ] Monitoring & alerting configured
- [ ] Legal pages: Terms of Service, Privacy Policy
- [ ] Medical disclaimer on all pages
- [ ] Error tracking (Sentry or similar)
- [ ] Load testing passed (100 concurrent users)

### Launch Day
- [ ] Database backed up
- [ ] Rollback plan documented
- [ ] Team available for 24h monitoring
- [ ] Support email set up
- [ ] Analytics tracking enabled

### Week 1 Post-Launch
- [ ] Monitor error rates
- [ ] Check calculation accuracy (compare predictions vs actuals)
- [ ] User feedback collection
- [ ] Performance metrics review
- [ ] Database query optimization based on actual patterns

---

## When to Pivot or Adjust

### Red Flags That Require Action

**1. Calculation Accuracy <70%**
- If most users are outside 0.15 kg/week tolerance
- Action: Review formulas, add user-specific calibration

**2. User Churn >60% in First Week**
- Users sign up but don't return
- Action: Improve onboarding, simplify UI, add tutorials

**3. Daily Weight Logging <40%**
- Users aren't logging weight consistently
- Action: Add reminders, gamification, or smart scale integration

**4. Weekly Adjustments Rejected >70% of Time**
- Users don't trust or accept recommendations
- Action: Improve explanations, make adjustments more gradual

**5. API Response Times >500ms**
- Calculations taking too long
- Action: Add caching, optimize queries, consider async processing

---

## Success Indicators (KPIs)

### Week 1-4 (MVP Launch)
- ✅ 50+ active users
- ✅ 70%+ daily weight logging rate
- ✅ 85%+ calculation accuracy (within tolerance)
- ✅ <5 critical bugs
- ✅ <200ms average API response time

### Month 2-3 (Post-MVP)
- ✅ 200+ active users
- ✅ 50%+ retention (users active after 4 weeks)
- ✅ Average session duration: 5+ minutes
- ✅ 60%+ users scheduling 4+ workouts/week

### Month 4-6 (Growth)
- ✅ 500+ active users
- ✅ Net Promoter Score (NPS): >40
- ✅ Viral coefficient: >0.5 (users inviting others)
- ✅ Revenue (if monetized): $1,000+/month

---

## Emergency Response Plan

### Database Corruption
1. Stop writes immediately
2. Restore from last backup (should be <1 hour old)
3. Identify corruption source
4. Implement prevention measures

### API Overload
1. Enable rate limiting (if not already on)
2. Return 503 errors gracefully
3. Scale horizontally (add more servers)
4. Investigate cause (DDoS? Unexpected traffic spike?)

### Calculation Bug in Production
1. DO NOT hot-fix calculations without testing
2. Roll back to previous version if possible
3. Notify affected users
4. Fix in development, test thoroughly, deploy

### Security Breach
1. Immediately revoke all JWT tokens
2. Force password reset for all users
3. Audit logs for suspicious activity
4. Notify users (legal requirement in many jurisdictions)
5. Conduct security review

---

## Final Recommendations

### Start With:
1. **Solid calculation engine** (pure Python, well-tested)
2. **Simple but complete database schema**
3. **Clean API design** (easy to extend)
4. **MVP meal planning** (template-based)
5. **Weekly adjustments** (the key differentiator)

### Add Later:
1. Advanced meal planning with recipes
2. Wearable device integration
3. Social features
4. AI enhancements
5. Mobile apps

### Never Skip:
1. Unit tests for calculations
2. Input validation (prevent invalid data)
3. Error handling (graceful degradation)
4. Security best practices
5. Transparent formulas (build trust)

---

## Questions to Ask Yourself Weekly

1. Are calculations still accurate? (Check user feedback)
2. Are users logging weight consistently? (Check metrics)
3. Are weekly adjustments being accepted? (Check adoption)
4. Is the system fast enough? (Check response times)
5. What are users struggling with? (Check support tickets)
6. What feature requests are most common? (Prioritize Phase 2)

---

## When You're Ready for AI (Phase 4)

**Don't rush to AI.** Get the deterministic system working perfectly first.

**When to add AI:**
- Core calculations are accurate (>85%)
- User retention is good (>50% at 4 weeks)
- You have 1,000+ users generating data
- Users are asking for recipe variety

**How to integrate AI safely:**
- Keep deterministic calculations as the default
- AI features are ENHANCEMENTS, not replacements
- Users can opt-out of AI features
- Still show the underlying math/formulas
- Test AI suggestions against nutritionist validation

**Good AI use cases:**
1. Recipe generation (keeping macros constant)
2. Meal photo analysis (convenience feature)
3. Conversational interface ("What should I eat tonight?")
4. Predictive analytics ("You're on track to reach goal in 8 weeks")

**Bad AI use cases:**
1. BMR/TDEE calculation (should stay deterministic)
2. Weekly adjustments (formula-based is more trustworthy)
3. Any calculation that affects calorie targets

Remember: Athletes want **reliability** and **transparency**. AI can enhance variety and convenience, but shouldn't replace proven formulas.
