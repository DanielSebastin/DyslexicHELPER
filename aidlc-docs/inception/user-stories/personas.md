# User Personas

---

## Persona 1: End User

**Name**: Alex (represents both child and adult learners)

**Description**: A person with dyslexia who wants to improve their reading fluency and decoding skills using a platform that adapts to their interests and abilities.

### Characteristics
- May be a child (school-age, using the platform for educational domains) or an adult (professional, using it for field-specific terminology)
- Finds extended reading effortful due to decoding cost
- Intelligence is equivalent to non-dyslexic peers; the bottleneck is decoding automaticity
- Benefits from domain-relevant content that sustains motivation
- Interacts primarily through voice (reading aloud)

### Motivations
- Improve reading speed and accuracy in their domain of interest
- Build confidence with unfamiliar or technical vocabulary
- Track personal progress over time
- Engage with material that feels relevant, not generic

### Pain Points
- Generic reading exercises feel disconnected from daily life
- Reading assessments are stressful and rarely personalized
- Cognitive fatigue from decoding limits comprehension
- Difficulty with new/technical words even after general reading improves

### Technology Context
- Accesses the platform via a client application that sends audio and receives scoring/progression data from the backend
- Authenticates via Cognito (JWT)
- Sessions produce audio recordings transcribed in real time

---

## Persona 2: Administrator

**Name**: Morgan

**Description**: A platform operator who manages domains, vocabularies, and monitors user activity to ensure the system delivers accurate assessments and effective training.

### Characteristics
- Technical or semi-technical staff responsible for platform configuration
- Manages the content layer (domains, custom vocabularies) that underpins assessment accuracy
- Reviews flagged sessions (low confidence, outliers)
- May be a developer, product manager, or operations specialist

### Motivations
- Ensure transcription accuracy by maintaining up-to-date custom vocabularies per domain × language
- Monitor user progress and identify systemic issues (e.g., vocabulary gaps causing false errors)
- Configure and expand available domains
- View aggregate and per-user session data for quality assurance

### Pain Points
- Misrecognized domain terms corrupt scoring → needs vocabulary management tools
- No visibility into flagged/invalid sessions without admin access
- Adding new language support requires vocabulary registration before users can be assessed accurately

### Technology Context
- Authenticates via Cognito with an admin role/claim
- Uses admin API endpoints (CRUD for domains, vocabularies, user progress views)
- Does not interact with the reading/assessment flow directly

---

## Persona-to-Story Mapping

| Persona | Relevant Stories |
|---------|-----------------|
| End User | US-01, US-02, US-03, US-04, US-05, US-06, US-07, US-08, US-09, US-10 |
| Administrator | US-11, US-12, US-13 |
| Both | US-14 (Multi-language), US-15 (PBT enabler) |
