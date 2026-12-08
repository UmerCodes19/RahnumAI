<div align="center">
  <h1>RahnumAI</h1>

  **AI-powered Learning Management System & academic portal — pairing predictive analytics, wellbeing monitoring, and personalized learning paths with an interactive React + Three.js frontend.**

  ![React](https://img.shields.io/badge/React-19-4F46E5?style=for-the-badge&logo=react&logoColor=white)
  ![Vite](https://img.shields.io/badge/Vite-SPA-0891B2?style=for-the-badge&logo=vite&logoColor=white)
  ![Three.js](https://img.shields.io/badge/Three.js-GSAP-1E293B?style=for-the-badge&logo=threedotjs&logoColor=white)
  ![Scikit--Learn](https://img.shields.io/badge/ML-Scikit--Learn_&_Gemini-D97706?style=for-the-badge)

  <p>
    <a href="#academic-vision--comparison">Vision</a> &bull;
    <a href="#predictive--generative-models">ML Models</a> &bull;
    <a href="#role-based-consoles">Dashboards</a> &bull;
    <a href="#frontend-architecture--stack">Architecture</a> &bull;
    <a href="#local-development">Setup</a>
  </p>
</div>

---

## Academic Vision & Comparison

Traditional LMS platforms act as static file repositories with retrospective grading and little visibility into student burnout. **RahnumAI** transforms the academic portal into an adaptive learning partner with early grade forecasting, tailored curriculum paths, sentiment-based wellbeing checks, and automated faculty tooling.

> **Repository Scope:** This repository hosts the **React 19 + Vite frontend** (`rahnumai/`), including a built-in mock API (`src/services/mockApi.js`) for standalone demo runs alongside `src/services/api.js` for connecting to a Django REST + scikit-learn backend.

<div align="center">
  <img src="docs/assets/rahnumai-preview-1.jpg" alt="RahnumAI Preview 1" width="270" />
  <img src="docs/assets/rahnumai-preview-2.jpg" alt="RahnumAI Preview 2" width="270" />
  <img src="docs/assets/rahnumai-preview-3.jpg" alt="RahnumAI Preview 3" width="270" />
</div>

| Aspect | Traditional LMS | RahnumAI |
| :--- | :--- | :--- |
| **System Nature** | Static repository of files, PDFs, and grade records | Dynamic, predictive, and adaptive learning portal |
| **Academic Tracking** | Retrospective (grades viewed after assessments) | Proactive (Random Forest predicts grades early) |
| **Curriculum Pathing** | Fixed linear syllabus flow | Adaptive (KNN matches student profiles to roadmaps) |
| **Wellbeing Monitoring** | Relies on manual counseling referrals | Sentiment analysis (Naive Bayes on student reflections) |
| **Academic Integrity** | Opaque third-party black-box tools | Explainable similarity scoring via TF-IDF cosine regression |
| **Moderation** | Manual reporting or basic string matching | Automated toxicity classification using MLP |

---

## Predictive & Generative Models

The backend ML pipeline is trained with `scikit-learn` and persisted via `joblib` for low-latency inference:

1. **Grade Prediction (`Random Forest Regressor`):** Forecasts final grades from attendance rate, weekly study hours, assignment completion, test scores, and participation (evaluated on 395 students: $R^2 = 0.950$, RMSE `1.03`, MAE `0.505`).
2. **Student Wellbeing & Stress Monitoring (`Multinomial Naive Bayes + TF-IDF`):** Categorizes stress states from written reflections and check-ins (evaluated on 1,100 samples: `90.4%` accuracy, `0.904` F1, `0.209` log-loss).
3. **Personalized Learning Path (`K-Nearest Neighbors`):** Recommends structured roadmaps from topic familiarity, learning style, and difficulty metrics.
4. **Plagiarism Similarity Detection (`TF-IDF Cosine + Linear Regression`):** Computes explainable submission similarity percentages (evaluated on 1,500 STS-B pairs: $R^2 = 0.434$, Pearson `0.670`, RMSE `0.226`, MAE `0.189`).
5. **Chat Moderation (`MLP Classifier + TF-IDF`):** Filters profanity and abusive messages in course chats (evaluated on 2,000 messages: `85.6%` accuracy, `0.861` weighted F1, `0.355` log-loss).
6. **Generative AI & Deterministic Fallback:** Uses Google Gemini / local T5 for tutoring and exam generation, falling back to **Bloom's Taxonomy** templates if an API limit or network issue occurs.

---

## Role-Based Consoles

- **Student Dashboard:** Centralized deadlines/grades console, Kanban task board, gamified leaderboard, and interactive attendance charts.
- **Faculty Dashboard:** Digital attendance register, class performance & risk analytics, and an automated exam paper generator (configuring subject, difficulty, duration, marks, and MCQ/descriptive splits).
- **Admin Dashboard:** Registration approvals, faculty onboarding, course schedule validation, and platform-wide user management.

---

## Frontend Architecture & Stack

```mermaid
flowchart LR
    subgraph UI["React 19 Frontend (rahnumai/src/)"]
        Pages["LandingPage & Role Dashboards"]
        Visual["Three.js / Vanta / OGL + GSAP / Framer Motion"]
        Charts["ApexCharts & Recharts"]
    end

    subgraph Data["Service Layer"]
        Ctx["ApiContext & useApiData"]
        Live["api.js (Live REST)"]
        Mock["mockApi.js (Demo Fallback)"]
    end

    Backend["Django REST API + scikit-learn / Gemini"]

    Pages --> Ctx
    Pages --- Visual
    Pages --- Charts
    Ctx --> Live
    Ctx --> Mock
    Live -->|"VITE_API_BASE_URL"| Backend
```

- **Frontend:** React 19, Vite, Tailwind CSS v4, React Router v7, Radix UI, Flowbite React, Context API
- **Data & Motion:** ApexCharts, Recharts, Framer Motion, GSAP, Three.js, Vanta.js, OGL
- **Backend Integration:** Django REST Framework, `scikit-learn`, `joblib`, Google Gemini API

```text
RahnumAI/
└── rahnumai/
    ├── public/                 # Static assets, backgrounds, and audio
    ├── src/
    │   ├── app/                # App.jsx, main.jsx, routes.jsx
    │   ├── contexts/           # ApiContext
    │   ├── hooks/              # useApiData, usePreloadAssets, useTheme
    │   ├── pages/              # LandingPage, NotFound
    │   └── services/           # api.js (live REST) and mockApi.js (demo mode)
    ├── package.json
    ├── tailwind.config.js
    └── vite.config.js
```

---

## Local Development

**Prerequisites:** [Node.js](https://nodejs.org/) (v18+)

```bash
git clone https://github.com/UmerCodes19/RahnumAI.git
cd RahnumAI/rahnumai
npm install
```

Configure `rahnumai/.env`:

```env
VITE_API_BASE_URL="http://127.0.0.1:8000/api"
VITE_USE_MOCK_API="false"
REACT_APP_GROQ_API_KEY="your_groq_api_key_here"
```

*(If `VITE_API_BASE_URL` is empty or `VITE_USE_MOCK_API="true"`, the app automatically runs in demo mode via `mockApi.js`.)*

```bash
npm run dev     # Start local dev server at http://localhost:5173
npm run build   # Build production bundle
```

---

## Team & Academic Context

| Name | Enrollment ID | Role |
| :--- | :--- | :--- |
| **Umer Hussain** | `02-131232-079` | Team Lead & AI / Machine Learning Lead |
| **Muhammad Umer Qureshi** | `02-131232-108` | UI/UX Designer & Frontend Lead |
| **Jawad Ul Hassan** | `02-131232-069` | Database & Backend Lead |
| **Muhammad Umer** | `02-131232-090` | Quality Assurance & Documentation Lead |

*Created for Machine Learning and Software Construction Lab at Bahria University Karachi Campus (Fall 2025, Class BSE-5A).*
