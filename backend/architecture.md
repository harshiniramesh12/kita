Paraphraser
Grammar Checker
AI Detector
Plagiarism Checker
AI Humanizer
Translator
Summarizer
Background remover

context
We are working on a speech recognition application. The app detects and processes Manglish (Malayalam-English) and Tanglish (Tamil-English) dialects in speech-to-text conversion.

frontend
A. Dashboard
1. left sidebar
a. upper div: logo + brand
b. lower div (menu list):
1. speech-to-text
2. dialect detection
3. audio processing
4. history
5. settings

2. workspace
a. header
b. main area
1. audio input/recording area
2. dialect selector (Manglish/Tanglish/Auto-detect)
3. real-time transcription display
4. text quality metrics and dialect accuracy
5. export/edit options

B. Landing page
1. nav bar
2. hero section (highlighting Manglish & Tanglish support)
3. features section
4. footer

backend
1. api
a. speech-to-text endpoint (ASR)
b. dialect detection endpoint
c. audio upload/processing endpoint
d. transcription endpoint
e. history endpoint
f. dialect-specific processing (Manglish/Tanglish)

2. schemas
a. transcription model
b. audio model
c. dialect detection model
d. history model
e. user preferences model

3. routers
a. speech-to-text router
b. dialect detection router
c. audio router
d. transcription router
e. history router

4. services
a. ASR service (speech recognition)
b. dialect classification service
c. audio preprocessing service
d. text normalization service

## technology stack
backend:
1. python
2. fastapi
3. uvicorn
4. gemini sdk
5. sqlalchemy
6. psycopg2
7. python-dotenv
8. pydantic
9. python-multipart
10. requests
11. httpx
12. speech recognition library (e.g., Whisper, SpeechRecognition)
13. audio processing library (e.g., librosa, pydub)

frontend:
framework:
next.js

libraries:
1. react
2. tailwindcss
3. vite
4. axios
5. react-router-dom
6. react-hook-form
7. zod
8. audio recording library (e.g., react-mic, MediaRecorder API)