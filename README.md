# 노인 우울증 예방을 위한 AI 말벗 서비스: 온돌이 (Backend)

> **"AI 말벗과의 대화를 통해 우울 신호를 감지하고, 상태를 지속적으로 모니터링하는 예방 중심 서비스"**

<br>

이 저장소는 **온돌이** 서비스의 백엔드 리포지토리입니다. Python **FastAPI** 프레임워크를 기반으로 구축되었으며, 노인 사용자와의 음성 대화 처리, 감정/증상 분석, 그리고 보호자를 위한 리포트 생성 기능을 수행합니다.

## 🛠 Tech Stack

### Core Framework
* **Language:** Python 3.8
* **Web Framework:** FastAPI
* **Server:** Uvicorn

### AI & ML
* **LLM:** OpenAI GPT-4o & GPT-3.5-turbo (대화 생성, 감정 요약, 증상 추출)
* **STT (Speech-to-Text):** OpenAI Whisper (음성 인식)
* **TTS (Text-to-Speech):** `pyttsx3` (음성 합성)
* **Emotion Analysis:** KoBERT (External Model Server 연동) & Rule-based Logic

### Infrastructure
* **Deployment:** AWS EC2 (Ubuntu)
* **Database:** Firebase Cloud Firestore
* **Authentication:** Firebase Auth


## 📦 Key Features

1. **AI 말벗 대화 (Voice Conversation)**
   - 노인 사용자가 편안하게 대화할 수 있도록 STT/TTS 기술을 활용한 음성 인터페이스 제공
   - OpenAI GPT 모델을 활용하여 공감과 응원이 담긴 자연스러운 답변 생성
   - 시간대(오전/오후) 및 사용자 상태에 따른 맞춤형 안부 질문 제공

2. **우울증 위험 감지 (Depression Risk Detection)**
   - **마음 안정 점수:** 주간 대화 데이터를 기반으로 `증상 점수(70%)`와 `감정 점수(30%)`를 합산하여 산출
   - 점수에 따라 '안정(Safe)' 또는 '위험(Warning)' 상태로 분류하여 관리

3. **리포트 및 온돌일기 (Reports & Diary)**
   - **온돌일기:** 하루 동안 나눈 대화를 요약하여 '온돌이' 시점의 일기로 제공
   - **보호자 리포트:** 피보호자의 식사, 수면, 활동 상태 및 감정 변화 추이를 시각화하여 제공

4. **자가진단 및 행동 목표 (Self-Check & Goals)**
   - SGDS-K(단축형 노인 우울 척도) 기반 자가진단 기능 탑재
   - 우울 증상 유형에 따라 '산책하기', '물 마시기' 등 맞춤형 행동 목표 추천

## 📂 Project Structure

```text
.
├── app/
│   ├── main.py                 # FastAPI Entry Point (Middleware, Router)
│   ├── api/                    # API Endpoints (Controllers)
│   │   ├── v1/                 # [Analysis] 증상 분석, 생활 리포트, 목표 설정
│   │   └── v2/                 # [Service] 인증, 실시간 대화, 보호자 리포트
│   ├── core/                   # Core Config & Utils
│   │   ├── config.py           # Environment Variables (.env)
│   │   ├── openai_client.py    # OpenAI Client Wrapper
│   │   └── logger.py           # Logging Setup
│   ├── crud/                   # Business Logic (DB Interactions)
│   │   ├── conversation.py     # Conversation Logs
│   │   ├── dep_risk_weekly.py  # Depression Risk Calculation Logic
│   │   ├── care_report.py      # Daily Care Report Generation
│   │   └── ...
│   ├── db/                     # Firestore Connection
│   ├── prompts/                # LLM System Prompts (Persona, Guidelines)
│   ├── schemas/                # Pydantic Models (DTO)
│   └── resources/              # Static Resources (Emotion Comments, etc.)
└── requirements.txt            # Project Dependencies
