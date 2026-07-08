# RahnumAI: AI-Powered Learning Management System & Academic Portal

RahnumAI is a state-of-the-art educational platform and intelligent learning assistant. Integrating a Django REST API backend with a high-fidelity React + Vite frontend, RahnumAI incorporates machine learning models to provide predictive academic insights, personalized curriculum recommendation, text-based emotional wellbeing monitoring, automated exam generation, and plagiarism analysis.

---

## Table of Contents
1. [Core Vision & Problems Solved](#core-vision--problems-solved)
2. [Why RahnumAI? (Comparison with Traditional LMS)](#why-rahnumai-comparison-with-traditional-lms)
3. [Machine Learning Architecture & Feature Specifications](#machine-learning-architecture--feature-specifications)
4. [Functional Modules](#functional-modules)
5. [Visual Design System](#visual-design-system)
6. [Tech Stack](#tech-stack)
7. [System Architecture & Folder Structure](#system-architecture--folder-structure)
8. [Installation & Setup](#installation--setup)
9. [Project Team & Contributors](#project-team--contributors)

---

## Core Vision & Problems Solved

### The Problem
Traditional educational ecosystems suffer from a lack of personalization and proactive intervention. 
1. **Academic Disengagement:** Students often fall behind undetected due to static, one-size-fits-all lesson plans and delayed evaluations.
2. **Stress & Wellbeing Neglect:** Academic stress, emotional burnout, and isolation frequently go unnoticed by faculty due to the scale of class sizes.
3. **Faculty Overload:** Educators spend significant time on repetitive administrative workflows, such as manual exam creation, plagiarism checks, and tracking engagement metrics.
4. **Academic Misconduct:** Opaque plagiarism detection tools offer binary results without explainability, while toxic chat environments jeopardize safe collaboration.

### Our Vision
Our vision is to transform digital education from a static database of files into an **active, emotionally aware, and adaptive learning partner**. RahnumAI bridges this gap by leveraging machine learning to deliver early-intervention performance forecasting, tailored curriculum pathing, and sentiment analysis to identify and mitigate academic stress.

---

## Why RahnumAI? (Comparison with Traditional LMS)

| Aspect | Traditional LMS | RahnumAI |
| :--- | :--- | :--- |
| **System Nature** | Static repository of files, PDFs, and grade records. | Dynamic, predictive, and adaptive learning portal. |
| **Academic Tracking** | Retrospective (grades are viewed after assessments). | Proactive (Random Forest predicts grades early to plan interventions). |
| **Curriculum Pathing** | Fixed syllabus linear flow. | Adaptive (KNN matches student profiles to optimal learning roadmaps). |
| **Mental Health Monitoring**| None (relies entirely on manual counseling referrals).| Sentiment Analysis (Naive Bayes evaluates student reflections for stress). |
| **Academic Integrity** | Heavy reliance on third-party black-box tools. | Integrated, explainable similarity scoring using TF-IDF cosine regression. |
| **Moderation** | Manual reporting or basic string matching. | Automated Toxicity Classification using Multi-Layer Perceptrons. |

---

## Machine Learning Architecture & Feature Specifications

All custom machine learning models are trained using `scikit-learn`, persisted using `joblib`, and loaded at application startup via a centralized loader module in the Django backend to ensure low-latency predictions.

### 1. Grade Prediction System
* **Model:** Random Forest Regressor
* **Functionality:** Forecasts a student's final grade based on behavioral and academic features.
* **Input Features:** Attendance rate, weekly study hours, assignment completion rates, test scores, and student participation.
* **Performance Metrics (on a dataset of 395 students):**
  * $R^2$ Score: **0.950** (explains 95% of grade variance)
  * Explained Variance: **0.950**
  * Root Mean Squared Error (RMSE): **1.03**
  * Mean Absolute Error (MAE): **0.505**

### 2. Student Wellbeing & Stress Monitoring
* **Model:** Multinomial Naive Bayes Classifier (with TF-IDF Feature Extraction)
* **Functionality:** Analyzes written student reflections or wellness surveys to categorize stress states.
* **Input Features:** Textual inputs from student feedback forms and check-ins.
* **Performance Metrics (on 1,100 textual samples):**
  * Accuracy: **90.4%**
  * Macro F1-score: **0.904**
  * Weighted F1-score: **0.904**
  * Log-loss: **0.209**

### 3. Personalized Learning Path Recommendation
* **Model:** K-Nearest Neighbors (KNN)
* **Functionality:** Evaluates a student’s topic familiarity, subject preference, and target difficulty to recommend structured roadmaps.
* **Input Features:** Topic familiarity scores, preferred learning styles, and difficulty metrics mapped to high-dimensional curriculum embeddings.

### 4. Plagiarism Similarity Detection
* **Model:** TF-IDF Cosine Similarity + Linear Regression
* **Functionality:** Compares assignment submissions to provide explainable similarity percentages.
* **Performance Metrics (validated on 1,500 STS-B benchmark pairs):**
  * $R^2$ Score: **0.434**
  * RMSE: **0.226**
  * MAE: **0.189**
  * Pearson Correlation Coefficient: **0.670** (strong correlation with human grading similarity)

### 5. Chat Moderation & Profanity Filtering
* **Model:** Multi-Layer Perceptron (MLP) Classifier (with TF-IDF preprocessing)
* **Functionality:** Evaluates incoming course chat messages to filter profanity and abusive terms in real-time.
* **Performance Metrics (evaluated on 2,000 chat messages):**
  * Accuracy: **85.6%**
  * Weighted F1-score: **0.861**
  * Log-loss: **0.355**

### 6. Generative AI Integration & Fallback
* **Engines:** Google Gemini API and local T5 transformer models.
* **Applications:** Conversational tutoring assistance and automated exam generation.
* **Deterministic Fallback:** If API limits or network issues prevent connection to Gemini/T5, the system switches to deterministic templates based on **Bloom's Taxonomy** to guarantee continuous functionality.

---

## Functional Modules

### Student Dashboard
* **Main Console:** Centralized view of deadlines, course updates, and grades.
* **Task Board:** A visual Kanban-style board for self-organization.
* **Leaderboard:** Gamified system ranking students based on activity and performance.
* **Attendance Tracking:** Interactive visual attendance statistics.

### Faculty Dashboard
* **Attendance Management:** Digital register to record, edit, and audit student attendance histories.
* **Analytics Console:** Performance metrics showing grade distributions, class average trends, and student risk assessments.
* **Automated Paper Generator:** Interface to configure subject, difficulty levels, duration, marks, and section partitions (multiple choice vs. descriptive questions).

### Admin Dashboard
* **System Approvals:** Moderation queue to verify registrations, onboard faculty, and validate new course schedules.
* **User Management:** Platform-wide oversight of Student, Faculty, and Admin accounts.

---

## Visual Design System

The application interface is styled to provide a premium, modern user experience:
* **Organic Canvas Backgrounds:** Implemented using **Three.js**, **Vanta.js**, and **OGL** to display responsive interactive layouts (Aurora, Color Bends, and Floating Lines effects) behind dashboards and landing areas.
* **Micro-Transitions:** Fluid layout reveals, hover animations, and typography effects engineered with **Framer Motion** and **GSAP**.
* **Clean Theming:** Consistent dark and light themes using custom Tailwind styles, Radix UI themes, and modern typography hierarchies.

---

## Tech Stack

* **Frontend:** React 19, Vite, Tailwind CSS v4, React Router Dom v7, Radix UI, Flowbite React
* **State Management:** Context API
* **Data Visualization:** ApexCharts, Recharts
* **Animations:** Framer Motion, GSAP
* **3D Visualizations:** Three.js, Vanta.js, OGL (Minimal WebGL library)
* **Backend API Framework:** Django REST Framework (DRF)
* **Machine Learning Stack:** Scikit-learn, Joblib, TF-IDF preprocessing, NumPy, Pandas
* **Generative API:** Google Gemini API

---

## System Architecture & Folder Structure

The platform uses a modular design ensuring decoupling between frontend views, backend logic, and AI model instances:

```
RahnumAI/
├── rahnumai/
│   ├── public/                      # Static assets & icons
│   ├── src/
│   │   ├── app/                     # App configuration and routing
│   │   │   ├── App.jsx
│   │   │   ├── main.jsx
│   │   │   └── routes.jsx
│   │   ├── components/
│   │   │   ├── common/              # Common layout wrappers, theme components, and UI base
│   │   │   │   ├── layout/          # Sidebar, Navbar, and Dashboard layouts
│   │   │   │   ├── theme/           # Context and hooks for theme switching
│   │   │   │   └── ui/              # Common UI units & interactive WebGL backgrounds
│   │   │   ├── features/            # Feature modules
│   │   │   │   ├── ai/              # AI predictors, learning paths, paper generators
│   │   │   │   ├── auth/            # Safe login layouts and role wrappers
│   │   │   │   ├── dashboard/       # Role-specific consoles (Student, Faculty, Admin)
│   │   │   │   └── social/          # Course chatrooms and direct messages
│   │   │   └── visual/              # WebGL rendering components
│   │   ├── contexts/                # State contexts (ApiContext)
│   │   ├── services/                # API handler layer (switching between mock and live DRF endpoints)
│   │   └── pages/                   # Major page routes (LandingPage, NotFound)
│   ├── .env                         # Environment variables
│   ├── tailwind.config.js           # Styling configuration
│   └── vite.config.js               # Vite bundler options
```

---

## Installation & Setup

### Prerequisites
* **Node.js** (v18.0.0 or higher)
* **npm** or **yarn** package manager

### Steps to Run Locally

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/UmerCodes19/RahnumAI.git
   cd RahnumAI/rahnumai
   ```

2. **Install Dependencies:**
   ```bash
   npm install
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the `rahnumai` directory:
   ```env
   VITE_API_BASE_URL="http://127.0.0.1:8000/api"
   VITE_USE_MOCK_API="false"
   REACT_APP_GROQ_API_KEY="your_groq_api_key_here"
   ```
   *Note: If `VITE_API_BASE_URL` is empty, or `VITE_USE_MOCK_API` is set to `true`, the application automatically runs in demo mode using a comprehensive mock client.*

4. **Start Development Server:**
   ```bash
   npm run dev
   ```
   Access the frontend application at `http://localhost:5173`.

5. **Compile Production Bundle:**
   ```bash
   npm run build
   ```

---

## Project Team & Contributors

This project is built and maintained by:

| Name | Enrollment ID | Project Role |
| :--- | :--- | :--- |
| **Umer Hussain** | 02-131232-079 | Team Lead & AI / Machine Learning Lead |
| **Muhammad Umer Qureshi** | 02-131232-108 | UI/UX Designer & Frontend Lead |
| **Jawad Ul Hassan** | 02-131232-069 | Database & Backend Lead |
| **Muhammad Umer** | 02-131232-090 | Quality Assurance & Documentation Lead |

---
*Created as part of academic project reports for **Machine Learning** and **Software Construction Lab** classes at Bahria University Karachi Campus (Fall 2025, Class BSE-5A).*
