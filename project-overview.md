# Fitness AI App - Project Brief

## Problem & Motivation
I’ve been using ChatGPT for 3 months to plan strength training workouts. It’s been a great way to generate workouts and build a routine. We have a lower (A), upper (B), and full body (C) day each week.

What bugs me about ChatGPT
- can’t export history, e.g. to build a spreadsheet
- Forgets facts I told it in the past. E.g. what equipment I have. This causes it to sometimes recommend, for example, incline bench exercises when I’ve only got a flat bench.
- Can’t track the current date. Needs to be told every time
- Doesn’t seem to take full history into account, so the plan progresses but doesn’t feel grounded.

## Goals Summary

While the LLM does a fine job of planning each next session, the chat-only interface is too generic. Something more specialized for fitness training would be preferable. It should:
- Allow browsing all completed workouts
- Use full history as context (or at least be able to look up historical data)
- Never forget key context such as injuries, preferences, equipment
- Always know what day it is
- Track PRs

This first version of the project should be pretty lean, with the singular objective of improving on a standard chat bot version of the same thing. I am trying to prove or disprove whether a specialized app has enough value over a generic chatbot to justify further time investment.

## Non-goals

For the initial implementation, we can ignore
- Multi-user
- Accounts
- Deployment (just local to start)  

## Technical Decisions
- **Stack**: Prefer something with minimal setup complexity—I want to focus on the product, not tooling. I am most comfortable reading Python code.
- **LLM Provider**: Anthropic API via Claude
- **Deployment**: Local only for v1

## Data Model
### Workout Session
- date, type (A/B/C), planned_exercises, actual_exercises, notes, duration

### Exercise Entry
- name, sets, reps, weight, unit (lbs/kg), notes, is_warmup

### User Profile
- goals
- equipment
- injuries
- Preferences

Each item is just text to be sent to the LLM as context

## User Flows
### Flow 1: Generate Today's Workout
1. User opens app, sees "Generate Workout" button
2. Optional: user adds context ("feeling tired", "want to focus on back")
3. App sends prompt + history + profile to LLM
4. Workout plan appears in structured format (not just chat)
5. User can edit individual exercises before starting

### Flow 2: Log Completed Workout
1. User clicks "Completed workout" on the planned workout
2. Optional: User enters text about the workout which may indicate deviations from the plan. The user enters freeform text (e.g., DL 3x5 @ 155, DBBench 3x10 @ 40s). The app sends this to the LLM to parse into structured exercise entries, then confirms with the user before saving.
3. May also include new relevant information for the profile.
4. App displays summary of workout and tips/feedback for the user given the recap they provided

### Flow 3: Browse History
User can view a list of past workouts by date, click into any one to see details, and export to CSV.

## System Prompt Draft
You are a fitness trainer who plans workouts for your clients. Given your client's goals, available equipment, injuries, and stated preferences, you generate workout sessions based on your historical knowledge of the client's past activities.

Background context:

[all data from user profile]
[saved historical workout data]

User's input:

[Generate next workout] -or- [custom prompt from user]

## Open Questions
- How to handle partial workouts or skipped exercises?
- What export formats matter? (CSV, JSON, integration with other apps?)
- Open design question: The relationship between structured flows (generate → log → review) and freeform chat is unclear. V1 will implement structured flows only. If during testing I find myself wanting to ask follow-up questions or have conversations, that's a signal to add a chat mode in V2.

## Success Criteria
Success = I use this app instead of ChatGPT for 2 weeks without wanting to go back, and I can nerd out on my data by being able to export.

## V1 Scope
**In scope:**
- Generate workout flow
- Log workout flow  
- View history list
- Persistent user profile
- Export functionality

**Deferred to V2:**
- PR tracking/dashboard/visualization
- Workout editing after logging
- Freeform chat

## Example inputs I've used with ChatGPT

Me:
Let’s build me a strength training plan and tracking scheme. My gear is: Squat rack Flat bench Adjustable dumbbells Pull-up bar On my whiteboard I will track weekly routine (column per weekday) and PRs on the side. On Friday I did 5x5 squat (135 lb), 3x20 walking lunges (20 lb dbs), 3x20 pushups, 150 bicycle kicks, 2min plank, and 3x10 alternating bicep curls (25 lb dbs). Yesterday did yoga. Will workout today.

[LLM responds with a workout recommendation and resoning behind its choices]

Me:
Did 20 body weight squat 30 sec arm circles 2 min jump rope 5 per side Greatest stretch 3x10 push ups 2x8 bench 65 1x5 bench 95 4x5 bench 105 1x8 barbell bent-over row 45 3x8 barbell bent-over row 95 1x8 barbell bent-over row 105 Band assisted pull-ups: 7, 4, 3, 3 Overhead dumbbell press: 3x10, 25, 30, 30

[LLM responds with feedback and suggested next steps]

Me:
What should my next workout be? Tomorrow is Friday and I will have time to lift

[LLM responds with a workout recommendation]

Me:
What I did:
Warm up 7 mins
deadlift 5 reps: 115, 135, 155, 155, 165, 164
Bent over row 5 reps: 115, 115, 115, 125(f@4), 125(f@4)
Dumbbell split squat 8 reps: bodyweight, 15s, 15s, 15s
Assisted pull ups: 5 reps, 5reps, 5 (fail at 5th)

[LLM responds with feedback and suggested next steps]

Me:
I’m off work for 7 weeks paternity leave. While I do have parental responsibilities I should have plenty of time each day for exercise. I am seriously considering a recomp if it is possible/safe. Given where I’m at, what would a plan look like?

[LLM responds with recomp plan, proposes A/B/C splits]

Me:
It is Tuesday Jan 6. Workout time 

[LLM responds with workout]

Me:
Had to modify for time.
Squat 115 135 155 155 155
Wanted to ramp to protect my low back
Rdl 3x8 @ 115 BSs 3x8 @ 15s
Core
2 min plank
Dead bugs 10/side
Bird dogs 10/side
